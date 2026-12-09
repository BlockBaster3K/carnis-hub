#!/usr/bin/env python3
"""Заглушки классов JDK по class-файлам JRE (каталог, выгруженный jimage.py).

  jre_stub.py --root jre_cls --names jre_names.json        # собрать список имён
  jre_stub.py --root jre_cls --test java.util.Map          # напечатать заглушку

Заглушка — исходный текст Java с настоящими супертипами, обобщёнными сигнатурами
(Signature), throws (Exceptions) и константами (ConstantValue); тела методов —
throw new UnsupportedOperationException(). Конструкторы вызывают super(...) с
значениями по умолчанию, если у суперкласса нет конструктора без аргументов.
"""
import argparse
import json
import os
import re
import struct
import sys

PRIMS = {"B": "byte", "C": "char", "D": "double", "F": "float", "I": "int", "J": "long", "S": "short", "Z": "boolean",
         "V": "void"}
ACC_PUBLIC, ACC_PRIVATE, ACC_PROTECTED, ACC_STATIC, ACC_FINAL, ACC_BRIDGE, ACC_VARARGS, ACC_NATIVE, ACC_ABSTRACT, \
    ACC_SYNTHETIC, ACC_INTERFACE, ACC_ANNOTATION, ACC_ENUM = (0x0001, 0x0002, 0x0004, 0x0008, 0x0010, 0x0040, 0x0080,
                                                              0x0100, 0x0400, 0x1000, 0x0200, 0x2000, 0x4000)
THROW = "throw new UnsupportedOperationException();"


def _u2(d, p):
    return struct.unpack_from(">H", d, p)[0]


def _u4(d, p):
    return struct.unpack_from(">I", d, p)[0]


def fqn(internal):
    return internal.replace("/", ".").replace("$", ".")


def parse_class(data):
    if data[:4] != b"\xca\xfe\xba\xbe":
        raise ValueError("не class-файл")
    pos = 8
    cp_count = _u2(data, pos)
    pos += 2
    cp = [None] * cp_count
    i = 1
    while i < cp_count:
        tag = data[pos]
        pos += 1
        if tag == 1:
            n = _u2(data, pos)
            pos += 2
            cp[i] = ("utf8", data[pos:pos + n].decode("utf-8", "replace"))
            pos += n
        elif tag == 3:
            cp[i] = ("int", struct.unpack_from(">i", data, pos)[0])
            pos += 4
        elif tag == 4:
            cp[i] = ("float", struct.unpack_from(">f", data, pos)[0])
            pos += 4
        elif tag == 5:
            cp[i] = ("long", struct.unpack_from(">q", data, pos)[0])
            pos += 8
            i += 1
        elif tag == 6:
            cp[i] = ("double", struct.unpack_from(">d", data, pos)[0])
            pos += 8
            i += 1
        elif tag == 7:
            cp[i] = ("class", _u2(data, pos))
            pos += 2
        elif tag == 8:
            cp[i] = ("string", _u2(data, pos))
            pos += 2
        elif tag in (9, 10, 11, 12, 17, 18):
            pos += 4
        elif tag == 15:
            pos += 3
        elif tag in (16, 19, 20):
            pos += 2
        else:
            raise ValueError("неизвестный тег пула констант %d" % tag)
        i += 1

    def utf(idx):
        e = cp[idx] if 0 < idx < cp_count else None
        return e[1] if e and e[0] == "utf8" else None

    def cls(idx):
        e = cp[idx] if 0 < idx < cp_count else None
        return utf(e[1]) if e and e[0] == "class" else None

    access, this_i, super_i, if_count = struct.unpack_from(">HHHH", data, pos)
    pos += 8
    ifaces = [cls(_u2(data, pos + 2 * k)) for k in range(if_count)]
    pos += 2 * if_count

    def attrs(p):
        cnt = _u2(data, p)
        p += 2
        out = []
        for _ in range(cnt):
            name = utf(_u2(data, p))
            ln = _u4(data, p + 2)
            out.append((name, data[p + 6:p + 6 + ln]))
            p += 6 + ln
        return out, p

    def members(p):
        cnt = _u2(data, p)
        p += 2
        out = []
        for _ in range(cnt):
            acc, ni, di = struct.unpack_from(">HHH", data, p)
            p += 6
            at, p = attrs(p)
            m = {"acc": acc, "name": utf(ni), "desc": utf(di), "sig": None, "exceptions": [], "const": None}
            for an, ab in at:
                if an == "Signature":
                    m["sig"] = utf(_u2(ab, 0))
                elif an == "Exceptions":
                    n = _u2(ab, 0)
                    m["exceptions"] = [cls(_u2(ab, 2 + 2 * k)) for k in range(n)]
                elif an == "ConstantValue":
                    ci = _u2(ab, 0)
                    e = cp[ci] if 0 < ci < cp_count else None
                    if e and e[0] == "string":
                        e = ("string", utf(e[1]))
                    m["const"] = e
            out.append(m)
        return out, p

    fields, pos = members(pos)
    methods, pos = members(pos)
    cattrs, pos = attrs(pos)
    sig = None
    inner = None
    for an, ab in cattrs:
        if an == "Signature":
            sig = utf(_u2(ab, 0))
        elif an == "InnerClasses":
            n = _u2(ab, 0)
            for k in range(n):
                ic, oc, nm, ia = struct.unpack_from(">HHHH", ab, 2 + 8 * k)
                if ic == this_i:
                    inner = (cls(oc), utf(nm), ia)
    return {"name": cls(this_i), "access": access, "super": cls(super_i), "ifaces": ifaces, "sig": sig,
            "inner": inner, "fields": fields, "methods": methods}


# ---------------------------------------------------------------- дескрипторы и сигнатуры
def desc_params(desc):
    out = []
    i = desc.index("(") + 1
    end = desc.index(")")
    while i < end:
        t, i = desc_type(desc, i)
        out.append(t)
    return out


def desc_ret(desc):
    return desc_type(desc, desc.index(")") + 1)[0]


def desc_type(desc, i):
    dims = 0
    while desc[i] == "[":
        dims += 1
        i += 1
    c = desc[i]
    if c == "L":
        j = desc.index(";", i)
        return fqn(desc[i + 1:j]) + "[]" * dims, j + 1
    return PRIMS[c] + "[]" * dims, i + 1


def desc_refs(desc):
    return {fqn(x) for x in re.findall(r"L([^;]+);", desc or "")}


class Sig:
    def __init__(self, s):
        self.s = s
        self.i = 0
        self.refs = set()

    def peek(self):
        return self.s[self.i] if self.i < len(self.s) else ""

    def take(self, c):
        if self.s[self.i] != c:
            raise ValueError("сигнатура %r: ждали %r на %d" % (self.s, c, self.i))
        self.i += 1

    def ident(self):
        j = self.i
        while self.i < len(self.s) and self.s[self.i] not in ".;[<>: ":
            self.i += 1
        return self.s[j:self.i]

    def tparams(self):
        if self.peek() != "<":
            return []
        self.take("<")
        out = []
        while self.peek() != ">":
            name = self.ident()
            bounds = []
            while self.peek() == ":":
                self.take(":")
                if self.peek() in (":", ">"):
                    continue
                bounds.append(self.ref())
            out.append((name, bounds))
        self.take(">")
        return out

    def targs(self):
        if self.peek() != "<":
            return None
        self.take("<")
        out = []
        while self.peek() != ">":
            c = self.peek()
            if c == "*":
                self.take("*")
                out.append("?")
            else:
                wild = ""
                if c in "+-":
                    wild = "? extends " if c == "+" else "? super "
                    self.take(c)
                out.append(wild + self.ref())
        self.take(">")
        return out

    def cls(self, name, args):
        full = fqn(name)
        self.refs.add(full)
        return full + ("<" + ", ".join(args) + ">" if args else "")

    def ref(self):
        c = self.peek()
        if c == "L":
            self.take("L")
            text = self.cls(self.ident(), self.targs())
            while self.peek() == ".":
                self.take(".")
                name = self.ident()
                args = self.targs()
                text += "." + name + ("<" + ", ".join(args) + ">" if args else "")
            self.take(";")
            return text
        if c == "T":
            self.take("T")
            name = self.ident()
            self.take(";")
            return name
        if c == "[":
            self.take("[")
            return self.jtype() + "[]"
        raise ValueError("сигнатура %r: ссылка на %d" % (self.s, self.i))

    def jtype(self):
        c = self.peek()
        if c in PRIMS:
            self.take(c)
            return PRIMS[c]
        return self.ref()


def parse_class_sig(sig):
    p = Sig(sig)
    tps = p.tparams()
    sup = p.ref() if p.peek() == "L" else None
    ifaces = []
    while p.i < len(p.s):
        ifaces.append(p.ref())
    return tps, sup, ifaces, p.refs


def parse_method_sig(sig):
    p = Sig(sig)
    tps = p.tparams()
    p.take("(")
    params = []
    while p.peek() != ")":
        params.append(p.jtype())
    p.take(")")
    ret = p.jtype()
    while p.peek() == "^":
        p.take("^")
        p.ref()
    return tps, params, ret, p.refs


def tparams_text(tps, m):
    if not tps:
        return ""
    parts = []
    for name, bounds in tps:
        b = [m(x) for x in bounds if x != "java.lang.Object"]
        parts.append(name + (" extends " + " & ".join(b) if b else ""))
    return "<" + ", ".join(parts) + ">"


def default_value(t):
    return {"boolean": "false", "byte": "(byte) 0", "short": "(short) 0", "int": "0", "long": "0L", "float": "0.0F",
            "double": "0.0D", "char": "(char) 0"}.get(t, "null")


def char_literal(v):
    if v == 10:
        return "'\\n'"
    if v == 13:
        return "'\\r'"
    if v == 9:
        return "'\\t'"
    if v == 92:
        return "'\\\\'"
    if v == 39:
        return "'\\''"
    if 32 <= v < 127:
        return "'" + chr(v) + "'"
    return "(char) %d" % v


def string_literal(s):
    out = '"'
    for ch in s:
        if ch == "\\":
            out += "\\\\"
        elif ch == '"':
            out += '\\"'
        elif ch == "\n":
            out += "\\n"
        elif ch == "\r":
            out += "\\r"
        elif ch == "\t":
            out += "\\t"
        elif ord(ch) < 32:
            out += "\\u%04x" % ord(ch)
        else:
            out += ch
    return out + '"'


def float_literal(v, suffix, cls):
    if v != v:
        return cls + ".NaN"
    if v == float("inf"):
        return cls + ".POSITIVE_INFINITY"
    if v == float("-inf"):
        return cls + ".NEGATIVE_INFINITY"
    return repr(v) + suffix


def kind_of(cf):
    a = cf["access"]
    if a & ACC_ANNOTATION:
        return "@interface"
    if a & ACC_INTERFACE:
        return "interface"
    if a & ACC_ENUM:
        return "enum"
    return "class"


class JRE:
    def __init__(self, root, names_file=None):
        self.root = root
        self._cache = {}
        self.names = set()
        self.paths = {}
        if names_file and os.path.exists(names_file):
            with open(names_file, encoding="utf-8") as fh:
                for line in fh:
                    line = line.rstrip("\n")
                    if line:
                        f, p = line.split("\t")
                        self.names.add(f)
                        self.paths[f] = p
        else:
            self.scan()

    def scan(self):
        self.names.clear()
        self.paths.clear()
        for dp, dn, fn in os.walk(self.root):
            for f in fn:
                if f.endswith(".class"):
                    p = os.path.relpath(os.path.join(dp, f), self.root).replace(os.sep, "/")
                    self.names.add(p[:-6].replace("/", ".").replace("$", "."))
                    self.paths[p[:-6].replace("/", ".").replace("$", ".")] = p

    def save_names(self, names_file):
        with open(names_file, "w", encoding="utf-8") as fh:
            for f in sorted(self.names):
                fh.write(f + "\t" + self.paths[f] + "\n")

    def has(self, f):
        return f in self.names

    def load(self, f):
        cf = self._cache.get(f)
        if cf is None:
            with open(os.path.join(self.root, self.paths[f]), "rb") as fh:
                cf = self._cache[f] = parse_class(fh.read())
        return cf

    def outer_of(self, f):
        cf = self.load(f)
        inner = cf["inner"]
        if inner and inner[0] and inner[1]:
            return fqn(inner[0])
        return None

    def top_of(self, f):
        seen = set()
        cur = f
        while cur is not None and cur not in seen:
            seen.add(cur)
            outer = self.outer_of(cur)
            if outer is None:
                return cur
            cur = outer
        return f

    def within(self, ref, top):
        """Вложенный ли класс ref (на любой глубине) в top."""
        seen = set()
        cur = ref
        while cur is not None and cur not in seen:
            if cur == top:
                return True
            seen.add(cur)
            if cur not in self.names:
                return False
            cur = self.outer_of(cur)
        return False

    def kind(self, f):
        return kind_of(self.load(f))

    def ctors(self, f):
        cf = self.load(f)
        return [desc_params(m["desc"]) for m in cf["methods"]
                if m["name"] == "<init>" and not m["acc"] & (ACC_PRIVATE | ACC_SYNTHETIC)]

    def arity(self, f):
        cf = self.load(f)
        if not cf["sig"]:
            return 0
        try:
            return len(parse_class_sig(cf["sig"])[0])
        except (ValueError, IndexError):
            return 0

    def abstract_methods(self, f):
        """Абстрактные методы класса и его супертипов JRE: [(имя, дескриптор)]."""
        out = []
        seen = set()
        queue = [f]
        while queue:
            cur = queue.pop()
            if cur in seen or cur not in self.names:
                continue
            seen.add(cur)
            cf = self.load(cur)
            for m in cf["methods"]:
                if m["name"] not in ("<init>", "<clinit>") and m["acc"] & ACC_ABSTRACT and not m["acc"] & ACC_SYNTHETIC:
                    out.append((m["name"], m["desc"]))
            if cf["super"]:
                queue.append(fqn(cf["super"]))
            queue.extend(fqn(x) for x in cf["ifaces"])
        return out


class Renderer:
    def __init__(self, jre, map_name, sdk_ctors=None, sdk_methods=None):
        self.jre = jre
        self.sdk_methods = sdk_methods or {}
        self.map_name = map_name
        self.sdk_ctors = sdk_ctors or {}

    def refs_of(self, f):
        cf = self.jre.load(f)
        out = set()
        if cf["sig"]:
            out |= parse_class_sig(cf["sig"])[3]
        if cf["super"]:
            out.add(fqn(cf["super"]))
        out |= {fqn(x) for x in cf["ifaces"]}
        for m in cf["fields"]:
            if m["acc"] & (ACC_SYNTHETIC | ACC_PRIVATE):
                continue
            out |= desc_refs(m["desc"])
            if m["sig"]:
                try:
                    out |= Sig(m["sig"]).refs
                except (ValueError, IndexError):
                    pass
        for m in cf["methods"]:
            if m["acc"] & (ACC_SYNTHETIC | ACC_BRIDGE | ACC_PRIVATE) or m["name"] == "<clinit>":
                continue
            out |= desc_refs(m["desc"])
            out |= {fqn(x) for x in m["exceptions"] if x}
            if m["sig"]:
                try:
                    if m["name"] == "<init>" or m["desc"].startswith("("):
                        out |= parse_method_sig(m["sig"])[3]
                    else:
                        out |= Sig(m["sig"]).refs or set()
                except (ValueError, IndexError):
                    pass
        out.discard(None)
        return out

    def ctor_params(self, f):
        info = self.sdk_methods.get(f)
        if info is not None and info.get("ctors"):
            # класс есть в SDK — заглушка наследует именно его, конструкторы JRE не подходят
            return [desc_params(d) for d, acc in info["ctors"] if acc & 0x0005]
        if f in self.jre.names:
            return self.jre.ctors(f)
        return [[]]

    def sdk_override(self, cf, name, desc):
        """Перекрывает ли метод метод SDK из иерархии супертипов (тогда throws не нужен)."""
        if not self.sdk_methods:
            return False
        seen = set()
        queue = []
        if cf["super"]:
            queue.append(fqn(cf["super"]))
        queue.extend(fqn(x) for x in cf["ifaces"])
        while queue:
            cur = queue.pop()
            if cur in seen:
                continue
            seen.add(cur)
            info = self.sdk_methods.get(cur)
            if info is None:
                continue
            pd = desc[:desc.index(")") + 1]
            for n, d in info.get("methods") or []:
                if n == name and d[:d.index(")") + 1] == pd:      # тип результата может быть ковариантным
                    return True
            queue.extend(info.get("super") or [])
        return False

    def super_call(self, cf):
        sup = fqn(cf["super"]) if cf["super"] else None
        if not sup or sup in ("java.lang.Object", "java.lang.Enum", "java.lang.Record"):
            return ""
        ctors = self.ctor_params(sup)
        if not ctors or any(not p for p in ctors):
            return ""
        arities = {}
        for p in ctors:
            arities[len(p)] = arities.get(len(p), 0) + 1
        ctors.sort(key=lambda p: (arities[len(p)] > 1, len(p), p))
        args = []
        for t in ctors[0]:
            if t in ("boolean", "byte", "short", "int", "long", "float", "double", "char"):
                args.append(default_value(t))
            else:
                args.append("(" + self.map_name(t) + ") null")
        return "super(" + ", ".join(args) + ");"

    def ann_default(self, t):
        if t.endswith("[]"):
            return "{}"
        if t in PRIMS:
            return default_value(t)
        if t == "java.lang.String":
            return '""'
        if t == "java.lang.Class":
            return "java.lang.Object.class"
        if t in self.jre.names:
            k = self.jre.kind(t)
            if k == "enum":
                cf = self.jre.load(t)
                for f in cf["fields"]:
                    if f["acc"] & ACC_ENUM and f["desc"] == "L" + cf["name"] + ";":
                        return self.map_name(t) + "." + f["name"]
            if k == "@interface":
                return "@" + self.map_name(t)
        return "null"

    def const_value(self, c, t):
        if c is None:
            return default_value(t)
        tag, v = c
        if tag == "int":
            if t == "boolean":
                return "true" if v else "false"
            if t == "char":
                return char_literal(v)
            return str(v) + ("L" if t == "long" else "")
        if tag == "long":
            return str(v) + "L"
        if tag == "float":
            return float_literal(v, "F", "Float")
        if tag == "double":
            return float_literal(v, "D", "Double")
        if tag == "string":
            return string_literal(v)
        return default_value(t)

    def decl(self, f, simple, top):
        cf = self.jre.load(f)
        kind = kind_of(cf)
        acc = cf["access"]
        if cf["sig"]:
            try:
                tps, sup, ifaces, _ = parse_class_sig(cf["sig"])
            except (ValueError, IndexError):
                tps, sup, ifaces = [], (fqn(cf["super"]) if cf["super"] else None), [fqn(x) for x in cf["ifaces"]]
        else:
            tps, sup, ifaces = [], (fqn(cf["super"]) if cf["super"] else None), [fqn(x) for x in cf["ifaces"]]
        tp = tparams_text(tps, self.map_name)
        m = self.map_name
        mods = "public " if top else "public static "
        if kind == "interface":
            ext = [m(x) for x in ifaces]
            return f"{mods}interface {simple}{tp}" + (" extends " + ", ".join(ext) if ext else "")
        if kind == "@interface":
            return f"{mods}@interface {simple}"
        if kind == "enum":
            impl = [m(x) for x in ifaces if x not in ("java.lang.Comparable", "java.io.Serializable")]
            return f"{mods}enum {simple}" + (" implements " + ", ".join(impl) if impl else "")
        if acc & ACC_ABSTRACT:
            mods += "abstract "
        if acc & ACC_FINAL:
            mods += "final "
        head = f"{mods}class {simple}{tp}"
        if sup and sup not in ("java.lang.Object", "java.lang.Record"):
            head += " extends " + m(sup)
        impl = [m(x) for x in ifaces]
        if impl:
            head += " implements " + ", ".join(impl)
        return head

    def body(self, f, simple, ind):
        cf = self.jre.load(f)
        kind = kind_of(cf)
        m = self.map_name
        out = []
        if kind == "enum":
            consts = [x["name"] for x in cf["fields"] if x["acc"] & ACC_ENUM and x["desc"] == "L" + cf["name"] + ";"]
            out.append(ind + "    " + ", ".join(consts) + ";")
        for x in cf["fields"]:
            acc = x["acc"]
            if acc & (ACC_SYNTHETIC | ACC_ENUM | ACC_PRIVATE) or kind == "@interface":
                continue
            if x["sig"]:
                try:
                    t = Sig(x["sig"]).ref()
                except (ValueError, IndexError):
                    t = desc_type(x["desc"], 0)[0]
            else:
                t = desc_type(x["desc"], 0)[0]
            t = m(t)
            vis = "protected " if acc & ACC_PROTECTED else "public "
            st = "static " if (acc & ACC_STATIC or kind == "interface") else ""
            fin = "final " if (st and (acc & ACC_FINAL or kind == "interface")) else ""
            init = ""
            if st and fin:
                init = " = " + self.const_value(x["const"], t)
            out.append(f"{ind}    {vis}{st}{fin}{t} {x['name']}{init};")
        seen = set()
        have_ctor = False
        for x in cf["methods"]:
            acc = x["acc"]
            name = x["name"]
            if acc & (ACC_SYNTHETIC | ACC_BRIDGE) or name == "<clinit>":
                continue
            if acc & ACC_PRIVATE and kind != "@interface":
                continue
            erased = tuple(desc_params(x["desc"]))
            if name == "<init>":
                if kind in ("interface", "@interface", "enum"):
                    continue
            else:
                if kind == "enum" and ((name == "values" and not erased)
                                       or (name == "valueOf" and erased == ("java.lang.String",))):
                    continue
                if kind == "@interface" and erased:
                    continue
            if x["sig"]:
                try:
                    tps, params, ret, _ = parse_method_sig(x["sig"])
                except (ValueError, IndexError):
                    tps, params, ret = [], desc_params(x["desc"]), desc_ret(x["desc"])
            else:
                tps, params, ret = [], desc_params(x["desc"]), desc_ret(x["desc"])
            key = (name, tuple(params))
            if key in seen or (name, erased) in seen:
                continue
            seen.add(key)
            seen.add((name, erased))
            ptxt = [f"{m(t)} a{i}" for i, t in enumerate(params)]
            if acc & ACC_VARARGS and ptxt:
                last = m(params[-1])
                ptxt[-1] = f"{last[:-2]}... a{len(params) - 1}"
            thr = (" throws " + ", ".join(m(fqn(e)) for e in x["exceptions"] if e)) \
                if x["exceptions"] and not self.sdk_override(cf, name, x["desc"]) else ""
            tp = tparams_text(tps, m)
            vis = "protected " if acc & ACC_PROTECTED else "public "
            if name == "<init>":
                call = self.super_call(cf)
                out.append(f"{ind}    {vis}{tp}{simple}({', '.join(ptxt)}){thr} {{ {call + ' ' if call else ''}{THROW} }}")
                have_ctor = True
                continue
            rt = m(ret)
            if kind == "@interface":
                out.append(f"{ind}    {rt} {name}() default {self.ann_default(ret)};")
                continue
            if kind == "interface":
                if acc & ACC_STATIC:
                    out.append(f"{ind}    static {tp}{rt} {name}({', '.join(ptxt)}){thr} {{ {THROW} }}")
                elif acc & ACC_ABSTRACT:
                    out.append(f"{ind}    {tp}{rt} {name}({', '.join(ptxt)}){thr};")
                else:
                    out.append(f"{ind}    default {tp}{rt} {name}({', '.join(ptxt)}){thr} {{ {THROW} }}")
                continue
            mods = vis
            if acc & ACC_STATIC:
                mods += "static "
            if acc & ACC_FINAL:
                mods += "final "
            if acc & ACC_ABSTRACT and kind == "class":
                out.append(f"{ind}    {mods}abstract {tp}{rt} {name}({', '.join(ptxt)}){thr};")
            else:
                out.append(f"{ind}    {mods}{tp}{rt} {name}({', '.join(ptxt)}){thr} {{ {THROW} }}")
        if kind == "enum":
            # у констант без тел не может быть абстрактных методов — реализуем недостающие
            for name, desc in self.jre.abstract_methods(f):
                er = tuple(desc_params(desc))
                if (name, er) in seen or name in ("values", "valueOf"):
                    continue
                if self.sdk_override(cf, name, desc):
                    continue                         # метод уже есть в SDK (Enum.compareTo и т. п.)
                seen.add((name, er))
                params = desc_params(desc)
                ptxt = [f"{m(t)} a{i}" for i, t in enumerate(params)]
                out.append(f"{ind}    public {m(desc_ret(desc))} {name}({', '.join(ptxt)}) {{ {THROW} }}")
        if kind == "class" and not have_ctor:
            call = self.super_call(cf)             # конструкторов нет, а у суперкласса нет конструктора без аргументов
            if call:
                out.append(f"{ind}    public {simple}() {{ {call} {THROW} }}")
        return out

    def render_top(self, f, wanted_nested, separate=()):
        """separate — вложенные классы, которые выпущены отдельными заглушками."""
        separate = set(separate)
        """Исходный текст заглушки верхнего уровня; wanted_nested — вложенные классы JRE,
        hint_nested — вложенные заглушки, которых нет в JRE."""
        nested = set()
        changed = True
        while changed:
            changed = False
            for name in [f] + sorted(nested):
                for ref in self.refs_of(name):
                    if ref in self.jre.names and ref not in nested and ref not in separate \
                            and self.jre.within(ref, f):
                        nested.add(ref)
                        changed = True
            for w in wanted_nested:
                if w in self.jre.names and w not in nested and w not in separate and self.jre.within(w, f):
                    nested.add(w)
                    changed = True
        children = {}
        for n in sorted(nested):
            children.setdefault(self.jre.outer_of(n), []).append(n)
        top_final = self.map_name(f)
        pkg, simple = top_final.rsplit(".", 1)

        def emit_class(name, simple_name, indent, top):
            lines = [indent + self.decl(name, simple_name, top) + " {"]
            for ch in children.get(name, []):
                lines.extend(emit_class(ch, ch.rsplit(".", 1)[-1], indent + "    ", False))
            lines.extend(self.body(name, simple_name, indent))
            lines.append(indent + "}")
            return lines

        lines = [f"package {pkg};", ""] + emit_class(f, simple, "", True)
        return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--names", default=None)
    ap.add_argument("--test", default=None)
    a = ap.parse_args()
    jre = JRE(a.root, a.names)
    if a.names and not os.path.exists(a.names):
        jre.save_names(a.names)
    print("классов:", len(jre.names), file=sys.stderr)
    if a.test:
        r = Renderer(jre, lambda x: x)
        print(r.render_top(a.test, set(), []))
    return 0


if __name__ == "__main__":
    sys.exit(main())
