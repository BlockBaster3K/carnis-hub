#!/usr/bin/env python3
"""Автоправки шапочек classpath по диагностике javac (этап 1).

  fix_abstract.py --stage stage1_NAME.json --emit emit_NAME --plan plan_NAME.json --out fix_NAME.json \
      --refs hdr/refs.json --hdr hdr/src --mod ДЕРЕВО --sdk sdk_classes.json --javalang java_lang.json \
      --jdksupers sdk_supers.json --sdkmethods sdk_methods.json

Правит только файлы шапочек (emit/hdr), мод не трогает:
  * «X is not abstract and does not override abstract method SIG in OWNER» — добавляет метод
    с стёртой сигнатурой (по сигнатуре OWNER из шапочки или SDK);
  * «overridden method does not throw EXC» — убирает EXC из throws метода;
  * «return type A is not compatible with B» — заменяет тип результата метода на B.
Код возврата: 0 — править нечего, 1 — правки внесены (нужна перекомпиляция), 2 — ошибка.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hdr_tool as H
from javalex import lex, skip_balanced, angle_balanced

PRIMS = H.PRIMS
THROW = "throw new UnsupportedOperationException();"


def split_commas(toks):
    return H._split_top_commas(toks)


def strip_parens(toks):
    if toks and toks[0] in ("(", "<") and toks[-1] in (")", ">"):
        return toks[1:-1]
    return toks


def sig_nparams(sig):
    if "(" not in sig:
        return 0
    i = sig.index("(")
    inner = sig[i + 1:sig.rindex(")")]
    if not inner.strip():
        return 0
    depth = 0
    n = 1
    for ch in inner:
        if ch in "<(":
            depth += 1
        elif ch in ">)":
            depth -= 1
        elif ch == "," and depth == 0:
            n += 1
    return n


def tparam_names(toks):
    if not toks:
        return []
    out = []
    for seg in split_commas(strip_parens(toks)):
        if seg and seg[0][:1].isalpha():
            out.append(seg[0])
    return out


def parse_bounds(toks, ctx, ix, final_top, bounds):
    """Параметры-типы → стёртые границы (по первой границе или Object)."""
    if not toks:
        return {}
    out = {}
    for seg in split_commas(strip_parens(toks)):
        if not seg:
            continue
        name = seg[0]
        rest = seg[1:]
        if rest and rest[0] == "extends":
            b = []
            for t in rest[1:]:
                if t == "&":
                    break
                b.append(t)
            out[name] = erase(b, ctx, ix, final_top, bounds)
        else:
            out[name] = "java.lang.Object"
    return out


def resolve_name(name, ctx, ix, final_top):
    r = ix.resolve_run(ctx, {"run": name, "where": "type"})
    if not r.fqn or r.status not in ("ok", "jdk", "missing", "missing_jdk_nested"):
        return name
    full = r.fqn + ("." + ".".join(r.nested) if r.nested else "")
    if full in final_top:
        return final_top[full]
    top = r.top
    if top in final_top:
        return final_top[top] + full[len(top):]
    return full


def erase(toks, ctx, ix, final_top, bounds):
    toks = list(toks)
    dims = 0
    while toks and toks[-1] == "]":
        toks = toks[:-1]
        if toks and toks[-1] == "[":
            toks = toks[:-1]
            dims += 1
    base = []
    for t in toks:
        if t == "<":
            break
        if t in ("?", "extends", "super", "&", "final"):
            continue
        base.append(t)
    name = "".join(base)
    if name in bounds:
        res = bounds[name]
    elif name in PRIMS:
        res = name
    else:
        res = resolve_name(name, ctx, ix, final_top)
    return res + "[]" * dims


def erase_param(toks, ctx, ix, final_top, bounds, k):
    toks = [t for t in toks if t != "final"]
    if len(toks) >= 2 and toks[-1][:1].isalpha() and toks[-1] not in PRIMS and toks[-2] != ".":
        toks = toks[:-1]
    dims = 0
    if toks and toks[-1] == "...":
        toks = toks[:-1]
        dims += 1
    while toks and toks[-1] == "]":
        toks = toks[:-1]
        if toks and toks[-1] == "[":
            toks = toks[:-1]
            dims += 1
    tp = erase(toks, ctx, ix, final_top, bounds) + "[]" * dims
    return f"{tp} a{k}"


def desc_return(desc):
    r = desc[desc.index(")") + 1:]
    dims = 0
    while r.startswith("["):
        dims += 1
        r = r[1:]
    if r == "V":
        return ""
    if r.startswith("L"):
        return r[1:-1].replace("/", ".").replace("$", ".") + "[]" * dims
    prim = {"Z": "boolean", "B": "byte", "S": "short", "I": "int", "J": "long", "F": "float", "D": "double",
            "C": "char"}[r]
    return prim + "[]" * dims


def split_top_str(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "<(":
            depth += 1
        elif ch in ">)":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def simple_str(t):
    """Простое имя типа из строки сигнатуры: java.util.Map<java.lang.String,?> → Map."""
    t = t.split("<")[0].split("[")[0].strip()
    return t.rsplit(".", 1)[-1]


def simple_toks(toks):
    return simple_str("".join(H._split_param(list(toks))[0]))


def sig_simple(sig):
    if not sig or "(" not in sig:
        return None
    inner = sig[sig.index("(") + 1:sig.rindex(")")]
    if not inner.strip():
        return []
    return [simple_str(x) for x in split_top_str(inner)]


def uses_navigable(ctx, decl, ix, hdr_ctx, depth=0):
    """Есть ли в иерархии класса java.util.NavigableMap (тогда reversed() должен возвращать NavigableMap)."""
    if depth > 6 or decl is None:
        return False
    for key in ("ext", "impl"):
        toks = decl.get(key) or []
        for seg in split_commas(toks):
            run = H._first_super_run(seg)
            if not run:
                continue
            r = ix.resolve_run(ctx, {"run": run, "where": "extends"})
            if not r.fqn:
                continue
            full = r.fqn + ("." + ".".join(r.nested) if r.nested else "")
            if full == "java.util.NavigableMap":
                return True
            t = ix.types.get(full)
            if t is None or t.get("mod") or t["file"] not in hdr_ctx:
                continue
            c2 = hdr_ctx[t["file"]]
            parts = full[len(c2.pkg) + 1:].split(".") if c2.pkg else full.split(".")
            d2 = next((d for d in c2.decls if d["name"] == parts[-1] and list(d["chain"]) == parts[:-1]), None)
            if uses_navigable(c2, d2, ix, hdr_ctx, depth + 1):
                return True
    return False


def method_text(owner, name, nparams, ix, refs, hdr_ctx, sdk_methods, final_top, sig=None):
    t = ix.types.get(owner)
    if t is not None and not t.get("mod"):
        rel = t["file"]
        ctx = hdr_ctx[rel]
        parts = owner[len(ctx.pkg) + 1:].split(".") if ctx.pkg else owner.split(".")
        chain = parts[:-1]
        decl = next((d for d in ctx.decls if d["name"] == parts[-1] and list(d["chain"]) == chain), None)
        if decl is None:
            return None
        methods = [m for m in refs.get(rel, {}).get("methods", [])
                   if not m.get("ctor") and m["name"] == name and list(m["chain"]) == parts]
        cands = [m for m in methods if len(split_commas(strip_parens(m["params"]))) == nparams] or methods
        if not cands:
            return None
        want = sig_simple(sig)
        if want is not None:
            exact = [m for m in cands if [simple_toks(p) for p in split_commas(strip_parens(m["params"]))] == want]
            if exact:
                cands = exact
        m = cands[0]
        bounds = parse_bounds(decl.get("tp_toks"), ctx, ix, final_top, {})
        bounds.update(parse_bounds(m.get("tparams"), ctx, ix, final_top, bounds))
        ret = erase(m["ret"], ctx, ix, final_top, bounds)
        params = [erase_param(p, ctx, ix, final_top, bounds, k)
                  for k, p in enumerate(split_commas(strip_parens(m["params"])))]
        tps = tparam_names(m.get("tparams"))
        tp_text = "<" + ", ".join(tps) + "> " if tps else ""
        return f"public {tp_text}{ret + ' ' if ret else ''}{name}({', '.join(params)}) {{ {THROW} }}", \
            [p.split(" ")[0] for p in params]
    if owner in ix.sdk:
        info = sdk_methods.get(owner)
        if not info:
            return None
        cands = [x for x in info["methods"] if x[0] == name]
        cands = [x for x in cands if len(H._desc_params(x[1])) == nparams] or cands
        if not cands:
            return None
        want = sig_simple(sig)
        if want is not None:
            exact = [x for x in cands if [simple_str(p) for p in H._desc_params(x[1])] == want]
            if exact:
                cands = exact
        desc = cands[0][1]
        params = H._desc_params(desc)
        ret = desc_return(desc)
        return f"public {ret + ' ' if ret else ''}{name}({', '.join(f'{p} a{k}' for k, p in enumerate(params))}) {{ {THROW} }}", \
            params
    return None


def find_type(types, ctx, chain, name):
    for i, d in enumerate(ctx.decls):
        if d["name"] == name and list(d["chain"]) == list(chain):
            if i < len(types):
                return types[i]
    return None


def body_has_method(toks, t, name, ptypes):
    """Есть ли в теле типа метод с тем же именем и теми же простыми типами параметров."""
    want = [simple_str(x) for x in ptypes]
    i = t["open"] + 1
    while i < t["close"]:
        tk = toks[i]
        if tk.text == "{":
            i = skip_balanced(toks, i)
            continue
        if tk.kind == "ident" and tk.text == name and i + 1 < t["close"] and toks[i + 1].text == "(" \
                and toks[i - 1].text not in (".", "new", "<", ">"):
            e = skip_balanced(toks, i + 1)
            params = split_commas(toks[i + 2:e - 1])
            if len(params) == len(want) and [simple_toks(p) for p in params] == want:
                return True
        i += 1
    return False


def method_name_pos(toks, t, name, nparams):
    """Индекс токена-имени метода с заданным числом параметров в теле типа."""
    i = t["open"] + 1
    while i < t["close"]:
        tk = toks[i]
        if tk.text == "{":
            i = skip_balanced(toks, i)
            continue
        if tk.kind == "ident" and tk.text == name and i + 1 < t["close"] and toks[i + 1].text == "(" \
                and toks[i - 1].text not in (".", "new", "<", ">"):
            e = skip_balanced(toks, i + 1)
            if len(split_commas(toks[i + 2:e - 1])) == nparams:
                return i
        i += 1
    return None


def enclosing_method(toks, types, off):
    """Объявление метода, в теле которого находится позиция off: (индекс имени, индекс '{')."""
    t = None
    for x in types:
        if toks[x["open"]].start < off < toks[x["close"]].start:
            if t is None or x["open"] > t["open"]:
                t = x
    if t is None:
        return None
    nested_open = {x["open"] for x in types}
    i = t["open"] + 1
    while i < t["close"]:
        tk = toks[i]
        if tk.text == "{" or i in nested_open:
            i = skip_balanced(toks, i)
            continue
        if tk.kind == "ident" and i + 1 < t["close"] and toks[i + 1].text == "(" and toks[i - 1].text not in (".", "new"):
            e = skip_balanced(toks, i + 1)
            j = e
            while j < t["close"] and toks[j].text not in ("{", ";"):
                j += 1
            if j < t["close"] and toks[j].text == "{":
                end = skip_balanced(toks, j)
                if toks[j].start <= off <= toks[end - 1].start:
                    return i, j
                i = end
                continue
        i += 1
    return None


def add_throws(text, path, line_no, exc):
    """Добавить исключение в throws объявления метода, в теле которого находится строка line_no."""
    toks = lex(text)
    off = 0
    for _ in range(line_no - 1):
        nl = text.index("\n", off)
        off = nl + 1
    types = H.scan_types(toks)
    em = enclosing_method(toks, types, max(off, text.index("\n", off) - 1))
    if em is None:
        return None
    _i, j = em
    decl = text[toks[j].start - 400:toks[j].start] if j else ""
    k = toks[j].start - 1
    while k >= 0 and text[k] in " \t":
        k -= 1
    head = text[:k + 1]
    m = re.search(r"\bthrows\b([^)]*)$", head)
    if m:
        if exc in [x.strip() for x in m.group(1).split(",")]:
            return None
        return head + ", " + exc + text[k + 1:]
    return head + " throws " + exc + text[k + 1:]


def remove_from_throws(line, exc):
    m = re.search(r"\bthrows\b\s+([^{;]*?)(\s*[{;])", line)
    if not m:
        return line
    items = [x.strip() for x in m.group(1).split(",") if x.strip()]
    simple = exc.rsplit(".", 1)[-1]
    kept = [x for x in items if x != exc and x.rsplit(".", 1)[-1].split("<")[0] != simple]
    if len(kept) == len(items):
        return line
    if kept:
        repl = "throws " + ", ".join(kept) + m.group(2)
    else:
        repl = m.group(2).lstrip()
    return line[:m.start()] + repl + line[m.end():]


def replace_return(line, name, new_ret):
    rx = re.compile(r"^(\s*(?:(?:public|protected|private|static|final|abstract|synchronized|native|default|strictfp)\s+)*)"
                    r"((?:<.*?>\s*)?)((?:[\w$]+\.)*[\w$]+(?:<.*?>)?(?:\[\])*)\s+" + re.escape(name) + r"\s*\(")
    m = rx.match(line)
    if not m:
        return None
    return line[:m.start(3)] + new_ret + line[m.end(3):]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--emit", required=True)
    ap.add_argument("--refs", required=True)
    ap.add_argument("--hdr", required=True)
    ap.add_argument("--mod", action="append", required=True)
    ap.add_argument("--sdk", required=True)
    ap.add_argument("--javalang", default=None)
    ap.add_argument("--jdksupers", default=None)
    ap.add_argument("--sdkmethods", default=None)
    ap.add_argument("--sdkstub", action="append", default=[])
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    stage = json.load(open(a.stage, encoding="utf-8"))
    diags = [d for d in stage.get("diags", []) if d.get("severity") == "error"]
    if not diags:
        return 0
    ix, refs, hdr_ctx, mod_ctx, mod_refs, mod_missing, mod_roots = H.build_index(a)
    plan = json.load(open(a.plan, encoding="utf-8"))
    final_top = plan["final_top"]
    sdk_methods = json.load(open(a.sdkmethods, encoding="utf-8")) if a.sdkmethods else {}
    rev = {v: k for k, v in final_top.items()}
    out = os.path.abspath(a.emit)

    def to_orig(fqn):
        fqn = fqn.split("<")[0]
        parts = fqn.split(".")
        for j in range(len(parts), 0, -1):
            c = ".".join(parts[:j])
            if c in rev:
                return rev[c] + ("." + ".".join(parts[j:]) if j < len(parts) else "")
        return fqn

    rel_path = {}
    for rel in sorted(set(plan["closure"])):
        ctx = hdr_ctx[rel]
        tops_in_file = [ctx.pkg + "." + d["name"] for d in ctx.decls if not d["chain"]]
        top = next((t for t in tops_in_file if t in final_top), None)
        if top is None:
            top = ctx.pkg + "." + rel.rsplit("/", 1)[-1][:-5]
        new_top = final_top.get(top, top)
        pkg, simple = new_top.rsplit(".", 1)
        rel_path[rel] = os.path.join(out, "hdr", *pkg.split("."), simple + ".java")
    path_ctx = {v: hdr_ctx[k] for k, v in rel_path.items()}

    texts = {}
    fixes = []
    skipped = []
    used = set()

    def get_text(path):
        if path not in texts:
            texts[path] = open(path, encoding="utf-8").read()
        return texts[path]

    for d in diags:
        msg = d.get("message", "")
        path = d.get("file")
        line_no = d.get("lineNumber")
        if not path or not os.path.exists(path):
            continue
        m = re.match(r"^(\S+) is not abstract and does not override abstract method (.+) in (\S+)\s*$", msg, re.S)
        if m:
            cls = to_orig(m.group(1))
            sig = m.group(2).strip()
            owner = to_orig(m.group(3))
            name = sig[sig.index("(") - 1::-1]
            name = name[::-1].split(">")[-1]
            nparams = sig_nparams(sig)
            t = ix.types.get(cls)
            if t is None or t.get("mod"):
                skipped.append([path, line_no, "класс не найден среди шапочек: " + cls])
                continue
            ctx = hdr_ctx[t["file"]]
            parts = cls[len(ctx.pkg) + 1:].split(".") if ctx.pkg else cls.split(".")
            gen = method_text(owner, name, nparams, ix, refs, hdr_ctx, sdk_methods, final_top, sig)
            if gen is None:
                skipped.append([path, line_no, "нет сигнатуры владельца: " + owner + " " + sig])
                continue
            text, ptypes = gen
            if name == "reversed" and "SequencedMap" in text:
                decl = next((d for d in ctx.decls if d["name"] == parts[-1] and list(d["chain"]) == parts[:-1]), None)
                if uses_navigable(ctx, decl, ix, hdr_ctx):
                    text = text.replace("java.util.SequencedMap", "java.util.NavigableMap")
            fpath = rel_path[t["file"]]
            toks = lex(get_text(fpath))
            types = H.scan_types(toks)
            tt = find_type(types, ctx, parts[:-1], parts[-1])
            if tt is None:
                skipped.append([path, line_no, "тело типа не найдено: " + cls])
                continue
            key = (fpath, tuple(parts), name, tuple(ptypes))
            if key in used or body_has_method(toks, tt, name, ptypes):
                continue
            used.add(key)
            pos = toks[tt["close"]].start
            cur = texts[fpath]
            texts[fpath] = cur[:pos] + "\n" + text + cur[pos:]
            fixes.append({"kind": "add_method", "class": cls, "method": name, "owner": owner, "sig": sig,
                          "file": os.path.relpath(fpath, out), "text": text})
            continue
        m = re.search(r"overridden method does not throw (\S+)", msg)
        if m and line_no:
            exc = m.group(1)
            lines = get_text(path).split("\n")
            if 0 < line_no <= len(lines):
                new = remove_from_throws(lines[line_no - 1], exc)
                if new != lines[line_no - 1]:
                    key = (path, line_no, "throws", exc)
                    if key not in used:
                        used.add(key)
                        lines[line_no - 1] = new
                        texts[path] = "\n".join(lines)
                        fixes.append({"kind": "throws", "file": os.path.relpath(path, out), "line": line_no, "removed": exc})
            continue
        m = re.search(r"unreported exception ([\w.$]+); must be caught or declared to be thrown", msg)
        if m and line_no:
            exc = m.group(1)
            cur = get_text(path)
            new = add_throws(cur, path, line_no, exc)
            if new is None:
                skipped.append([path, line_no, "не найдено объявление метода для throws " + exc])
                continue
            key = (path, line_no, "add_throws", exc)
            if key not in used:
                used.add(key)
                fixes.append({"kind": "add_throws", "file": os.path.relpath(path, out), "line": line_no, "to": exc})
                texts[path] = new
            continue
        m = re.search(r"return type (\S+) is not compatible with (\S+)", msg)
        if m:
            first = msg.split("\n")[0]
            mm = re.match(r"^([\w$]+)\((.*?)\) in ([\w.$]+) cannot (?:implement|override)", first)
            if not mm:
                skipped.append([path, line_no, "не разобрано имя метода: " + first[:80]])
                continue
            name, sig, cls = mm.group(1), mm.group(2), to_orig(mm.group(3))
            new_ret = m.group(2)
            t = ix.types.get(cls)
            if t is None or t.get("mod") or t["file"] not in rel_path:
                skipped.append([path, line_no, "класс не найден среди шапочек: " + cls])
                continue
            ctx = hdr_ctx[t["file"]]
            parts = cls[len(ctx.pkg) + 1:].split(".") if ctx.pkg else cls.split(".")
            fpath = rel_path[t["file"]]
            cur = get_text(fpath)
            toks = lex(cur)
            types = H.scan_types(toks)
            tt = find_type(types, ctx, parts[:-1], parts[-1])
            pos = method_name_pos(toks, tt, name, sig_nparams(sig)) if tt is not None else None
            if pos is None:
                skipped.append([path, line_no, "не найдено объявление метода: " + name])
                continue
            line_idx = cur.count("\n", 0, toks[pos].start)
            lines = cur.split("\n")
            new = replace_return(lines[line_idx], name, new_ret)
            if new is None:
                skipped.append([path, line_no, "не разобрано объявление метода: " + name])
                continue
            key = (fpath, line_idx, "ret", new_ret)
            if key not in used and new != lines[line_idx]:
                used.add(key)
                fixes.append({"kind": "return", "file": os.path.relpath(fpath, out), "line": line_idx + 1,
                              "method": name, "from": m.group(1), "to": new_ret})
                lines[line_idx] = new
                texts[fpath] = "\n".join(lines)
            continue
    for path, text in texts.items():
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"fixes": fixes, "skipped": skipped}, fh, ensure_ascii=False, indent=1)
    print(f"правок: {len(fixes)}, пропущено: {len(skipped)}")
    for f in fixes[:12]:
        print("   +", f["kind"], f.get("class", f.get("file")), f.get("method", ""), f.get("to", f.get("removed", "")))
    for s in skipped[:12]:
        print("   ?", s)
    return 1 if fixes else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:      # noqa: BLE001
        import traceback
        traceback.print_exc()
        sys.exit(2)
