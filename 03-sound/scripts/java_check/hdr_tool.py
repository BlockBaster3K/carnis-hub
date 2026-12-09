#!/usr/bin/env python3
"""Анализ и подготовка classpath из «шапочных» заглушек для проверки мода компилятором.

  hdr_tool.py plan  --refs refs.json --hdr DIR --mod DIR [--mod DIR...] --sdk sdk_classes.json --out plan.json
  hdr_tool.py emit  --plan plan.json --refs refs.json --hdr DIR --mod DIR [...] --out OUT_DIR

plan:
  * индекс объявленных типов (шапочки + мод) и классов SDK teavm-javac;
  * разрешение ссылок на типы в шапочках и в исходниках мода;
  * замыкание типов, нужных модулю (по ссылкам из мода и из сигнатур шапочек);
  * недостающие типы → пустые заглушки (в т.ч. JDK-классы, отсутствующие в SDK: пакет carnisjdk.<исходный>);
  * коллизии простых имён файлов (в компиляторе имя файла = простое имя класса) → переименования.

emit:
  * переписанные шапочки (переименования, carnisjdk), заглушки, копия мода; список файлов для компиляции.
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from javalex import lex, unicodize, skip_balanced, angle_balanced
from gen_headers import split_top, KEYWORDS, MODS
from jre_stub import JRE, Renderer

JDK_PREFIXES = ("java.", "javax.", "jdk.", "sun.", "org.w3c.", "org.xml.")
PROVIDED = set()
TYPE_DECL_KW = ("class", "interface", "enum", "record")
TYPE_CTX = ("type", "extends", "implements", "throws", "targ", "bound", "comp")


def is_jdk(fqn):
    return fqn.startswith(JDK_PREFIXES) and not fqn.startswith("javax.annotation.")


def top_of(fqn):
    parts = fqn.split(".")
    for i, p in enumerate(parts):
        if p[:1].isupper() or p[:1] == "$":
            return ".".join(parts[:i + 1])
    return fqn


def is_const_name(name):
    return name.isupper() or (name.replace("_", "").isupper() and len(name) > 1)


class R:
    __slots__ = ("status", "fqn", "top", "nested", "idx", "inh")

    def __init__(self, status, fqn=None, top=None, nested=(), idx=0, inh=False):
        self.status = status      # ok | jdk | missing | missing_nested | tparam | notype
        self.fqn = fqn
        self.top = top
        self.nested = list(nested)
        self.idx = idx
        self.inh = inh            # вложенный тип, унаследованный от суперкласса


class Ctx:
    def __init__(self, rel, root, pkg, imports, decls, tparams, names, refs):
        self.rel = rel
        self.root = root
        self.pkg = pkg or ""
        self.imports = imports
        self.single = {}
        self.ondemand = []
        self.static = []
        self.static_members = set()
        for static, name, star in imports:
            if star:
                if not static:
                    self.ondemand.append(name)
                continue
            if static:
                self.static.append(name)
                self.static_members.add(name.rsplit(".", 1)[-1])
            else:
                self.single[name.rsplit(".", 1)[-1]] = name
        self.decls = decls
        self.tparams = set(tparams or ())
        self.names = set(names or ())
        self.refs = refs
        self.local = {}
        for d in decls:
            self.local.setdefault(d["name"], self.pkg + "." + ".".join(d["chain"] + [d["name"]]))
        self.resolved = None
        self.supers = None


# ---------------------------------------------------------------- разбор исходников мода
def annotation_args(toks, j):
    n = len(toks)
    if j >= n or toks[j].text != "(":
        return []
    try:
        e = skip_balanced(toks, j)
    except ValueError:
        return []
    out = []
    for seg in split_top(toks[j + 1:e - 1]):
        if not seg:
            continue
        name = "value"
        val = seg
        if len(seg) >= 2 and seg[0].kind == "ident" and seg[1].text == "=":
            name = seg[0].text
            val = seg[2:]
        if not val:
            continue
        v0 = val[0]
        if v0.kind in ("string", "textblock"):
            kind = "String"
        elif v0.kind == "char":
            kind = "char"
        elif v0.kind == "number":
            kind = ("long" if v0.text[-1] in "lL" else "float" if v0.text[-1] in "fF"
                    else "double" if v0.text[-1] in "dD" or "." in v0.text else "int")
        elif v0.text in ("true", "false"):
            kind = "boolean"
        elif v0.text == "{":
            inner = [x for x in val[1:-1] if x.kind in ("string", "number") or x.text in ("true", "false")]
            kind = ("String" if inner and inner[0].kind == "string" else "int") + "[]"
        elif v0.text == "@":
            kind = "ann"
        elif len(val) >= 2 and val[1].text == "." and val[-1].text == "class":
            kind = "Class"
        elif len(val) >= 2 and val[1].text == ".":
            kind = "enum:" + "".join(x.text for x in val if x.kind == "ident" or x.text == ".")
        else:
            kind = "String"
        out.append([name, kind])
    return out


PRIMS = {"boolean", "byte", "short", "int", "long", "char", "float", "double", "void"}


def ref_is_decl_type(toks, j):
    """После '<' идёт список аргументов типа, а за ним — имя объявляемой переменной/метода."""
    e = angle_balanced(toks, j)
    if e is None:
        return False
    nxt = toks[e].text if e < len(toks) else None
    if nxt == "...":
        return True
    return nxt is not None and toks[e].kind == "ident" and nxt not in KEYWORDS


def prev_tok_is_member_start(toks, k):
    if k == 0:
        return True
    p = toks[k - 1].text
    return p in (";", "{", "}") or p in MODS


def scan_mod_file(path, rel):
    src = open(path, encoding="utf-8", errors="replace").read()
    toks = lex(unicodize(src))
    n = len(toks)
    pkg = None
    imports = []
    i = 0
    while i < n:
        t = toks[i]
        if t.text == "package" and pkg is None:
            j = i + 1
            parts = []
            while j < n and toks[j].text != ";":
                parts.append(toks[j].text)
                j += 1
            pkg = "".join(parts)
            i = j + 1
            continue
        if t.text == "import":
            j = i + 1
            static = False
            if toks[j].text == "static":
                static = True
                j += 1
            parts = []
            while j < n and toks[j].text != ";":
                parts.append(toks[j].text)
                j += 1
            name = "".join(parts)
            star = name.endswith(".*")
            if star:
                name = name[:-2]
            imports.append(["static" if static else "", name, star])
            i = j + 1
            continue
        if t.text == ";":
            i += 1
            continue
        break
    decls = []
    tparams = set()
    names = set()
    static_members = {name.rsplit(".", 1)[-1] for st, name, star in imports if st == "static" and not star}
    refs = []
    stack = []
    pending = None
    depth = 0
    k = 0
    while k < n:
        t = toks[k]
        txt = t.text
        is_decl = False
        if txt in TYPE_DECL_KW and k + 1 < n and toks[k + 1].kind == "ident" and toks[k + 1].text not in KEYWORDS:
            if txt != "record" or (k + 2 < n and toks[k + 2].text in ("(", "<", "{")):
                is_decl = True
        elif txt == "@" and k + 2 < n and toks[k + 1].text == "interface" and toks[k + 1].end == t.end \
                and toks[k + 2].kind == "ident":
            is_decl = True
            k += 1
        if is_decl:
            kind = txt
            name = toks[k + 1].text
            decls.append({"kind": kind, "name": name, "chain": [s[0] for s in stack], "tparams": []})
            pending = name
            if k + 2 < n and toks[k + 2].text == "<":
                e = angle_balanced(toks, k + 2)
                if e is not None:
                    for seg in split_top(toks[k + 3:e - 1]):
                        for tt in seg:
                            if tt.kind == "ident" and tt.text not in KEYWORDS:
                                tparams.add(tt.text)
                                break
                            if tt.text not in (".", "@"):
                                break
            k += 2
            continue
        if txt == "{":
            if pending is not None:
                stack.append((pending, depth + 1))
                pending = None
            depth += 1
            k += 1
            continue
        if txt == "}":
            depth = max(0, depth - 1)
            while stack and stack[-1][1] > depth:
                stack.pop()
            k += 1
            continue
        if txt == ";" and pending is not None:
            pending = None
        if txt == "<" and (prev_tok_is_member_start(toks, k)):
            e = angle_balanced(toks, k)
            if e is not None:
                for seg in split_top(toks[k + 1:e - 1]):
                    for tt in seg:
                        if tt.kind == "ident" and tt.text not in KEYWORDS:
                            tparams.add(tt.text)
                            break
                        if tt.text not in (".", "@"):
                            break
            k += 1
            continue
        if t.kind == "ident" and txt not in KEYWORDS:
            prev = toks[k - 1].text if k > 0 else None
            nxt = toks[k + 1].text if k + 1 < n else None
            prev_is_type = prev is not None and ((toks[k - 1].kind == "ident" and (prev not in KEYWORDS or prev in PRIMS)) or prev in (">", "]", "."))
            if prev_is_type and nxt in ("=", ";", ",", ")", ":", "["):
                names.add(txt)
            if prev_is_type and nxt == "(":
                names.add(txt)
            if stack and decls and decls[-1]["kind"] == "enum" and prev in ("{", ",") and nxt in (",", ";", "(", "{"):
                names.add(txt)
            j = k + 1
            parts = [txt]
            while j + 1 < n and toks[j].text == "." and toks[j + 1].kind == "ident" and toks[j + 1].text not in KEYWORDS:
                parts.append(toks[j + 1].text)
                j += 2
            if any(p[:1].isupper() or p[:1] == "$" for p in parts) and txt not in tparams \
                    and not (txt in names or txt in static_members):
                paren = []
                for idx, comp in enumerate(parts):
                    pos = k + 2 * idx
                    nxtp = pos + 1
                    if nxtp < n and toks[nxtp].text == "<":
                        e = angle_balanced(toks, nxtp)
                        if e is not None:
                            nxtp = e
                    paren.append(bool(nxtp < n and toks[nxtp].text == "("))
                nxt_tok = toks[j].text if j < n else None
                nxt2 = toks[j + 1].text if j + 1 < n else None
                type_ctx = (prev in ("instanceof", "extends", "implements", "throws", "@", "catch")
                            or (nxt_tok == "ident" and nxt_tok not in KEYWORDS)
                            or nxt_tok == "..."
                            or (nxt_tok == "." and nxt2 == "class")
                            or (nxt_tok == "<" and ref_is_decl_type(toks, j)))
                where = prev if prev in ("extends", "implements", "throws") else ("type" if type_ctx else "expr")
                ref = {"run": ".".join(parts), "where": where, "paren": paren, "prev": prev,
                       "ok": decls[-1]["kind"] if decls else None}
                if prev == "new":
                    ref["new"] = True
                elif prev == "@":
                    ref["ann"] = True
                kk = j
                if kk < n and toks[kk].text == "<":
                    e = angle_balanced(toks, kk)
                    if e is not None:
                        inner = toks[kk + 1:e - 1]
                        ref["arity"] = len(split_top(inner)) if inner else 0
                        note_runs(inner, refs, tparams, "targ", decls[-1]["kind"] if decls else None)
                        kk = e
                if kk + 1 < n and toks[kk].text == "." and toks[kk + 1].kind == "ident" and toks[kk + 1].text not in KEYWORDS:
                    ref["mem"] = [toks[kk + 1].text, "m" if (kk + 2 < n and toks[kk + 2].text == "(") else "f"]
                if ref.get("ann"):
                    ref["args"] = annotation_args(toks, j)
                refs.append(ref)
            k = j
            continue
        k += 1
    return Ctx(rel, None, pkg, imports, decls, tparams, names, refs)


def note_runs(toks, refs, tparams, where, ok=None):
    n = len(toks)
    i = 0
    while i < n:
        t = toks[i]
        if t.kind != "ident" or t.text in KEYWORDS or t.text in tparams:
            i += 1
            continue
        j = i + 1
        parts = [t.text]
        while j + 1 < n and toks[j].text == "." and toks[j + 1].kind == "ident" and toks[j + 1].text not in KEYWORDS:
            parts.append(toks[j + 1].text)
            j += 2
        if any(p[:1].isupper() or p[:1] == "$" for p in parts):
            prev = toks[i - 1].text if i > 0 else None
            ref = {"run": ".".join(parts), "where": where, "paren": [False] * len(parts), "prev": prev, "ok": ok}
            if prev == "new":
                ref["new"] = True
            elif prev == "@":
                ref["ann"] = True
            if j < n and toks[j].text == "<":
                e = angle_balanced(toks, j)
                if e is not None:
                    inner = toks[j + 1:e - 1]
                    ref["arity"] = len(split_top(inner)) if inner else 0
                    note_runs(inner, refs, tparams, "targ", ok)
            refs.append(ref)
        i = j


# ---------------------------------------------------------------- индекс и разрешение
class Index:
    def __init__(self, sdk_names, java_lang=(), jdk_supers=None, jre=None):
        self.java_lang = set(java_lang)
        self.jre = jre
        self.jdk_supers = jdk_supers or {}
        self._resolving = set()
        self.types = {}
        self.tops = {}
        self.by_simple = {}
        self.packages = set()
        self.sdk = set(sdk_names) | PROVIDED
        self.files = {}
        self.mod_tops = {}
        self.stubs = {}
        self.unresolved = []
        self.mod_candidates = []
        self.jdk_present = []

    def add_ctx(self, ctx, is_mod):
        self.files[ctx.rel] = ctx
        for d in ctx.decls:
            fqn = ctx.pkg + "." + ".".join(d["chain"] + [d["name"]])
            top = fqn if not d["chain"] else top_of(fqn)
            self.types[fqn] = {"file": ctx.rel, "kind": d["kind"], "top": top, "mod": is_mod}
            if not d["chain"]:
                (self.mod_tops if is_mod else self.tops)[fqn] = ctx.rel
                self.by_simple.setdefault(d["name"], []).append(fqn)
        if ctx.pkg:
            parts = ctx.pkg.split(".")
            for i in range(1, len(parts) + 1):
                self.packages.add(".".join(parts[:i]))

    def stub(self, fqn, top=None, parent=None):
        s = self.stubs.get(fqn)
        if s is None:
            s = self.stubs[fqn] = {"fqn": fqn, "top": top or fqn, "parent": parent, "kinds": set(), "arity": 0,
                                   "nested": {}, "members": {}, "elements": {}}
        return s

    def hint(self, fqn, ref, top=None, parent=None, ctx=None):
        s = self.stub(fqn, top, parent)
        if ctx is not None and "src" not in s:
            s["src"] = [ctx.rel, ref.get("run", ""), ref.get("where", "")]
        where = ref.get("where")
        if ref.get("ann"):
            s["kinds"].add("@interface")
            for name, kind in ref.get("args", []):
                if kind.startswith("enum:") and ctx is not None:
                    r = self.resolve_run(ctx, {"run": kind[5:], "where": "expr"})
                    kind = "enum:" + (r.top if r.status in ("ok", "missing") else "String")
                elif kind == "ann" and ctx is not None:
                    pass
                s["elements"].setdefault(name, kind)
        elif ref.get("new"):
            s["kinds"].add("class")
        elif where == "implements":
            s["kinds"].add("interface")
        elif where == "extends":
            s["kinds"].add("interface" if ref.get("ok") == "interface" else "class")
        elif ref.get("prev") == "case":
            s["kinds"].add("enum")
        s["arity"] = max(s["arity"], ref.get("arity") or 0)
        return s

    def add_nested(self, parent, name, ref):
        s = self.stubs[parent]
        child = s["nested"].get(name)
        if child is None:
            child = parent + "." + name
            s["nested"][name] = child
        self.hint(child, ref, top=s["top"], parent=parent)      # вид может уточняться поздними ссылками
        return child

    def record_members(self, r, ref, ctx):
        where = ref.get("where")
        chain = list(r.nested)
        parent = r.fqn
        paren = ref.get("paren") or []
        last_call = bool(paren and paren[-1])
        mem = ref.get("mem")
        if where != "expr" or ref.get("new"):
            for name in chain:
                parent = self.add_nested(parent, name, ref)
            if mem:
                self.stubs[parent]["members"].setdefault(mem[0], mem[1])
            return
        if where == "expr" and not ref.get("new"):
            # в выражении цепочка после имени типа — обращения к членам, а не вложенные типы
            if chain:
                name = chain[-1]
                self.stubs[parent]["members"].setdefault(
                    name, "m" if last_call else ("const" if ref.get("prev") == "case" else "f"))
            if mem:
                self.stubs[parent]["members"].setdefault(mem[0], mem[1])
            return
        for name in chain:
            parent = self.add_nested(parent, name, ref)
        if mem:
            self.stubs[parent]["members"].setdefault(mem[0], mem[1])

    def supers_of(self, ctx):
        if ctx.supers is None:
            if ctx.resolved is not None:
                pairs = ctx.resolved
            else:
                if id(ctx) in self._resolving:
                    return []
                self._resolving.add(id(ctx))
                pairs = []
                for ref in ctx.refs:
                    if ref.get("where") in ("extends", "implements"):
                        pairs.append((ref, self.resolve_run(ctx, ref)))
                self._resolving.discard(id(ctx))
            out = []
            for ref, r in pairs:
                if ref.get("where") in ("extends", "implements") and r.status in ("ok", "missing", "jdk", "missing_nested"):
                    out.append(r.top)
            ctx.supers = out
        return ctx.supers

    def inherited_nested(self, ctx, name):
        seen = set()
        queue = list(self.supers_of(ctx))
        while queue:
            top = queue.pop()
            if top in seen:
                continue
            seen.add(top)
            if top in self.sdk:
                if top + "." + name in self.sdk:
                    return ("jdk", top + "." + name)
                queue.extend(self.jdk_supers.get(top, []))
                continue
            rel = self.tops.get(top) or self.mod_tops.get(top)
            if rel is None:
                if top in self.stubs:
                    # у заглушки известны только те вложенные типы, что встретились в квалифицированных именах
                    if name in self.stubs[top]["nested"]:
                        return ("ok", self.stubs[top]["nested"][name])
                    if self.jre is not None and top + "." + name in self.jre.names:
                        self.stub(top)
                        return ("ok", self.add_nested(top, name, {"where": "type", "run": name}))
                    continue
                if top + "." + name in self.sdk:
                    return ("jdk", top + "." + name)
                queue.extend(self.jdk_supers.get(top, []))
                continue
            c = self.files[rel]
            for d in c.decls:
                if d["name"] == name:
                    return ("ok", c.pkg + "." + ".".join(d["chain"] + [d["name"]]))
            queue.extend(self.supers_of(c))
        return None

    def resolve_simple(self, ctx, name, ref=None):
        if name in ctx.tparams:
            return R("tparam")
        if ref is not None and ref.get("where") == "expr" and not ref.get("new"):
            if name in ctx.names or ref.get("ok") == "interface":
                return R("notype")                  # поле/параметр/метод, а не тип
        if name in ctx.local:
            fqn = ctx.local[name]
            top = self.types[fqn]["top"] if fqn in self.types else top_of(fqn)
            if top in self.sdk:
                return R("jdk", fqn=fqn, top=top, idx=0)
            return R("ok", fqn=fqn, top=top, idx=0)
        if name in ctx.single:
            return self.resolve_fqn(ctx.single[name], 0)
        if name in ctx.static_members:
            for full in ctx.static:
                if full.rsplit(".", 1)[-1] == name:
                    r = self.resolve_fqn(full, 0)
                    if r.status == "ok" and not r.nested:
                        return r                   # статический импорт вложенного типа
        cand = (ctx.pkg + "." + name) if ctx.pkg else name
        if cand in self.sdk:
            return R("jdk", fqn=cand, top=cand, idx=0)
        if cand in self.tops or cand in self.mod_tops:
            return R("ok", fqn=cand, top=cand, idx=0)
        if self.jre is not None and cand in self.jre.names:
            return R("missing", fqn=cand, top=cand, idx=0)
        for p in ctx.ondemand:
            c = p + "." + name
            if c in self.tops or c in self.mod_tops:
                return R("ok", fqn=c, top=c, idx=0)
            if c in self.sdk:
                return R("jdk", fqn=c, top=c, idx=0)
            if self.jre is not None and c in self.jre.names:
                return R("missing", fqn=c, top=c, idx=0)
        inh = self.inherited_nested(ctx, name)
        if inh:
            st, fqn = inh
            return R(st, fqn=fqn, top=self.types[fqn]["top"] if fqn in self.types else top_of(fqn), idx=0, inh=True)
        if "java.lang." + name in self.tops or "java.lang." + name in self.mod_tops:
            return R("ok", fqn="java.lang." + name, top="java.lang." + name, idx=0)
        if "java.lang." + name in self.sdk:
            return R("jdk", fqn="java.lang." + name, top="java.lang." + name, idx=0)
        if self.jre is not None and "java.lang." + name in self.jre.names:
            return R("missing", fqn="java.lang." + name, top="java.lang." + name, idx=0)
        if name in self.java_lang:
            return R("missing", fqn="java.lang." + name, top="java.lang." + name, idx=0)
        if ref is not None and ref.get("where") == "expr" and not ref.get("new"):
            # в выражении неразрешённое простое имя — это поле, метод, параметр лямбды
            # или статический импорт, а не тип; настоящие типы в таком контексте
            # приходят с new / .class / instanceof или из импорта
            return R("notype")
        return R("missing", fqn=cand, top=cand, idx=0)

    def resolve_fqn(self, fqn, idx=0):
        parts = fqn.split(".")
        for j in range(len(parts), 0, -1):
            c = ".".join(parts[:j])
            if c in self.types:
                top = self.types[c]["top"]
                if top in self.sdk:
                    return R("jdk", fqn=c, top=top, nested=parts[j:], idx=idx + j - 1)
                return R("ok", fqn=c, top=top, nested=parts[j:], idx=idx + j - 1)
        s = None
        for i, p in enumerate(parts):
            if p[:1].isupper() or p[:1] == "$":
                s = i
                break
        if s is None:
            return R("notype")
        cand = ".".join(parts[:s + 1])
        top = top_of(cand)
        if top in self.sdk or cand in self.sdk:
            return R("jdk", fqn=cand, top=top, nested=parts[s + 1:], idx=idx + s)
        if self.jre is not None and cand in self.jre.names:
            return R("missing", fqn=cand, top=cand, nested=parts[s + 1:], idx=idx + s)
        if s > 0 and ".".join(parts[:s]) not in self.packages and not is_jdk(cand) and not self._pkg_like(parts[:s]):
            return R("notype")
        return R("missing", fqn=cand, top=cand, nested=parts[s + 1:], idx=idx + s)

    @staticmethod
    def _pkg_like(parts):
        roots = {"com", "net", "org", "java", "javax", "jdk", "sun", "it", "io", "cpw", "software", "top",
                 "mezz", "joptsimple", "oshi", "ca", "dev", "xyz", "lol", "netty", "google", "apache"}
        return parts[0] in roots

    def finish(self, r, ref):
        where = ref.get("where")
        if r.status == "ok" and r.nested:
            parent = r.fqn
            for i, name in enumerate(r.nested):
                child = parent + "." + name
                if child in self.types:
                    parent = child
                    continue
                if where == "expr" and not ref.get("new"):
                    return R("ok", fqn=parent, top=r.top, idx=r.idx)       # статический член, не тип
                return R("missing_nested", fqn=parent, top=r.top, nested=r.nested[i:], idx=r.idx)
            return R("ok", fqn=parent, top=r.top, idx=r.idx)
        if r.status == "jdk" and r.nested:
            full = r.fqn + "." + ".".join(r.nested)
            if full in self.sdk:
                return R("jdk", fqn=full, top=r.top, idx=r.idx)
            if where == "expr":
                return R("jdk", fqn=r.fqn, top=r.top, idx=r.idx)
            return R("missing_jdk_nested", fqn=r.fqn + "." + ".".join(r.nested), top=r.fqn, idx=0)
        return r

    def resolve_run(self, ctx, ref):
        parts = ref["run"].split(".")
        if len(parts) == 1:
            return self.finish(self.resolve_simple(ctx, parts[0], ref), ref)
        full = ".".join(parts)
        if full in self.types:
            top = self.types[full]["top"]
            if top in self.sdk:
                return R("jdk", fqn=full, top=top, idx=len(top.split(".")) - 1)
            return R("ok", fqn=full, top=top, idx=len(top.split(".")) - 1)
        if parts[0][:1].isupper() or parts[0][:1] == "$":
            r = self.resolve_simple(ctx, parts[0], ref)
            if r.status in ("ok", "jdk", "missing"):
                r = R(r.status, fqn=r.fqn, top=r.top, nested=parts[1:], idx=0)
                return self.finish(r, ref)
            return R("notype")
        return self.finish(self.resolve_fqn(full, 0), ref)

    def resolve_all(self, ctx, is_mod):
        out = []
        for ref in ctx.refs:
            r = self.resolve_run(ctx, ref)
            out.append((ref, r))
            where = ref.get("where")
            if r.status == "missing":
                parts = ref["run"].split(".")
                if is_mod and len(parts) == 1 and parts[0] not in ctx.single:
                    self.mod_candidates.append((ctx.rel, ref["run"], r.fqn))
                else:
                    if r.nested:
                        # implements a.b.C.D: интерфейсом должен быть D, а не C
                        neutral = {"run": ref["run"], "where": "type", "arity": 0, "new": ref.get("new"),
                                   "ann": ref.get("ann"), "args": ref.get("args"), "prev": ref.get("prev")}
                        self.hint(r.fqn, neutral, ctx=ctx)
                    else:
                        self.hint(r.fqn, ref, ctx=ctx)
                    self.record_members(r, ref, ctx)
                    ref["_stub"] = True
            elif r.status == "missing_jdk_nested":
                self.hint(r.fqn, ref, ctx=ctx)
                ref["_stub"] = True
            elif r.status == "missing_nested":
                parent = r.fqn
                if parent not in self.stubs and self.jre is not None and parent in self.jre.names:
                    self.stub(parent)
                if parent in self.stubs:
                    for name in r.nested:
                        parent = self.add_nested(parent, name, ref)
                else:
                    self.unresolved.append((ctx.rel, ref["run"], "вложенный тип не объявлен: " + parent + "." + ".".join(r.nested)))
            elif r.status == "jdk":
                if r.top not in self.sdk:
                    self.jdk_present.append((ctx.rel, ref["run"]))
        for name in ctx.static:
            owner, member = name.rsplit(".", 1)
            r = self.resolve_fqn(owner, 0)
            if r.status == "missing":
                self.hint(r.fqn, {"where": "expr", "run": owner})
                self.stubs[r.fqn]["members"].setdefault(member, "m")
        ctx.resolved = out
        return out


def load_ctx_from_refs(rel, data):
    return Ctx(rel, None, data.get("pkg"), data.get("imports", []), data.get("decls", []),
               data.get("tparams", []), data.get("names", []), data.get("refs", []))


def java_files(root):
    for dp, dn, fn in os.walk(root):
        for f in sorted(fn):
            if f.endswith(".java") and f not in ("package-info.java", "module-info.java"):
                yield os.path.join(dp, f)


def build_index(a):
    refs = json.load(open(a.refs, encoding="utf-8"))
    sdk_names = set()
    for n in json.load(open(a.sdk, encoding="utf-8")):
        sdk_names.add(n.replace("/", ".").replace("$", "."))
    java_lang = json.load(open(a.javalang, encoding="utf-8")) if getattr(a, "javalang", None) else []
    jdk_supers = json.load(open(a.jdksupers, encoding="utf-8")) if getattr(a, "jdksupers", None) else {}
    jre = JRE(a.jre, getattr(a, "jrenames", None)) if getattr(a, "jre", None) else None
    ix = Index(sdk_names, java_lang, jdk_supers, jre)
    # классы SDK с неполным API (нет Comparable, части методов) — заменяем полной заглушкой JRE
    ix.sdk -= set(getattr(a, "sdkstub", None) or ())
    hdr_ctx = {}
    for rel, data in refs.items():
        ctx = load_ctx_from_refs(rel, data)
        hdr_ctx[rel] = ctx
        ix.add_ctx(ctx, False)
    mod_ctx = {}
    mod_roots = [os.path.abspath(m) for m in a.mod]
    for root in mod_roots:
        for f in java_files(root):
            rel = os.path.relpath(f, root).replace(os.sep, "/")
            ctx = scan_mod_file(f, rel)
            ctx.root = root
            mod_ctx[rel] = ctx
            ix.add_ctx(ctx, True)
    for _ in range(2):
        for rel, ctx in hdr_ctx.items():
            ctx.supers = None
            ix.resolve_all(ctx, False)
    mod_refs = {}
    mod_missing = []
    for _ in range(2):
        for rel, ctx in mod_ctx.items():
            ctx.supers = None
            ix.resolve_all(ctx, True)
    for rel, ctx in mod_ctx.items():
        res = ctx.resolved
        mod_refs[rel] = res
        for ref, r in res:
            if r.status == "missing" and ref.get("_stub"):
                mod_missing.append((rel, ref["run"], r.fqn))
            elif r.status == "missing_jdk_nested":
                mod_missing.append((rel, ref["run"], r.fqn))
    return ix, refs, hdr_ctx, mod_ctx, mod_refs, mod_missing, mod_roots


JRE_API = ("java.", "javax.", "org.w3c.", "org.xml.")


def jre_api(fqn):
    """Публичный API JDK (для внутренних пакетов sun.*, jdk.*, com.sun.* хватает пустых заглушек)."""
    return fqn.startswith(JRE_API)


def jre_refs(jre, fqn):
    """FQN типов, на которые ссылается публичный API класса JRE и его вложенных классов."""
    r = Renderer(jre, lambda x: x)
    out = set()
    todo = [fqn]
    seen = set()
    while todo:
        cur = todo.pop()
        if cur in seen or not jre.has(cur):
            continue
        seen.add(cur)
        refs = r.refs_of(cur)
        out |= refs
        for ref in refs:
            if ref in jre.names and ref not in seen and jre.within(ref, fqn):
                todo.append(ref)
    return out


def expand_jre_stubs(ix, stubs, closure=()):
    """Заглушки, которые есть в JRE, разворачиваются по class-файлам; типы, на которые они
    ссылаются, тоже становятся заглушками (вложенные — внутри своего внешнего класса).
    Возвращает (заглушки, шапочки, которые нужно добавить в замыкание)."""
    jre = ix.jre
    want = set()
    queue = [fqn for fqn, s in stubs.items() if s["parent"] is None]
    seen = set()
    while queue:
        fqn = queue.pop()
        if fqn in seen:
            continue
        seen.add(fqn)
        s = stubs.get(fqn)
        if s is None or not jre.has(fqn):
            continue
        if not jre_api(fqn):
            s["kinds"] = {jre.kind(fqn)}          # внутренний класс JDK: пустая заглушка, но вид и арность настоящие
            s["arity"] = jre.arity(fqn)
            continue
        s["jre"] = True
        s["kinds"] = {jre.kind(fqn)}
        for ref in jre_refs(jre, fqn):
            if ref in ix.sdk or "." not in ref:
                continue
            if ref in ix.types:
                top = ix.types[ref]["top"]
                if top not in closure and top not in ix.mod_tops:
                    want.add(top)
                continue
            if ref in stubs:
                continue
            if not jre.has(ref) or not jre_api(ref):
                ns = ix.stub(ref)
                if jre.has(ref):
                    ns["kinds"] = {jre.kind(ref)}
                    ns["arity"] = jre.arity(ref)
                else:
                    ns["kinds"].add("class")
                stubs[ref] = ns
                continue
            direct = jre.outer_of(ref)
            top = jre.top_of(ref)
            if direct is not None and (direct in ix.sdk or direct in ix.types or not jre_api(direct)
                                       or top in ix.sdk or top in ix.types or not jre_api(top)):
                ns = ix.stub(ref)                   # вложенный класс SDK или шапочки — отдельно
                queue.append(ref)
            else:
                if top not in stubs:
                    os_ = ix.stub(top)
                    os_["kinds"].add("class")
                    stubs[top] = os_
                    queue.append(top)
                chain = []
                cur = direct
                while cur is not None and cur != top:
                    chain.append(cur)
                    cur = jre.outer_of(cur)
                par = top
                for mid in reversed(chain):
                    if mid not in stubs:
                        stubs[mid] = ix.stub(mid, top=top, parent=par)
                        stubs[mid]["kinds"].add("class")
                    par = mid
                ns = ix.stub(ref, top=top, parent=direct)
            ns["kinds"] = {jre.kind(ref)}
            ns["jre"] = True
            stubs[ref] = ns
    for fqn, s in stubs.items():
        if s["parent"] is None or not jre.has(fqn):
            continue
        if jre_api(fqn) and jre_api(s["top"]):
            s["jre"] = True
            s["kinds"] = {jre.kind(fqn)}
        elif not s.get("jre"):
            s["kinds"] = {jre.kind(fqn)}
            s["arity"] = jre.arity(fqn)
    return stubs, sorted(want)


def cmd_plan(a):
    ix, refs, hdr_ctx, mod_ctx, mod_refs, mod_missing, mod_roots = build_index(a)
    seeds = []
    stub_refs = set()
    for rel, res in mod_refs.items():
        for ref, r in res:
            if r.status in ("ok", "missing_nested"):
                seeds.append(r.top)
            elif r.status == "missing" and ref.get("_stub"):
                stub_refs.add(r.top)
            elif r.status == "missing_jdk_nested":
                stub_refs.add(r.fqn)
        for static, name, star in mod_ctx[rel].imports:
            if star and not static:
                continue
            owner = name if star else (name.rsplit(".", 1)[0] if static else name)
            r = ix.resolve_fqn(owner, 0)
            if r.status == "ok":
                seeds.append(r.top)
            elif r.status == "missing":
                stub_refs.add(r.top)
    closure = set()
    stubs = {}
    extra = list(seeds)
    for _round in range(8):
        queue = list(extra)
        while queue:
            top = queue.pop()
            if top in closure:
                continue
            rel = ix.tops.get(top)
            if rel is None:
                if top in ix.stubs:
                    stub_refs.add(top)
                continue
            closure.add(top)
            for static, name, star in hdr_ctx[rel].imports:
                if star and not static:
                    continue
                owner = name if star else (name.rsplit(".", 1)[0] if static else name)
                r = ix.resolve_fqn(owner, 0)
                if r.status == "ok":
                    queue.append(r.top)
                elif r.status == "missing":
                    stub_refs.add(r.top)
            for ref, r in hdr_ctx[rel].resolved:
                if r.status in ("ok", "missing_nested"):
                    queue.append(r.top)
                elif r.status == "missing":
                    stub_refs.add(r.top)
                elif r.status == "missing_jdk_nested":
                    stub_refs.add(r.fqn)
        keep = set()
        changed = True
        while changed:
            changed = False
            for fqn, s in ix.stubs.items():
                if fqn in keep or fqn in ix.types:
                    continue                  # объявленный тип важнее заглушки
                if s["top"] in stub_refs or (s["parent"] and s["parent"] in keep):
                    keep.add(fqn)
                    changed = True
        stubs = {fqn: s for fqn, s in ix.stubs.items() if fqn in keep}
        if ix.jre is None:
            break
        stubs, extra = expand_jre_stubs(ix, stubs, closure)
        if not extra:
            break
    mod_direct = set()
    mod_imported = set()
    for rel, res in mod_refs.items():
        for ref, r in res:
            if r.status in ("ok", "missing", "missing_nested"):
                mod_direct.add(r.top)
        for static, name, star in mod_ctx[rel].imports:
            if not star:
                r = ix.resolve_fqn(name if not static else name.rsplit(".", 1)[0], 0)
                if r.status in ("ok", "missing"):
                    mod_imported.add(r.top)
    files = {}
    for top in closure:
        files[top] = "hdr"
    for fqn, s in stubs.items():
        if s["parent"] is None:
            files[fqn] = "stub"
    for top in ix.mod_tops:
        files[top] = "mod"
    by_name = {}
    for top in files:
        by_name.setdefault(top.rsplit(".", 1)[-1], []).append(top)
    final_top = {}
    for simple, tops in by_name.items():
        if len(tops) < 2:
            continue

        def rank(t):
            kind = files[t]
            if kind == "mod":
                return (0, t)
            if t in mod_imported:
                return (1, t)
            if t in mod_direct:
                return (2, t)
            return (3, t)
        tops_sorted = sorted(tops, key=rank)
        for t in tops_sorted[1:]:
            pkg = t.rsplit(".", 1)[0]
            salt = 6
            while True:
                new_simple = simple + "_" + hashlib.sha1(t.encode()).hexdigest()[:salt]
                new_top = pkg + "." + new_simple
                if new_simple not in ix.by_simple and new_top not in files:
                    break
                salt += 2
            final_top[t] = ("carnisjdk." if is_jdk(t) else "") + new_top
    for fqn, s in stubs.items():
        if s["parent"] is None and is_jdk(fqn) and fqn not in final_top:
            final_top[fqn] = "carnisjdk." + fqn
    for top in closure:
        if is_jdk(top) and top not in final_top:
            final_top[top] = "carnisjdk." + top
    plan = {
        "closure": sorted(ix.tops[t] for t in closure),
        "closure_tops": sorted(closure),
        "final_top": final_top,
        "stubs": [{"fqn": fqn, "top": s["top"], "parent": s["parent"], "kinds": sorted(s["kinds"]),
                   "arity": s["arity"], "nested": s["nested"], "members": s["members"],
                   "elements": s["elements"], "src": s.get("src"), "jre": bool(s.get("jre"))}
                  for fqn, s in sorted(stubs.items())],
        "mod_missing": sorted(set(mod_missing)),
        "mod_candidates": sorted(set(ix.mod_candidates)),
        "unresolved": ix.unresolved[:400],
        "jdk_present": sorted(set(ix.jdk_present))[:200],
        "stats": {
            "headers": len(hdr_ctx), "mod_files": len(mod_ctx), "closure_files": len(closure),
            "stubs": len(stubs), "stub_tops": sum(1 for s in stubs.values() if s["parent"] is None),
            "renames": len(final_top),
            "stub_kinds": {k: sum(1 for s in stubs.values() if (sorted(s["kinds"]) or ["class"])[-1] == k)
                           for k in ("class", "interface", "enum", "@interface")},
        },
    }
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=1)
    print(json.dumps(plan["stats"], ensure_ascii=False))
    print("не разрешено в моде (заглушки):", len(plan["mod_missing"]))
    for rel, run, fqn in plan["mod_missing"][:60]:
        print("   ", rel, "|", run, "→", fqn)
    cand = [c for c in plan["mod_candidates"] if not is_const_name(c[1])]
    print("кандидаты мода (простые имена, не константы):", len(cand), "из", len(plan["mod_candidates"]))
    for rel, run, fqn in cand[:60]:
        print("   ", rel, "|", run)
    import collections
    pk = collections.Counter(fqn.rsplit(".", 1)[0] for fqn, s in stubs.items() if s["parent"] is None)
    print("заглушки по пакетам (верхние):")
    for pkg, cnt in pk.most_common(25):
        print(f"    {cnt:6d}  {pkg}")
    print("примеры заглушек:")
    for fqn, s in list(sorted(stubs.items()))[:0]:
        pass
    for fqn, s in sorted(stubs.items()):
        if s["parent"] is None and s.get("src") and not is_jdk(fqn):
            print("   ", fqn, "<-", s["src"])
            if sum(1 for _ in range(1)) and pk[fqn.rsplit(".", 1)[0]] < 3:
                pass
    print("не разрешено в шапочках:", len(ix.unresolved))
    for x in ix.unresolved[:15]:
        print("   ", x)
    if ix.jdk_present:
        print("JDK-классы не найдены в SDK:", len(ix.jdk_present), ix.jdk_present[:10])
    return 0


# ---------------------------------------------------------------- переписывание
def import_known(r, ix, emitted_tops, final_top=None):
    """Тип из одиночного импорта шапочки действительно есть в компиляции."""
    if r.fqn is None:
        return False
    full = r.fqn + ("." + ".".join(r.nested) if r.nested else "")
    if r.status == "jdk":
        return full in ix.sdk
    if r.status == "ok":
        return full in ix.types and ix.types[full]["top"] in (emitted_tops or ())
    if r.status == "missing":
        return r.top in (emitted_tops or ()) or (final_top is not None and r.top in final_top)
    return False


# ---------------------------------------------------------------- конструкторы шапочек
def _split_top_commas(toks):
    toks = [t.text if hasattr(t, "text") else t for t in toks]
    if toks and toks[0] in ("(", "<") and toks[-1] in (")", ">"):
        toks = toks[1:-1]
    out = []
    cur = []
    depth = 0
    for t in toks:
        if t in ("<", "("):
            depth += 1
        elif t in (">", ")"):
            depth -= 1
        elif t.startswith(">>"):
            depth -= len(t)
        elif t.startswith("<<"):
            depth += len(t)
        if t == "," and depth <= 0:
            out.append(cur)
            cur = []
            continue
        cur.append(t)
    if cur:
        out.append(cur)
    return out


def _first_super_run(ext):
    out = []
    depth = 0
    for t in ext:
        if "<" in t or ">" in t:
            depth += t.count("<") - t.count(">")
        if depth > 0 or t in ("<", ">"):
            continue
        if t == ",":
            break
        if t == "." or t[:1].isalpha() or t[:1] in "_$":
            out.append(t)
    return "".join(out)


def scan_types(toks):
    """Объявления типов в порядке появления: kind, name, chain, open (индекс '{'), close (индекс '}')."""
    out = []
    stack = []
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        prev = toks[i - 1].text if i > 0 else None
        is_type = (t.text in TYPE_DECL_KW and i + 1 < n and toks[i + 1].kind == "ident"
                   and toks[i + 1].text not in KEYWORDS and prev != "."
                   and (t.text != "record" or (i + 2 < n and toks[i + 2].text in ("(", "<", "{"))))
        if is_type:
            kind = "@interface" if prev == "@" else t.text
            name = toks[i + 1].text
            j = i + 2
            while j < n:
                x = toks[j].text
                if x == "{":
                    break
                if x == "(":
                    j = skip_balanced(toks, j)
                    continue
                if x == "<":
                    e = angle_balanced(toks, j)
                    j = e if e is not None else j + 1
                    continue
                if x in (";", "}"):
                    break
                j += 1
            if j < n and toks[j].text == "{":
                end = skip_balanced(toks, j)
                comps = None
                if kind == "record":
                    q = i + 2
                    if q < n and toks[q].text == "<":
                        e = angle_balanced(toks, q)
                        q = e if e is not None else q + 1
                    if q < n and toks[q].text == "(":
                        e = skip_balanced(toks, q)
                        comps = toks[q + 1:e - 1]
                out.append({"kind": kind, "name": name, "chain": [x["name"] for x in stack], "open": j,
                            "close": end - 1, "start": t.start, "comps": comps})
                stack.append({"name": name, "close": end - 1})
                i = j + 1
                continue
        if t.text == "{":
            i = skip_balanced(toks, i)
            continue
        if t.text == "}":
            while stack and stack[-1]["close"] <= i:
                stack.pop()
            i += 1
            continue
        i += 1
    return out


def _desc_params(desc):
    """Параметры дескриптора в виде исходных типов: ['java.lang.Object', 'int[]', ...]."""
    out = []
    i = 1
    end = desc.index(")")
    while i < end:
        dims = 0
        while desc[i] == "[":
            dims += 1
            i += 1
        c = desc[i]
        if c == "L":
            j = desc.index(";", i)
            name = desc[i + 1:j].replace("/", ".").replace("$", ".")
            i = j + 1
        else:
            name = {"Z": "boolean", "B": "byte", "S": "short", "I": "int", "J": "long", "F": "float", "D": "double",
                    "C": "char"}[c]
            i += 1
        out.append(name + "[]" * dims)
    return out


def _default_arg(tp):
    if tp.endswith("[]") or tp not in ("boolean", "byte", "short", "int", "long", "float", "double", "char"):
        return "null"
    return {"boolean": "false", "byte": "(byte) 0", "short": "(short) 0", "int": "0", "long": "0L", "float": "0.0F",
            "double": "0.0D", "char": "'\\0'"}[tp]


def _split_param(p):
    """Токены типа параметра (без имени), размерность и имя параметра."""
    toks = [t.text if hasattr(t, "text") else t for t in p]
    toks = [t for t in toks if t != "final"]
    va = False
    dims_pre = 0
    while len(toks) >= 2 and toks[-2:] == ["[", "]"]:
        toks = toks[:-2]                    # массив после имени: byte buf []
        dims_pre += 1
    is_name = lambda t: bool(_IDENT_RE.match(t)) and t not in PRIMS
    if len(toks) >= 4 and toks[-4:-1] == [".", ".", "."] and is_name(toks[-1]):
        toks = toks[:-4] + [toks[-1]]
        va = True
    elif len(toks) >= 3 and toks[-3:] == [".", ".", "."]:
        toks = toks[:-3]
        va = True
    elif len(toks) >= 2 and toks[-2] == "..." and is_name(toks[-1]):
        toks = toks[:-2] + [toks[-1]]
        va = True
    elif toks and toks[-1] == "...":
        toks = toks[:-1]
        va = True
    name = None
    if len(toks) >= 2 and is_name(toks[-1]) and toks[-2] != ".":
        name = toks[-1]
        toks = toks[:-1]
    dims = dims_pre + (1 if va else 0)
    while toks and toks[-1] == "]":
        toks = toks[:-1]
        if toks and toks[-1] == "[":
            toks = toks[:-1]
            dims += 1
    return toks, dims, name


def header_ctor_params(data, full, allow_private=False):
    """Доступные конструкторы шапочки: [(параметры [(токены типа, размерность)], параметры-типы метода)]."""
    if not data:
        return None
    pkg = data.get("pkg") or ""
    parts = full[len(pkg) + 1:].split(".") if pkg and full.startswith(pkg + ".") else full.split(".")
    decl = next((d for d in data.get("decls", []) if d["name"] == parts[-1] and list(d.get("chain") or []) == parts[:-1]),
                None)
    if decl is None or decl["kind"] not in ("class", "record"):
        return None
    out = []
    for m in data.get("methods", []):
        if not m.get("ctor") or list(m.get("chain") or []) != parts:
            continue
        if "private" in (m.get("mods") or []) and not allow_private:
            continue
        params = []
        for p in _split_top_commas(m.get("params") or []):
            toks, dims, _name = _split_param(p)
            params.append((toks, dims))
        tps = {}
        for seg in _split_top_commas(m.get("tparams") or []):
            if not seg:
                continue
            rest = seg[1:]
            if rest and rest[0] == "extends":
                b = []
                for t in rest[1:]:
                    if t == "&":
                        break
                    b.append(t)
                tps[seg[0]] = b
            else:
                tps[seg[0]] = []
        out.append((params, tps))
    return out or [([], {})]


def header_ctors(data, full):
    params = header_ctor_params(data, full)
    if params is None:
        return None
    return [[_join_tokens(t) + "[]" * d for t, d in ps] for ps, _ in params]


def _decl_of(data, full):
    if not data:
        return None
    pkg = data.get("pkg") or ""
    parts = full[len(pkg) + 1:].split(".") if pkg and full.startswith(pkg + ".") else full.split(".")
    return next((d for d in data.get("decls", []) if d["name"] == parts[-1] and list(d.get("chain") or []) == parts[:-1]),
                None)


def _erase_type_tokens(toks):
    out = []
    depth = 0
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        if t == "@":
            i += 1
            while i < n and (toks[i][:1].isalpha() or toks[i] in ("$", ".")):
                i += 1
            if i < n and toks[i] == "(":
                dp = 0
                while i < n:
                    if toks[i] == "(":
                        dp += 1
                    elif toks[i] == ")":
                        dp -= 1
                        if dp == 0:
                            i += 1
                            break
                    i += 1
            continue
        if t == "<":
            depth += 1
            i += 1
            continue
        if t[:1] == ">":
            depth -= t.count(">")
            i += 1
            continue
        if depth == 0:
            if t == "...":
                out.append("[")
                out.append("]")
            else:
                out.append(t)
        i += 1
    return out


def _final_type(toks, ctx, ix, final_top, sub_tparams=(), sup_args=None, bounds=None, depth=0, res_ctx=None):
    """Стёртый тип в виде финального имени — для приведения null в вызове конструктора.

    res_ctx — контекст файла, в котором записаны имена в toks (для параметров конструктора
    суперкласса — контекст суперкласса, для аргументов типа — контекст подкласса)."""
    base = _erase_type_tokens(toks)
    dims = 0
    while base and base[-1] == "]":
        base = base[:-1]
        if base and base[-1] == "[":
            base = base[:-1]
            dims += 1
    name = "".join(base)
    if sup_args and name in sup_args and depth < 4:
        return _final_type(sup_args[name], ctx, ix, final_top, sub_tparams, sup_args, bounds, depth + 1,
                           res_ctx=ctx) + "[]" * dims
    if bounds and name in bounds and depth < 4:
        return _final_type(bounds[name], ctx, ix, final_top, sub_tparams, sup_args, bounds, depth + 1,
                           res_ctx=res_ctx) + "[]" * dims
    if name in sub_tparams or name in PRIMS or not name:
        return name + "[]" * dims
    rc = res_ctx or ctx
    if "." in name:
        r = ix.resolve_run(rc, {"run": name, "where": "type"})
    else:
        r = ix.resolve_simple(rc, name, {"where": "type"})
    if r.fqn:
        full = r.fqn + ("." + ".".join(r.nested) if r.nested else "")
        if full in final_top:
            return final_top[full] + "[]" * dims
        return final_top.get(r.top, r.top) + full[len(r.top):] + "[]" * dims
    return name + "[]" * dims


def _cast_arg(t):
    if t.endswith("[]") or t not in ("boolean", "byte", "short", "int", "long", "float", "double", "char"):
        return "(" + t + ") null"
    return _default_arg(t)


def _super_args(ext):
    """Аргументы типа суперкласса из токенов extends: список токенов на каждый аргумент."""
    for i, t in enumerate(ext):
        if t == "<":
            j = i
            d = 0
            while j < len(ext):
                if ext[j] == "<":
                    d += 1
                elif ext[j][:1] == ">":
                    d -= ext[j].count(">")
                    if d == 0:
                        break
                j += 1
            return _split_top_commas(ext[i + 1:j])
        if t == "." or t[:1].isalpha() or t[:1] in "_$":
            continue
        break
    return None


def _super_closure(ctx, decl, ix, refs, hdr_ctx, seen=None, depth=0):
    """Транзитивное замыкание супертипов класса (fqn) в порядке обхода."""
    out = []
    if decl is None or depth > 8:
        return out
    seen = set() if seen is None else seen
    for key in ("ext", "impl"):
        for seg in _split_top_commas(decl.get(key) or []):
            r0 = _first_super_run(seg)
            if not r0:
                continue
            r = ix.resolve_run(ctx, {"run": r0, "where": "extends"})
            if not r.fqn:
                continue
            full = r.fqn + ("." + ".".join(r.nested) if r.nested else "")
            if full in seen:
                continue
            seen.add(full)
            out.append(full)
            t = ix.types.get(full)
            if t is not None and not t.get("mod") and t["file"] in hdr_ctx:
                d2 = _decl_of(refs.get(t["file"]), full)
                out.extend(_super_closure(hdr_ctx[t["file"]], d2, ix, refs, hdr_ctx, seen, depth + 1))
    return out


def _inherited_nested(ctx, decl, run, ix, refs, hdr_ctx):
    """Вложенный тип с простым именем run, унаследованный от супертипов класса: fqn или None."""
    closure = _super_closure(ctx, decl, ix, refs, hdr_ctx)
    for full in closure:                       # супертип сам является унаследованным вложенным типом
        t = ix.types.get(full)
        if t is not None and t.get("top") != full and full.rsplit(".", 1)[-1] == run:
            return full
    for full in closure:                       # вложенный тип супертипа
        cand = full + "." + run
        if cand in ix.types:
            return cand
    return None


def _resolve_super(ctx, run, decl, ix, refs, hdr_ctx, seen=None):
    """Простое имя суперкласса — по правилам области видимости Java, но только среди типов того же файла.

    Порядок: объявленные вложенные типы класса, унаследованные им, затем то же для объемлющих
    классов (изнутри наружу). Сам класс из кандидатов исключён."""
    if "." in run:
        return None
    chain = list(decl.get("chain") or [])
    own = ctx.pkg + "." + ".".join(chain + [decl["name"]])
    seen = set() if seen is None else seen
    if own in seen:
        return None
    seen.add(own)
    for i in range(len(chain), -1, -1):
        prefix = chain[:i]
        cand = ctx.pkg + "." + ".".join(prefix + [run])
        t = ix.types.get(cand)
        if cand != own and t is not None and t["file"] == ctx.rel:
            return cand
        if i == len(chain):
            ld = decl
        else:
            ld = next((d for d in ctx.decls if d["name"] == chain[i] and list(d.get("chain") or []) == prefix), None)
        inh = _inherited_nested(ctx, ld, run, ix, refs, hdr_ctx)
        if inh:
            return inh
    return None


def _super_cands(ctx, decl, ix, sdk_methods, refs=None, final_top=None, hdr_ctx=None):
    """Доступные конструкторы суперкласса [(типы параметров, есть ли параметры-типы)] и его имя.

    None вместо списка — суперкласс неизвестен (мод, неразрешённый тип): вызов не нужен."""
    ext = decl.get("ext")
    if decl["kind"] != "class" or not ext:
        return None, None
    run = _first_super_run(ext)
    if not run:
        return None, None
    scoped = _resolve_super(ctx, run, decl, ix, refs, hdr_ctx)
    if scoped:
        status, full = "ok", scoped
    else:
        r = ix.resolve_run(ctx, {"run": run, "where": "extends"})
        if not r.fqn:
            return None, None
        status = r.status
        full = r.fqn + ("." + ".".join(r.nested) if r.nested else "")
    ft = final_top or {}
    sub_tp = set(decl.get("tparams") or ())
    if status == "jdk":
        info = sdk_methods.get(full) if sdk_methods else None
        if info is not None:
            return [(_desc_params(d), False) for d, acc in (info.get("ctors") or []) if acc & 0x0005], full
    elif status in ("missing", "missing_nested") and ix.jre is not None and ix.jre.has(full):
        return [(ps, False) for ps in ix.jre.ctors(full)], full
    elif status == "ok" and refs is not None:
        t = ix.types.get(full)
        if t is not None and not t.get("mod"):
            data = refs.get(t["file"])
            ps = header_ctor_params(data, full, allow_private=(t["file"] == ctx.rel))   # вложенные классы одного файла — соседи
            if ps is not None:
                sd = _decl_of(data, full) or {}
                sup_tp = [seg[0] for seg in _split_top_commas(sd.get("tp_toks") or []) if seg] \
                    or list(sd.get("tparams") or ())
                args = _super_args(ext)
                sup_args = dict(zip(sup_tp, args)) if args and len(args) == len(sup_tp) else None
                res_ctx = hdr_ctx.get(t["file"], ctx) if hdr_ctx else ctx
                cand = [([_final_type(toks, ctx, ix, ft, sub_tp, sup_args, tps, res_ctx=res_ctx) + "[]" * d
                          for toks, d in p], bool(tps)) for p, tps in ps]
                return cand, full
    return None, full


def _call_from_cands(cand, want_arity=None):
    """Вызов super(...) по кандидатам: (вызов | None, убрать ли extends)."""
    if cand is None:
        return (None, False)
    if any(len(p) == 0 for p, _ in cand):
        return (None, False)
    if not cand:
        return (None, True)
    arities = {}
    for p, _ in cand:
        arities[len(p)] = arities.get(len(p), 0) + 1
    cand = sorted(cand, key=lambda x: (x[1], arities[len(x[0])] > 1,
                                       want_arity is not None and len(x[0]) != want_arity, len(x[0]), x[0]))
    return ("super(" + ", ".join(_cast_arg(t) for t in cand[0][0]) + ");", False)


def super_call_for(ctx, decl, ix, sdk_methods, refs=None, final_top=None, want_this=None, hdr_ctx=None,
                   self_types=None, want_super=None):
    """(вызов super/this для конструктора | None, убрать ли extends).

    Суперкласс SDK, JRE-заглушка или шапочка: берём доступный конструктор (предпочтительно без
    аргументов и без параметров-типов) и передаём приведённые null. None в первом элементе —
    суперкласс неизвестен или у него есть конструктор без аргументов: вызов не нужен.
    self_types — типы параметров текущего конструктора: его самого из кандидатов this(...) исключаем."""
    cand, _full = _super_cands(ctx, decl, ix, sdk_methods, refs, final_top, hdr_ctx)
    ft = final_top or {}
    sub_tp = set(decl.get("tparams") or ())
    if want_this is not None and refs is not None:
        # this(...) ведёт только к конструктору, который сам не зовёт this(...) — иначе циклы
        own = ctx.pkg + "." + ".".join(list(decl.get("chain") or []) + [decl["name"]])
        parts = list(decl.get("chain") or []) + [decl["name"]]
        data = refs.get(ctx.rel) or {}
        ms = [m for m in data.get("methods", []) if m.get("ctor") and list(m.get("chain") or []) == parts]
        ps = header_ctor_params(data, own, allow_private=True) or []
        for m, (p, tps) in zip(ms, ps):
            if len(p) != want_this or tps:
                continue
            types = [_final_type(toks, ctx, ix, ft, sub_tp, None, tps) + "[]" * d for toks, d in p]
            if self_types is not None and types == self_types:
                continue
            if (m.get("call") or "").startswith("this"):
                continue
            return ("this(" + ", ".join(_cast_arg(t) for t in types) + ");", False)
    return _call_from_cands(cand, want_super)


_NO_SPACE_BEFORE = {".", ",", ">", "]", "...", "[", ">>", "<", "<<"}
_NO_SPACE_AFTER = {".", "<", "[", "<<"}


def _join_tokens(toks):
    out = ""
    prev = None
    for t in toks:
        if out and t not in _NO_SPACE_BEFORE and prev not in _NO_SPACE_AFTER:
            out += " "
        out += t
        prev = t
    return out


def _component_default(comp):
    """Значение по умолчанию для компонента записи: (Тип) null или 0/false."""
    toks = [t for t in comp if t != "final"]
    if len(toks) >= 2 and toks[-1][:1].isalpha() and toks[-1] not in PRIMS and toks[-2] != ".":
        toks = toks[:-1]
    if toks and toks[-1] == "...":
        toks = toks[:-1] + ["[", "]"]
    dims = 0
    while toks and toks[-1] == "]":
        toks = toks[:-1]
        if toks and toks[-1] == "[":
            toks = toks[:-1]
            dims += 1
    if dims and len(toks) >= 2 and toks[-1][:1].isalpha() and toks[-1] not in PRIMS and toks[-2] != ".":
        toks = toks[:-1]
    toks = toks + ["[", "]"] * dims
    if len(toks) == 1 and toks[0] in PRIMS and toks[0] != "void":
        return _default_arg(toks[0])
    return "(" + _join_tokens(toks) + ") null"


_SIMPLE_ARG = re.compile(r"""^(?:null|true|false|-?\d[\w.]*[lLfFdD]?|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')$""")
_IDENT_RE = re.compile(r"^[A-Za-z_$][\w$]*$")
_MEMBER_RE = re.compile(r"^\.([A-Za-z_$][\w$]*)(?:\(([^()]*)\))?")


def _split_call_args(inner):
    args = []
    depth = 0
    cur = ""
    for ch in inner:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            args.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        args.append(cur.strip())
    return args


def simple_call(call, param_names):
    """Явный вызов super/this, аргументы которого — параметры конструктора, литералы и вызовы методов на них."""
    if not call:
        return None
    m = re.match(r"^(super|this)\s*\((.*)\)\s*;?\s*$", call.strip(), re.S)
    if not m:
        return None
    args = _split_call_args(m.group(2))
    for a in args:
        if _SIMPLE_ARG.match(a):
            continue
        root = None
        for pn in param_names:
            if pn and (a == pn or a.startswith(pn + ".")):
                root = pn
                break
        if root is None:
            return None
        rest = a[len(root):]
        while rest:
            mm = _MEMBER_RE.match(rest)
            if not mm:
                return None
            for sub in (mm.group(2) or "").split(","):
                sub = sub.strip()
                if sub and not (_IDENT_RE.match(sub) or _SIMPLE_ARG.match(sub)):
                    return None
            rest = rest[mm.end():]
    return m.group(1) + "(" + ", ".join(args) + ");"


def _param_names(params_toks):
    return [_split_param(p)[2] for p in _split_top_commas(params_toks or [])]


_CTOR_MODS = ("public", "protected", "private", "static", "final", "abstract", "native", "synchronized", "strictfp")


def _ctor_mod_start(toks, i, open_idx):
    q = i
    while q > open_idx + 1:
        x = toks[q - 1].text
        if x in _CTOR_MODS:
            q -= 1
            continue
        if x[:1] == ">":
            depth = x.count(">")
            k = q - 1
            while k > open_idx and depth > 0:
                k -= 1
                depth += toks[k].text.count("<") - toks[k].text.count(">")
            q = k
            continue
        break
    return q


def cross_pkg_subclasses(ix, hdr_ctx, mod_ctx, refs=None):
    """fqn суперкласса → пакеты его прямых подклассов (шапочки и мод)."""
    out = {}
    for ctx in list(hdr_ctx.values()) + list(mod_ctx.values()):
        for d in ctx.decls:
            if d["kind"] != "class" or not d.get("ext"):
                continue
            run = _first_super_run(d["ext"])
            if not run:
                continue
            scoped = _resolve_super(ctx, run, d, ix, refs, hdr_ctx)
            if scoped:
                out.setdefault(scoped, set()).add(ctx.pkg)
                continue
            r = ix.resolve_run(ctx, {"run": run, "where": "extends"})
            if r.fqn:
                full = r.fqn + ("." + ".".join(r.nested) if r.nested else "")
                out.setdefault(full, set()).add(ctx.pkg)
    return out


def fix_ctors(text, ctx, ix, sdk_methods, hdr_ctx, mod_ctx, refs, final_top=None, cross=None):
    """Тела конструкторов — только throw; у классов без конструкторов появляется конструктор без аргументов."""
    toks = lex(text)
    types = scan_types(toks)
    decls = {tuple(d["chain"]) + (d["name"],): d for d in ctx.decls}
    nested_open = {t["open"] for t in types}
    repls = []
    data = refs.get(ctx.rel) or {}
    for t in types:
        d = decls.get(tuple(t["chain"]) + (t["name"],))
        if d is None or t["kind"] not in ("class", "record"):
            continue
        if t["kind"] == "record":
            # канонический конструктор создаст компилятор по компонентам; явные (в т.ч. компактные)
            # конструкторы убираем — иначе они не канонические или рекурсивные
            i = t["open"] + 1
            while i < t["close"]:
                tk = toks[i]
                if tk.text == "{" or i in nested_open:
                    i = skip_balanced(toks, i)
                    continue
                if tk.kind == "ident" and tk.text == t["name"] and i + 1 < t["close"] \
                        and toks[i + 1].text in ("(", "{") \
                        and (i == 0 or toks[i - 1].text in (";", "{", "}", "public", "protected", "private")):
                    j = i + 1
                    if toks[j].text == "(":
                        j = skip_balanced(toks, j)
                        while j < t["close"] and toks[j].text not in ("{", ";"):
                            j += 1
                    if j < t["close"] and toks[j].text == "{":
                        end = skip_balanced(toks, j)
                        q = i
                        while q > t["open"] + 1 and toks[q - 1].text in ("public", "protected", "private", "final",
                                                                           "strictfp", "@"):
                            q -= 1
                        repls.append((toks[q].start, toks[end - 1].end, ""))
                        i = end
                        continue
                i += 1
            continue
        chain = list(d.get("chain") or []) + [d["name"]]
        ref_ctors = [m for m in data.get("methods", []) if m.get("ctor") and list(m.get("chain") or []) == chain]
        widen = False
        if cross:
            own_full = ctx.pkg + "." + ".".join(chain)
            widen = any(pkg != ctx.pkg for pkg in cross.get(own_full, ()))
        cand, _sup = _super_cands(ctx, d, ix, sdk_methods, refs, final_top, hdr_ctx)
        base_call, drop = _call_from_cands(cand)
        ft0 = final_top or {}
        sub_tp0 = set(d.get("tparams") or ())
        n_ctors = 0
        i = t["open"] + 1
        while i < t["close"]:
            tk = toks[i]
            if tk.text == "{":
                i = skip_balanced(toks, i)
                continue
            if i in nested_open:
                i = skip_balanced(toks, i)
                continue
            if tk.kind == "ident" and tk.text == t["name"] and i + 1 < t["close"] and toks[i + 1].text == "(" \
                    and (i == 0 or toks[i - 1].text in (";", "{", "}", "public", "protected", "private")):
                close_paren = skip_balanced(toks, i + 1)
                j = close_paren
                while j < t["close"] and toks[j].text != "{":
                    if toks[j].text == ";":
                        break
                    j += 1
                if j < t["close"] and toks[j].text == "{":
                    n_ctors += 1
                    ref_m = ref_ctors[n_ctors - 1] if n_ctors - 1 < len(ref_ctors) else None
                    plist = [x.text for x in toks[i + 2:close_paren - 1]]
                    plist = [p for p in _split_top_commas(plist) if p]
                    nparams = len(plist)
                    self_types = [_final_type(_split_param(p)[0], ctx, ix, ft0, sub_tp0, None, None)
                                  + "[]" * _split_param(p)[1] for p in plist]
                    body_call = None
                    want_this = None
                    want_super = None
                    if not drop and ref_m is not None and len(_split_top_commas(ref_m.get("params") or [])) == nparams:
                        call = ref_m.get("call")
                        if call is not None and "(" in call:
                            nargs = len(_split_call_args(call[call.index("(") + 1:call.rindex(")")]))
                            sc = simple_call(call, _param_names(ref_m.get("params")))
                            if sc and sc.startswith("super") and cand is not None \
                                    and not any(len(p) == nargs for p, _ in cand):
                                sc = None              # у суперкласса нет конструктора с таким числом аргументов
                            if sc:
                                body_call = sc
                            elif call.startswith("this"):
                                want_this = nargs
                            else:
                                want_super = nargs
                    if body_call is None:
                        if drop:
                            body_call = ""          # extends убран: вызывать нечего
                        else:
                            call, _drop = super_call_for(ctx, d, ix, sdk_methods, refs, final_top, want_this=want_this,
                                                        hdr_ctx=hdr_ctx, self_types=self_types, want_super=want_super)
                            body_call = call or ""
                    body_end = skip_balanced(toks, j)
                    repls.append((toks[j].end, toks[body_end - 1].start,
                                  " " + (body_call + " " if body_call else "") + "throw new UnsupportedOperationException(); "))
                    if widen:
                        q = _ctor_mod_start(toks, i, t["open"])
                        mods = [toks[k].text for k in range(q, i)]
                        if not any(x in ("public", "protected", "private") for x in mods):
                            repls.append((toks[q].start, toks[q].start, "public "))
                    i = body_end
                    continue
            i += 1
        call = base_call
        if t["kind"] == "class" and n_ctors == 0:
            body = "{ " + (call + " " if call else "") + "}"
            repls.append((toks[t["open"]].end, toks[t["open"]].end, "\npublic " + t["name"] + "() " + body))
        if drop:
            for q in range(t["open"] - 1, -1, -1):
                if toks[q].text == "extends":
                    e = q + 1
                    while e < t["open"] and toks[e].text != "implements":
                        e += 1
                    repls.append((toks[q].start, toks[e].start, ""))
                    break
    repls.sort(key=lambda x: -x[0])
    out = text
    for a, b, r in repls:
        out = out[:a] + r + out[b:]
    return out


def rewrite_text(text, ctx, ix, final_top, is_mod, debug=False, file_pkg=None, comp_pkgs=None, emitted_tops=None):
    """file_pkg — пакет итогового файла; comp_pkgs — пакеты, которые есть в компиляции;
    emitted_tops — типы верхнего уровня, которые попадают в компиляцию."""
    relocated = file_pkg is not None and file_pkg != ctx.pkg
    toks = lex(text)
    n = len(toks)
    repls = []
    add_imports = set()
    handled = [False] * n
    if relocated:
        for q in range(n):
            if toks[q].text == "package":
                e = q + 1
                while e < n and toks[e].text != ";":
                    e += 1
                repls.append((toks[q + 1].start, toks[e - 1].end, file_pkg))
                break

    def apply_top(top, first_tok_idx, idx, parts, r):
        """Переписать префикс имени типа (от первого токена до простого имени включительно)."""
        if top not in final_top:
            return
        new_top = final_top[top]
        new_pkg, new_simple = new_top.rsplit(".", 1)
        old_simple = top.rsplit(".", 1)[-1]
        if idx == 0:
            # простое имя: через импорт (импорт переписан отдельно), тот же пакет, локально или java.lang
            if parts[0] in ctx.single or parts[0] in ctx.local:
                if parts[0] == old_simple and new_simple != old_simple:
                    t = toks[first_tok_idx]
                    repls.append((t.start, t.end, new_simple))
                if relocated and parts[0] not in ctx.single and new_pkg != file_pkg:
                    add_imports.add(new_top)          # пакет файла изменился: нужен явный импорт
                return
            if parts[0] == old_simple:
                if new_pkg != file_pkg:
                    add_imports.add(new_top)
                if new_simple != old_simple:
                    t = toks[first_tok_idx]
                    repls.append((t.start, t.end, new_simple))
                return
            # вложенный тип, на который ссылаются простым именем (импорт по требованию, тот же пакет,
            # наследование): имя не меняется, но при переносе пакета нужен явный импорт
            if new_pkg != file_pkg and r is not None and r.fqn and r.fqn.startswith(top + ".") \
                    and not getattr(r, "inh", False):
                add_imports.add(new_top + r.fqn[len(top):])
            return
        a = toks[first_tok_idx].start
        b = toks[first_tok_idx + 2 * idx].end
        repls.append((a, b, new_top))

    i = 0
    while i < n:
        t = toks[i]
        if t.text == "import":
            j = i + 1
            static = False
            if toks[j].text == "static":
                static = True
                j += 1
            k = j
            while k < n and toks[k].text != ";":
                k += 1
            for q in range(i, min(k + 1, n)):
                handled[q] = True
            name_toks = toks[j:k]
            star = any(x.text == "*" for x in name_toks)
            if star and not static and comp_pkgs is not None:
                owner_text = "".join(x.text for x in name_toks[:-2])
                r = ix.resolve_fqn(owner_text, 0)
                is_type = r.status in ("ok", "jdk", "missing") and not r.nested
                if is_type:
                    keep = r.status == "jdk" or r.top in final_top or r.top in (emitted_tops or ())
                else:
                    keep = owner_text in comp_pkgs
                repl = ""
                if not keep:
                    if "carnisjdk." + owner_text in comp_pkgs:
                        repl = "import carnisjdk." + owner_text + ".*;"
                    repls.append((toks[i].start, toks[k].end, repl))
                elif relocated and not is_type and "carnisjdk." + owner_text in comp_pkgs:
                    repls.append((toks[k].end, toks[k].end, "\nimport carnisjdk." + owner_text + ".*;"))
            if not star and name_toks:
                if static:
                    owner = name_toks[:-1]
                    while owner and owner[-1].text == ".":
                        owner = owner[:-1]
                    if owner:
                        owner_text = "".join(x.text for x in owner)
                        r = ix.resolve_fqn(owner_text, 0)
                        if r.status in ("ok", "missing", "jdk") and not r.nested and r.top in final_top:
                            b = 2 * r.idx
                            repls.append((owner[0].start, owner[b].end, final_top[r.top]))
                        elif not is_mod and comp_pkgs is not None and not import_known(r, ix, emitted_tops, final_top):
                            repls.append((toks[i].start, toks[k].end, ""))
                else:
                    full = "".join(x.text for x in name_toks)
                    r = ix.resolve_fqn(full, 0)
                    full_fqn = (r.fqn + ("." + ".".join(r.nested) if r.nested else "")) if r.fqn else None
                    if r.status == "jdk" and r.nested and full_fqn in final_top:
                        repls.append((name_toks[0].start, name_toks[-1].end, final_top[full_fqn]))
                    elif r.status in ("ok", "missing", "jdk") and r.top in final_top:
                        new_top = final_top[r.top]
                        tail = ".".join(full.split(".")[len(r.top.split(".")):])
                        repls.append((name_toks[0].start, name_toks[-1].end, new_top + ("." + tail if tail else "")))
                    elif not is_mod and comp_pkgs is not None and not import_known(r, ix, emitted_tops, final_top):
                        repls.append((toks[i].start, toks[k].end, ""))
            i = k + 1
            continue
        i += 1
    i = 0
    while i < n:
        t = toks[i]
        if handled[i] or t.kind != "ident" or t.text in KEYWORDS or t.text in ctx.tparams:
            i += 1
            continue
        j = i + 1
        parts = [t.text]
        while j + 1 < n and toks[j].text == "." and toks[j + 1].kind == "ident" and toks[j + 1].text not in KEYWORDS:
            parts.append(toks[j + 1].text)
            j += 2
        if not any(p[:1].isupper() or p[:1] == "$" for p in parts):
            i = j
            continue
        prev = toks[i - 1].text if i > 0 else None
        nxt = toks[j].text if j < n else None
        if len(parts) == 1 and parts[0] in ctx.names and prev not in ("new", "@", ".") and nxt not in (".", "<", "("):
            i = j
            continue
        if not is_mod and len(parts) == 1 and (parts[0] in ctx.names or parts[0] in ctx.static_members):
            i = j
            continue
        r = ix.resolve_run(ctx, {"run": ".".join(parts), "where": "mod" if is_mod else "type"})
        if r.status == "missing_jdk_nested" and r.fqn in final_top:
            repls.append((toks[i].start, toks[j - 1].end, final_top[r.fqn]))
        elif r.status in ("ok", "missing", "missing_nested", "jdk") and r.top in final_top and r.idx is not None:
            idx = 0 if len(parts) == 1 else r.idx
            if idx < len(parts):
                apply_top(r.top, i, idx, parts, r)
        elif r.status == "jdk" and r.fqn and relocated and len(parts) == 1 and r.idx == 0 \
                and parts[0] not in ctx.single and parts[0] not in ctx.local:
            # пакет файла изменился (carnisjdk): простое имя класса SDK теперь нужно импортировать
            pkg = r.fqn.rsplit(".", 1)[0]
            if pkg != file_pkg and not (pkg == "java.lang" and r.fqn.count(".") == 2):
                add_imports.add(r.fqn)
            if debug:
                print("   rewrite:", ".".join(parts), "| prev", prev, "| next", nxt, "|", r.status, r.top, r.idx,
                      "-> idx", idx, "| final:", final_top.get(r.top))
        i = j
    repls.sort(key=lambda x: -x[0])
    out = text
    for a, b, s in repls:
        out = out[:a] + s + out[b:]
    if add_imports:
        lines = out.split("\n")
        pos = 0
        for li, line in enumerate(lines):
            if line.startswith("package "):
                pos = li + 1
                break
        imp = ["import " + x + ";" for x in sorted(add_imports)]
        lines[pos:pos] = imp
        out = "\n".join(lines)
    return out


def _exception_ext(kind, name):
    """Заглушка-исключение должна быть Throwable: наследуем Exception/Error/Throwable."""
    if kind != "class":
        return ""
    for suffix, base in (("Exception", "Exception"), ("Throwable", "Throwable"), ("Error", "Error")):
        if name.endswith(suffix):
            return " extends java.lang." + base
    return ""


def pick_kind(s):
    kinds = set(s["kinds"])
    for k in ("@interface", "interface", "enum", "class"):
        if k in kinds:
            return k
    return "class"


def emit_stub(fqn, stubs, final_top, out_dir):
    s = stubs[fqn]
    kind = pick_kind(s)
    name = fqn.rsplit(".", 1)[-1]
    tp = "<" + ", ".join(f"T{i + 1}" for i in range(s["arity"])) + ">" if s["arity"] else ""
    body = []
    members = dict(s["members"])
    if kind == "enum":
        consts = [m for m, k in members.items() if k == "const"]
        others = {m: k for m, k in members.items() if k != "const"}
        if not consts:
            consts = ["__STUB__"]
        body.append("    " + ", ".join(consts) + ";")
        for m, k in sorted(others.items()):
            body.append(f"    public static final Object {m} = null;" if k == "f" else f"    public static Object {m}(Object... a) {{ return null; }}")
    elif kind == "@interface":
        for el, et in sorted(s["elements"].items()):
            if et.startswith("enum:"):
                et = et[5:]
                et = final_top.get(et, et)
            elif et == "ann":
                et = "String"
            body.append(f"    {et} {el}();")
    else:
        if kind == "class":
            body.append(f"    public {name}() {{ }}")
            body.append(f"    public {name}(Object... a) {{ }}")
        for m, k in sorted(members.items()):
            if kind == "interface":
                body.append(f"    Object {m} = null;" if k != "m" else f"    static Object {m}(Object... a) {{ return null; }}")
            else:
                body.append(f"    public static final Object {m} = null;" if k != "m" else f"    public static Object {m}(Object... a) {{ return null; }}")
    for nname, child in sorted(s["nested"].items()):
        body.append(emit_nested(child, stubs, "    "))
    if s["parent"] is None:
        top_final = final_top.get(fqn, fqn)
        pkg, simple = top_final.rsplit(".", 1)
        if kind == "class":
            body = [f"    public {simple}() {{ }}", f"    public {simple}(Object... a) {{ }}"] + body[2:]
        ext = _exception_ext(kind, name)
        head = {"class": f"public class {simple}{tp}{ext}", "interface": f"public interface {simple}{tp}",
                "enum": f"public enum {simple}", "@interface": f"public @interface {simple}"}[kind]
        text = f"package {pkg};\n\n{head} {{\n" + "\n".join(body) + "\n}\n"
        dst = os.path.join(out_dir, *pkg.split("."), simple + ".java")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8") as fh:
            fh.write(text)
        return dst
    head = {"class": f"public static class {name}{tp}", "interface": f"public static interface {name}{tp}",
            "enum": f"public static enum {name}", "@interface": f"public static @interface {name}"}[kind]
    return head + " {\n" + "\n".join(body) + "\n}"


_TYPE_NAME_RE = re.compile(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*")


def emit_jre_stub(fqn, stubs, final_top, out_dir, ix, sdk_methods):
    def map_simple(t):
        if t in final_top:
            return final_top[t]
        parts = t.split(".")
        for j in range(len(parts) - 1, 0, -1):
            top = ".".join(parts[:j])
            if top in final_top:
                return final_top[top] + "." + ".".join(parts[j:])
        return t

    def map_name(t):
        return _TYPE_NAME_RE.sub(lambda mo: map_simple(mo.group(0)), t)

    r = Renderer(ix.jre, map_name, sdk_methods, sdk_methods)
    wanted = {k for k, s in stubs.items() if s["parent"] == fqn and s.get("jre")}
    hint = [k for k, s in sorted(stubs.items()) if s["parent"] == fqn and not s.get("jre")]
    separate = {k for k, s in stubs.items() if s["parent"] is None and k != fqn and ix.jre.within(k, fqn)}
    text = r.render_top(fqn, wanted, separate)
    if hint:
        lines = text.rstrip("\n").split("\n")
        lines[-1:] = [emit_nested(child, stubs, "    ") for child in hint] + ["}"]
        text = "\n".join(lines) + "\n"
    top_final = final_top.get(fqn, fqn)
    pkg, simple = top_final.rsplit(".", 1)
    dst = os.path.join(out_dir, *pkg.split("."), simple + ".java")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(text)
    return dst


def emit_nested(fqn, stubs, indent):
    s = stubs[fqn]
    kind = pick_kind(s)
    name = fqn.rsplit(".", 1)[-1]
    tp = "<" + ", ".join(f"T{i + 1}" for i in range(s["arity"])) + ">" if s["arity"] else ""
    body = []
    members = dict(s["members"])
    if kind == "enum":
        consts = [m for m, k in members.items() if k == "const"] or ["__STUB__"]
        body.append(indent + "    " + ", ".join(consts) + ";")
    for m, k in sorted(members.items()):
        if k == "const":
            continue
        body.append(indent + (f"    public static final Object {m} = null;" if k != "m" else f"    public static Object {m}(Object... a) {{ return null; }}"))
    for nname, child in sorted(s["nested"].items()):
        body.append(emit_nested(child, stubs, indent + "    "))
    if kind == "class":
        body = [indent + f"    public {name}() {{ }}", indent + f"    public {name}(Object... a) {{ }}"] + body
    ext = _exception_ext(kind, name)
    head = {"class": f"public static class {name}{tp}{ext}", "interface": f"public static interface {name}{tp}",
            "enum": f"public static enum {name}", "@interface": f"public static @interface {name}"}[kind]
    return indent + head + " {\n" + "\n".join(body) + "\n" + indent + "}"


# Статические hashCode у обёрток примитивов (Java 8+) в SDK отсутствуют: W.hashCode(x) → W.valueOf(x).hashCode()
_WRAPPER_HASH = {"Long", "Integer", "Double", "Float", "Short", "Byte", "Character", "Boolean"}


def sdk_gap_fixes(text):
    toks = lex(text)
    repls = []
    for i in range(len(toks) - 3):
        if toks[i].kind == "ident" and toks[i].text in _WRAPPER_HASH and toks[i + 1].text == "." \
                and toks[i + 2].text == "hashCode" and toks[i + 3].text == "(" \
                and (i == 0 or toks[i - 1].text not in (".", "new")):
            e = skip_balanced(toks, i + 3)
            repls.append((toks[i].start, toks[i + 3].end, toks[i].text + ".valueOf("))
            repls.append((toks[e - 1].start, toks[e - 1].end, ").hashCode()"))
    if not repls:
        return text
    out = text
    for a, b, r in sorted(repls, key=lambda x: -x[0]):
        out = out[:a] + r + out[b:]
    return out


POST_FIXES = [
    # UUID в SDK не реализует Comparable: снимаем границу, внутри класса она не используется
    ("net/minecraftforge/common/world/ForgeChunkManager.java",
     "class TicketOwner <T extends Comparable <? super T>>", "class TicketOwner <T>"),
    ("net/minecraftforge/common/world/ForgeChunkManager.java",
     "class TicketTracker <T extends Comparable <? super T>>", "class TicketTracker <T>"),
]
POST_REGEX = [
    # в старом authlib Type не импортирован: это java.lang.reflect.Type
    ("com/mojang/authlib/", re.compile(r"(?<![\w.$])Type(?:_[0-9a-f]{6})?(?=\s+[A-Za-z_$][\w$]*\s*[,)])"),
     "java.lang.reflect.Type"),
]


def post_fixes(rel, text):
    """Точечные правки шапочек, которые нельзя вывести из исходников."""
    for r, old, new in POST_FIXES:
        if rel == r:
            if text.count(old) != 1:
                print("   пост-правка не нашла шаблон:", r, old[:60])
            text = text.replace(old, new)
    for prefix, rx, repl in POST_REGEX:
        if rel.startswith(prefix):
            text = rx.sub(repl, text)
    return text


def cmd_emit(a):
    ix, refs, hdr_ctx, mod_ctx, mod_refs, mod_missing, mod_roots = build_index(a)
    plan = json.load(open(a.plan, encoding="utf-8"))
    final_top = plan["final_top"]
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    sdk_methods = json.load(open(a.sdkmethods, encoding="utf-8")) if getattr(a, "sdkmethods", None) else {}
    files = []
    mod_files = []
    cp_files = []
    cross = cross_pkg_subclasses(ix, hdr_ctx, mod_ctx, refs)
    emitted_tops = set(plan.get("closure_tops") or plan["closure"]) | set(ix.mod_tops)
    for st in plan["stubs"]:
        if st["parent"] is None:
            emitted_tops.add(st["top"])
    comp_pkgs = set()
    for top in emitted_tops:
        comp_pkgs.add(final_top.get(top, top).rsplit(".", 1)[0])
    for n in ix.sdk:
        parts = n.split(".")
        for i, part in enumerate(parts[:-1]):
            if part[:1].isupper() or part[:1] == "$" or part.isdigit():
                break
            comp_pkgs.add(".".join(parts[:i + 1]))
    # мод
    for rel, ctx in sorted(mod_ctx.items()):
        src_path = os.path.join(ctx.root, rel)
        text = open(src_path, encoding="utf-8", errors="replace").read()
        new_text = rewrite_text(text, ctx, ix, final_top, True, file_pkg=ctx.pkg, comp_pkgs=comp_pkgs,
                                emitted_tops=emitted_tops)
        new_text = sdk_gap_fixes(new_text)
        dst = os.path.join(out, "mod", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8") as fh:
            fh.write(new_text)
        files.append(dst)
        mod_files.append(dst)
    # заглушки
    stubs = {s["fqn"]: s for s in plan["stubs"]}
    for fqn, s in sorted(stubs.items()):
        if s["parent"] is None:
            if s.get("jre") and ix.jre is not None and ix.jre.has(fqn) and jre_api(fqn):
                f = emit_jre_stub(fqn, stubs, final_top, os.path.join(out, "stubs"), ix, sdk_methods)
            else:
                f = emit_stub(fqn, stubs, final_top, os.path.join(out, "stubs"))
            files.append(f)
            cp_files.append(f)
    # шапочки
    for rel in sorted(set(plan["closure"])):
        ctx = hdr_ctx[rel]
        src_path = os.path.join(os.path.abspath(a.hdr), rel)
        text = open(src_path, encoding="utf-8", errors="replace").read()
        tops_in_file = [ctx.pkg + "." + d["name"] for d in ctx.decls if not d["chain"]]
        top = next((t for t in tops_in_file if t in final_top), None)
        if top is None:
            top = ctx.pkg + "." + rel.rsplit("/", 1)[-1][:-5]
        new_top = final_top.get(top, top)
        pkg, simple = new_top.rsplit(".", 1)
        new_text = rewrite_text(text, ctx, ix, final_top, False, file_pkg=pkg, comp_pkgs=comp_pkgs,
                                emitted_tops=emitted_tops)
        new_text = fix_ctors(new_text, ctx, ix, sdk_methods, hdr_ctx, mod_ctx, refs, final_top=final_top, cross=cross)
        new_text = sdk_gap_fixes(new_text)
        new_text = post_fixes(rel, new_text)
        dst = os.path.join(out, "hdr", *pkg.split("."), simple + ".java")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8") as fh:
            fh.write(new_text)
        files.append(dst)
        cp_files.append(dst)
    with open(os.path.join(out, "files.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(files) + "\n")
    with open(os.path.join(out, "files_cp.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(cp_files) + "\n")
    with open(os.path.join(out, "files_mod.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(mod_files) + "\n")
    print(f"файлов для компиляции: {len(files)} (мод {len(mod_ctx)}, заглушки {len(plan['stubs'])}, шапочки {len(plan['closure'])})")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--refs", required=True)
    p.add_argument("--hdr", required=True)
    p.add_argument("--mod", action="append", required=True)
    p.add_argument("--sdk", required=True)
    p.add_argument("--javalang", default=None)
    p.add_argument("--jdksupers", default=None)
    p.add_argument("--sdkmethods", default=None)
    p.add_argument("--jre", default=None)
    p.add_argument("--jrenames", default=None)
    p.add_argument("--sdkstub", action="append", default=[])
    p.add_argument("--out", required=True)
    p = sub.add_parser("emit")
    p.add_argument("--plan", required=True)
    p.add_argument("--refs", required=True)
    p.add_argument("--hdr", required=True)
    p.add_argument("--mod", action="append", required=True)
    p.add_argument("--sdk", required=True)
    p.add_argument("--javalang", default=None)
    p.add_argument("--jdksupers", default=None)
    p.add_argument("--sdkmethods", default=None)
    p.add_argument("--jre", default=None)
    p.add_argument("--jrenames", default=None)
    p.add_argument("--sdkstub", action="append", default=[])
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "plan":
        return cmd_plan(a)
    return cmd_emit(a)


if __name__ == "__main__":
    sys.exit(main())
