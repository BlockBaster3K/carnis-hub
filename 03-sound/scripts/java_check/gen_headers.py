#!/usr/bin/env python3
"""Генератор «шапочных» заглушек (header stubs) по реальным исходникам Java.

Из каждого файла остаются: пакет, нужные импорты и объявления типов с сигнатурами
(поля, методы, конструкторы, вложенные типы, элементы аннотаций, константы перечислений).
Тела методов заменяются на `throw new UnsupportedOperationException();`, инициализаторы
полей — на простые литералы (или убираются вместе с `final`), статические блоки
выбрасываются, аннотации снимаются. Такой classpath не даёт ошибок в телах и позволяет
проверить исходники мода против настоящих сигнатур MC/Forge/библиотек.

Попутно в refs.json пишутся сведения о каждом файле: пакет, импорты, объявленные типы
и ссылки на типы (с контекстом) — для анализатора hdr_tool.py.

Запуск: gen_headers.py OUT_DIR SRC_DIR [SRC_DIR...] [--log FILE] [--refs FILE] [--allow-jdk DIR]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from javalex import Tok, lex, unicodize, strip_annotations, fmt as _fmt, skip_balanced, angle_balanced

MODS = {"public", "protected", "private", "static", "abstract", "final", "native",
        "synchronized", "transient", "volatile", "strictfp", "default", "sealed"}
PRIMS = {"boolean", "byte", "short", "int", "long", "char", "float", "double", "void"}
KEYWORDS = {"abstract", "assert", "boolean", "break", "byte", "case", "catch", "char", "class", "const",
            "continue", "default", "do", "double", "else", "enum", "extends", "final", "finally", "float",
            "for", "goto", "if", "implements", "import", "instanceof", "int", "interface", "long", "native",
            "new", "package", "private", "protected", "public", "return", "short", "static", "strictfp",
            "super", "switch", "synchronized", "this", "throw", "throws", "transient", "try", "void",
            "volatile", "while", "true", "false", "null", "var", "record", "yield", "sealed", "non",
            "permits", "open", "module", "requires", "exports"}
SIMPLE_OPS = set("+-*/%&|^~!<>=?:")
IDENT_RE = re.compile(r"[^\W\d]\w*", re.UNICODE)
THROW = "throw new UnsupportedOperationException();"


# Имена параметров-типов объемлющих классов, которые в текущем типе нужно заменить на Object
# (нестатический внутренний класс в шапочке не может объявить их своими: на него ссылаются
# из объемлющего класса с собственным числом аргументов).
_ERASE = set()


def _sub(toks):
    """Заменить стираемые имена на Object. Стираются только одиночные имена: в квалифицированном
    имени (Functor.Mu) компонент после точки — член типа, а не параметр-тип."""
    if not _ERASE:
        return toks
    out = []
    n = len(toks)
    for i, t in enumerate(toks):
        if isinstance(t, Tok) and t.kind == "ident" and t.text in _ERASE:
            prev = toks[i - 1] if i > 0 else None
            nxt = toks[i + 1] if i + 1 < n else None
            if not (isinstance(prev, Tok) and prev.text == ".") and not (isinstance(nxt, Tok) and nxt.text == "."):
                out.append(Tok(t.kind, "Object", t.start, t.end))
                continue
        out.append(t)
    return out


def fmt(toks):
    return _fmt(_sub(toks))


class ParseError(Exception):
    pass


class SkipFile(Exception):
    pass


def split_top(toks):
    """Разбить список токенов по запятым верхнего уровня (скобки и <...> не делят)."""
    out, cur = [], []
    i, n = 0, len(toks)
    while i < n:
        t = toks[i]
        if t.text == ",":
            out.append(cur)
            cur = []
            i += 1
            continue
        if t.text in ("(", "[", "{"):
            j = skip_balanced(toks, i)
            cur.extend(toks[i:j])
            i = j
            continue
        if t.text == "<":
            j = angle_balanced(toks, i)
            if j is not None:
                cur.extend(toks[i:j])
                i = j
                continue
        cur.append(t)
        i += 1
    if cur:
        out.append(cur)
    return out


class P:
    def __init__(self, toks, path, sink):
        self.t = toks
        self.i = 0
        self.n = len(toks)
        self.path = path
        self.sink = sink
        self.stack = []
        self.kind_stack = []
        self.tparams = set()
        self.tp_stack = []

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < self.n else None

    def at(self, text, k=0):
        t = self.peek(k)
        return t is not None and t.text == text

    def next(self):
        if self.i >= self.n:
            raise ParseError(f"{self.path}: неожиданный конец файла")
        t = self.t[self.i]
        self.i += 1
        return t

    def accept(self, text):
        return self.next() if self.at(text) else None

    def expect(self, text):
        if not self.at(text):
            raise ParseError(f"{self.path}: ожидалось {text!r}, встречено {self.peek()!r} (токен {self.i})")
        return self.next()

    def take_paren(self):
        j = skip_balanced(self.t, self.i)
        out = self.t[self.i:j]
        self.i = j
        return out

    def take_angle(self):
        j = angle_balanced(self.t, self.i)
        if j is None:
            return None
        out = self.t[self.i:j]
        self.i = j
        return out

    def take_list(self, stops, angles=True):
        out = []
        depth = 0
        while self.i < self.n:
            t = self.peek()
            if depth == 0 and t.text in stops:
                break
            if t.text in ("(", "[", "{"):
                depth += 1
            elif t.text in (")", "]", "}"):
                depth = max(0, depth - 1)
            elif angles and t.text == "<":
                j = angle_balanced(self.t, self.i)
                if j is not None:              # список аргументов типа — запятые внутри не разделяют
                    out.extend(self.t[self.i:j])
                    self.i = j
                    continue
            out.append(self.next())
        return out

    def take_qualified(self):
        out = [self.next()]
        while self.at(".") and self.peek(1) is not None and self.peek(1).kind == "ident":
            out.append(self.next())
            out.append(self.next())
        return out

    def parse_mods(self):
        mods = []
        while self.i < self.n:
            t = self.peek()
            if t.text == "non" and self.at("-", 1) and self.at("sealed", 2):
                self.next(); self.next(); self.next()
                continue
            if t.text in MODS:
                if t.text == "sealed":
                    self.next()
                    continue
                mods.append(self.next())
                continue
            break
        return mods

    def at_type_decl(self):
        t = self.peek()
        if t is None:
            return False
        if t.text in ("class", "interface", "enum"):
            return True
        if t.text == "record" and self.peek(1) is not None and self.peek(1).kind == "ident":
            return True
        if t.text == "@" and self.at("interface", 1) and t.end == self.peek(1).start:
            return True
        return False

    # ------------------------------------------------------------ ссылки на типы
    def note(self, toks, where):
        n = len(toks)
        i = 0
        while i < n:
            t = toks[i]
            if t.kind != "ident" or t.text in KEYWORDS or t.text in self.tparams:
                i += 1
                continue
            j = i + 1
            parts = [t.text]
            paren = []
            while j + 1 < n and toks[j].text == "." and toks[j + 1].kind == "ident" and toks[j + 1].text not in KEYWORDS:
                parts.append(toks[j + 1].text)
                j += 2
            k = j
            # признак «после компонента идёт (» — для вызовов статических методов
            for idx, comp in enumerate(parts):
                pos = i + 2 * idx
                nxt = pos + 1
                if nxt < n and toks[nxt].text == "<":
                    e = angle_balanced(toks, nxt)
                    if e is not None:
                        nxt = e
                paren.append(bool(nxt < n and toks[nxt].text == "("))
            ref = {"run": ".".join(parts), "where": where, "paren": paren,
                   "ok": self.kind_stack[-1] if self.kind_stack else None, "chain": list(self.stack)}
            prev = toks[i - 1].text if i > 0 else None
            if prev == "new":
                ref["new"] = True
            elif prev == "@":
                ref["ann"] = True
            if k < n and toks[k].text == "<":
                e = angle_balanced(toks, k)
                if e is not None:
                    inner = toks[k + 1:e - 1]
                    ref["arity"] = len(split_top(inner)) if inner else 0
                    self.note(inner, "targ")
                    k = e
            if k + 1 < n and toks[k].text == "." and toks[k + 1].kind == "ident" and toks[k + 1].text not in KEYWORDS:
                ref["mem"] = [toks[k + 1].text, "m" if (k + 2 < n and toks[k + 2].text == "(") else "f"]
            self.sink["refs"].append(ref)
            i = j

    def note_params(self, params):
        if params and params[0].text == "(":
            params = params[1:-1]          # внешние скобки списка параметров
        for seg in split_top(params):
            idx = None
            for k in range(len(seg) - 1, -1, -1):
                t = seg[k]
                if t.kind == "ident" and t.text not in KEYWORDS:
                    idx = k
                    break
                if t.text in ("[", "]", "."):
                    continue
                break
            if idx is None:
                self.note(seg, "type")
            else:
                self.note(seg[:idx], "type")
                self.sink["names"].append(seg[idx].text)

    def tparam_names(self, tps):
        names = set()
        if not tps:
            return names
        inner = tps[1:-1]
        for seg in split_top(inner):
            for t in seg:
                if t.kind == "ident" and t.text not in KEYWORDS:
                    names.add(t.text)
                    break
                if t.text in ("@", "."):
                    continue
                break
        return names

    def note_angle(self, tps, where="bound"):
        if not tps:
            return
        inner = tps[1:-1]
        for seg in split_top(inner):
            k = None
            for i, t in enumerate(seg):
                if t.text in ("extends", "super"):
                    k = i
                    break
            if k is None:
                continue                      # только имя параметра-типа
            bounds = []
            cur = []
            for t in seg[k + 1:]:
                if t.text == "&":
                    bounds.append(cur)
                    cur = []
                else:
                    cur.append(t)
            bounds.append(cur)
            for b in bounds:
                if b:
                    self.note(b, where)

    def tparam_list(self, tps):
        out = []
        if not tps:
            return out
        for seg in split_top(tps[1:-1]):
            for t in seg:
                if t.kind == "ident" and t.text not in KEYWORDS:
                    if t.text not in out:
                        out.append(t.text)
                    break
                if t.text not in (".", "@"):
                    break
        return out

    # ------------------------------------------------------------------ типы
    def parse_type(self):
        toks = [self.next()]
        if toks[0].kind != "ident":
            raise ParseError(f"{self.path}: ожидался тип, встречено {toks[0]!r} (токен {self.i})")
        while self.at(".") and self.peek(1) is not None and self.peek(1).kind == "ident":
            toks.append(self.next()); toks.append(self.next())
        if self.at("<"):
            a = self.take_angle()
            if a is None:
                raise ParseError(f"{self.path}: незакрытый список аргументов типа (токен {self.i})")
            toks += a
        while self.at(".") and self.peek(1) is not None and self.peek(1).kind == "ident":
            toks.append(self.next()); toks.append(self.next())
            if self.at("<"):
                a = self.take_angle()
                if a is None:
                    raise ParseError(f"{self.path}: незакрытый список аргументов типа (токен {self.i})")
                toks += a
        while self.at("[") and self.at("]", 1):
            toks.append(self.next()); toks.append(self.next())
        if self.at(".") and self.at(".", 1) and self.at(".", 2):
            toks.append(self.next()); toks.append(self.next()); toks.append(self.next())
        self.note(toks, "type")
        return toks

    def type_decl(self, mods):
        kind_toks = []
        if self.at("@") and self.at("interface", 1):
            kind_toks = [self.next(), self.next()]
            kind = "@interface"
        else:
            k = self.next()
            kind_toks = [k]
            kind = k.text
        name_tok = self.next()
        if name_tok.kind != "ident":
            raise ParseError(f"{self.path}: ожидалось имя типа, встречено {name_tok!r}")
        tps = self.take_angle() if self.at("<") else None
        if tps is None and self.at("<"):
            raise ParseError(f"{self.path}: незакрытые параметры типа у {name_tok.text}")
        names = self.tparam_names(tps)
        self.sink["decls"].append({"kind": kind, "name": name_tok.text, "chain": list(self.stack),
                                   "tparams": sorted(names), "tp_toks": [t.text for t in tps] if tps else None})
        self.tparams |= names
        self.note_angle(tps)
        # какие имена параметров-типов объемлющих классов здесь не объявлены и подлежат стиранию
        is_inner = kind == "class" and "static" not in [m.text for m in mods]
        visible_src = []
        for ent in self.tp_stack:
            for x in ent["names"] + ent["erase"]:
                if x not in visible_src:
                    visible_src.append(x)
        hdr_visible = set()
        if is_inner:
            for ent in self.tp_stack:
                if ent["kind"] == "class" and not ent["static"]:
                    hdr_visible |= set(ent["names"])
        own = self.tparam_list(tps)
        erase = set(x for x in visible_src if x not in hdr_visible and x not in own)
        self.tparams |= erase
        saved_erase = globals()["_ERASE"]
        globals()["_ERASE"] = erase
        depth0 = len(self.tp_stack)
        st0 = len(self.stack)
        ks0 = len(self.kind_stack)
        self.tp_stack.append({"kind": kind, "static": not is_inner, "names": own, "erase": sorted(erase)})
        try:
            if tps:
                tps = _sub(tps)
            comps = None
            if kind == "record" and self.at("("):
                comps = self.take_paren()
                self.note_params(comps)
            ext = impl = None
            self.kind_stack.append(kind)
            if self.at("extends"):
                self.next()
                ext = self.take_list({"implements", "permits", "{"})
                self.note(ext, "extends")
            if self.at("implements"):
                self.next()
                impl = self.take_list({"permits", "{"})
                self.note(impl, "implements")
            if self.at("permits"):
                self.next()
                self.take_list({"{", ";"})
            self.sink["decls"][-1]["ext"] = [t.text for t in ext] if ext else None
            self.sink["decls"][-1]["impl"] = [t.text for t in impl] if impl else None
            if not self.at("{"):
                raise ParseError(f"{self.path}: ожидалось тело типа {name_tok.text}, встречено {self.peek()!r} (токен {self.i})")
            self.stack.append(name_tok.text)
            items = self.class_body(kind, name_tok.text)
            self.stack.pop()
            header = [t for t in mods if t.text != "final"] + kind_toks + [name_tok] + (tps or []) \
                + (_sub(comps) if comps else [])
            if ext:
                header += ["extends"] + _sub(ext)
            if impl:
                header += ["implements"] + _sub(impl)
        finally:
            del self.tp_stack[depth0:]
            del self.stack[st0:]
            del self.kind_stack[ks0:]
            globals()["_ERASE"] = saved_erase
        return {"kind": kind, "name": name_tok.text, "header": header, "items": items,
                "ext": [t.text for t in ext] if ext else None, "impl": [t.text for t in impl] if impl else None,
                "mods": [t.text for t in mods], "chain": list(self.stack)}

    @staticmethod
    def param_key(params):
        """Ключ сигнатуры метода: типы параметров без имён."""
        out = []
        inner = params[1:-1] if params and params[0] == "(" and params[-1] == ")" else params
        if not inner:
            return ()
        segs = [[]]                 # params — уже список токенов (строк): делим по запятым верхнего уровня
        depth = 0
        for t in inner:
            if t in ("<", "("):
                depth += 1
            elif t == ">":
                depth -= 1
            elif t[:1] == ">":
                depth -= len(t)
            elif t == ")":
                depth -= 1
            if t == "," and depth <= 0:
                segs.append([])
                continue
            segs[-1].append(t)
        for seg in segs:
            toks = [t for t in seg if t != "final"]
            if len(toks) >= 4 and toks[-4:-1] == [".", ".", "."]:
                toks = toks[:-4] + [toks[-1]]
            elif len(toks) >= 3 and toks[-3:] == [".", ".", "."]:
                toks = toks[:-3]
            elif toks and toks[-1] == "...":
                toks = toks[:-1] + ["[", "]"]
            if len(toks) >= 2 and toks[-1][:1].isalpha() and toks[-1] not in PRIMS and toks[-2] != ".":
                toks = toks[:-1]
            out.append("".join(toks))
        return tuple(out)

    def class_body(self, kind, cname):
        self.expect("{")
        items = []
        hoisted = []
        if kind == "enum":
            consts = []
            while True:
                t = self.peek()
                if t is None:
                    raise ParseError(f"{self.path}: незакрытое тело перечисления {cname}")
                if t.text == ";":
                    self.next()
                    break
                if t.text == "}":
                    break
                if t.text == ",":
                    self.next()
                    continue
                c = self.next()
                if c.kind != "ident":
                    raise ParseError(f"{self.path}: ожидалась константа перечисления, встречено {c!r}")
                if self.at("("):
                    args = self.take_paren()
                    self.note(strip_anon_bodies(args), "expr")
                if self.at("{"):
                    # тело константы — анонимный подкласс перечисления: методы поднимаем в перечисление
                    d0 = len(self.sink["decls"])
                    m0 = len(self.sink["methods"])
                    sub = self.class_body("class", cname)
                    del self.sink["decls"][d0:]
                    decls = [x for x in sub if x and x[0] == "decl"]
                    for it, m in zip(decls, self.sink["methods"][m0:]):
                        hoisted.append((m, it))
                consts.append(c.text)
            if consts:
                items.append(("decl", ", ".join(consts) + ";"))
        own0 = len(self.sink["methods"])
        while not self.at("}"):
            if self.i >= self.n:
                raise ParseError(f"{self.path}: незакрытое тело класса {cname}")
            m = self.member(kind, cname)
            if m is not None:
                items.append(m)
        self.expect("}")
        if hoisted:
            own = {(m["name"], self.param_key(m["params"])) for m in self.sink["methods"][own0:]}
            seen_h = set()
            for m, it in hoisted:
                key = (m["name"], self.param_key(m["params"]))
                if key in own or key in seen_h:
                    continue
                seen_h.add(key)
                items.append(it)
        return items

    def take_paren_block(self):
        """Пропустить сбалансированный блок { ... }."""
        j = skip_balanced(self.t, self.i)
        self.i = j

    def take_throws(self):
        if not self.at("throws"):
            return None
        self.next()
        out = ["throws"] + self.take_list({"{", ";", "default"})
        self.note(out[1:], "throws")
        return out

    def take_body_tokens(self):
        if self.at("{"):
            j = skip_balanced(self.t, self.i)
            inner = self.t[self.i + 1:j - 1]
            self.i = j
            return inner
        self.expect(";")
        return []

    def member(self, kind, cname):
        t = self.peek()
        if t.text == ";":
            self.next()
            return None
        if t.text == "{":
            self.take_paren_block()
            return None
        if t.text == "static" and self.at("{", 1):
            self.next()
            self.take_paren_block()
            return None
        mods = self.parse_mods()
        if self.at_type_decl():
            return ("type", self.type_decl(mods))
        tps = None
        if self.at("<"):
            tps = self.take_angle()
            if tps is None:
                raise ParseError(f"{self.path}: незакрытые параметры метода (токен {self.i})")
            self.tparams |= self.tparam_names(tps)
            self.note_angle(tps)
        saved = globals()["_ERASE"]
        if tps:
            globals()["_ERASE"] = saved - set(self.tparam_list(tps))
        try:
            return self._member_rest(kind, cname, mods, tps)
        finally:
            globals()["_ERASE"] = saved

    def _member_rest(self, kind, cname, mods, tps):
        # компактный конструктор записи: Name { ... }
        if kind == "record" and tps is None and self.peek() is not None and self.peek().kind == "ident" \
                and self.peek().text == cname and self.at("{", 1):
            nm = self.next()
            self.take_paren_block()
            return ("decl", fmt(mods + [nm]) + " { " + THROW + " }")
        # конструктор
        if self.peek() is not None and self.peek().kind == "ident" and self.peek().text == cname and self.at("(", 1):
            nm = self.next()
            params = self.take_paren()
            self.note_params(params)
            thr = self.take_throws()
            body = self.take_body_tokens()
            if kind == "enum":
                return None                 # конструкторы перечислений не нужны: константы идут без аргументов
            call = None
            if len(body) >= 2 and body[0].kind == "ident" and body[0].text in ("super", "this") and body[1].text == "(":
                try:
                    j = skip_balanced(body, 1)
                    call_toks = body[:j]
                    if j < len(body) and body[j].text == ";":
                        call_toks = call_toks + [body[j]]
                    else:
                        call_toks = call_toks + [Tok("op", ";", 0, 0)]
                    self.note(strip_anon_bodies(call_toks), "expr")
                    call = compact(call_toks)
                except ValueError:
                    call = None
            head = [t for t in mods if t.text != "final"] + (tps or []) + [nm] + params + (thr or [])
            self.sink["methods"].append({"chain": list(self.stack), "name": nm.text, "ctor": True,
                                         "mods": [t.text for t in mods],
                                         "tparams": [t.text for t in tps] if tps else None,
                                         "params": [t.text for t in params], "ret": None, "abstract": False,
                                         "call": call})
            # явный вызов оставляем: hdr_tool уберёт его, если у суперкласса есть конструктор без аргументов
            return ("decl", fmt(head) + " { " + (call + " " if call else "") + THROW + " }")
        # метод или поле
        typ = self.parse_type()
        nm = self.next()
        if nm.kind != "ident":
            raise ParseError(f"{self.path}: ожидалось имя члена, встречено {nm!r} (токен {self.i})")
        self.sink["names"].append(nm.text)
        if self.at("("):
            params = self.take_paren()
            self.note_params(params)
            thr = self.take_throws()
            if self.at("default"):          # элемент аннотации
                self.next()
                val = self.take_list({";"}, angles=False)
                self.note(strip_anon_bodies(val), "expr")
                self.expect(";")
                head = typ + [nm] + params
                return ("decl", fmt(head) + (" default " + compact(val) if val else "") + ";")
            has_body = False
            if self.at("{"):
                self.take_paren_block()
                has_body = True
            else:
                self.expect(";")
            m = [t for t in mods if t.text != "final"]
            if not has_body and kind not in ("interface", "@interface") and not any(t.text == "abstract" for t in m) \
                    and not any(t.text == "native" for t in m):
                m.append(Tok("ident", "native", 0, 0))     # метод без тела в классе обязан быть native
            self.sink["methods"].append({"chain": list(self.stack), "name": nm.text, "ctor": False,
                                         "mods": [t.text for t in mods],
                                         "tparams": [t.text for t in tps] if tps else None,
                                         "params": [t.text for t in params], "ret": [t.text for t in typ],
                                         "abstract": any(t.text == "abstract" for t in mods)})
            head = m + (tps or []) + typ + [nm] + params + (thr or [])
            if kind == "enum" and any(t.text == "abstract" for t in m):
                # у перечисления тела констант выброшены: абстрактные методы делаем конкретными
                m = [t for t in m if t.text != "abstract"]
                head = m + (tps or []) + typ + [nm] + params + (thr or [])
                return ("decl", fmt(head) + " { " + THROW + " }")
            if has_body and not any(t.text == "abstract" for t in m):
                return ("decl", fmt(head) + " { " + THROW + " }")
            return ("decl", fmt(head) + ";")
        # поля
        decls = []
        while True:
            dims = []
            while self.at("[") and self.at("]", 1):
                dims.append(self.next()); dims.append(self.next())
            init = None
            if self.at("="):
                self.next()
                init = self.take_list({",", ";"})
                self.note(strip_anon_bodies(init), "expr")
            decls.append((nm.text, dims, init))
            self.sink["names"].append(nm.text)
            if self.at(","):
                self.next()
                nm = self.next()
                if nm.kind != "ident":
                    raise ParseError(f"{self.path}: ожидалось имя поля, встречено {nm!r}")
                self.sink["names"].append(nm.text)
                continue
            self.expect(";")
            break
        return ("fields", list(mods), typ, decls)

    # ------------------------------------------------------------------ файл
    def compilation_unit(self):
        pkg = None
        types = []
        while self.i < self.n:
            t = self.peek()
            if t.text == "package" and pkg is None and not types:
                self.next()
                pkg = fmt(self.take_qualified())
                self.expect(";")
                self.sink["pkg"] = pkg
            elif t.text == "import":
                self.next()
                static = self.accept("static") is not None
                parts = self.take_qualified()
                star = False
                if self.at(".") and self.at("*", 1):
                    self.next(); self.next()
                    star = True
                self.expect(";")
                self.sink["imports"].append(["static" if static else "", fmt(parts), star])
            elif t.text == ";":
                self.next()
            elif t.text in ("module", "open") and not types:
                raise SkipFile("module-info")
            else:
                mods = self.parse_mods()
                if not self.at_type_decl():
                    raise ParseError(f"{self.path}: неожиданный токен {self.peek()!r} на верхнем уровне (токен {self.i})")
                types.append(self.type_decl(mods))
        return pkg, types


WORD_KINDS = {"ident", "number", "string", "char", "textblock"}


def compact(toks):
    """Плотная запись выражения: пробел только между двумя «словами»."""
    out = []
    prev = None
    for t in _sub(toks):
        if prev is not None and prev.kind in WORD_KINDS and t.kind in WORD_KINDS:
            out.append(" ")
        out.append(t.text)
        prev = t
    return "".join(out)


def strip_anon_bodies(toks):
    """Убрать тела анонимных классов ({ ... } сразу после ')') из выражения."""
    out = []
    i, n = 0, len(toks)
    while i < n:
        t = toks[i]
        if t.text == "{" and out and out[-1].text == ")":
            j = skip_balanced(toks, i)
            i = j
            continue
        out.append(t)
        i += 1
    return out


def is_const_expr(toks):
    """Только литералы и операции: без имён, чтобы шапочка не зависела от других типов."""
    for t in toks:
        if t.kind in ("number", "string", "char", "textblock"):
            continue
        if t.text in ("(", ")") or t.text in SIMPLE_OPS:
            continue
        if t.kind == "ident" and t.text in ("true", "false", "null"):
            continue
        return False
    return len(toks) > 0


def default_value(typ, dims):
    if len(typ) == 1 and not dims and typ[0].text in PRIMS:
        return {"boolean": "false", "char": "'\\0'", "long": "0L", "float": "0.0F", "double": "0.0D"}.get(typ[0].text, "0")
    return "null"


NOARG_CTOR_CACHE = {}


def has_noarg_ctor(items, cname):
    """Есть ли в теле класса конструктор без параметров."""
    import re as _re
    rx = NOARG_CTOR_CACHE.get(cname)
    if rx is None:
        rx = NOARG_CTOR_CACHE[cname] = _re.compile(
            r"^(?:(?:public|protected|private)\s+)*" + _re.escape(cname) + r"\s*\(\s*\)")
    for it in items:
        if it[0] == "decl" and rx.match(it[1]):
            return True
    return False


def render_items(kind, items, out):
    for it in items:
        if it[0] == "decl":
            out.append(it[1])
        elif it[0] == "type":
            out.append(render_type(it[1]))
        elif it[0] == "fields":
            _, mods, typ, decls = it
            for nm, dims, init in decls:
                m = list(mods)
                init_txt = None
                if init is not None and is_const_expr(init):
                    init_txt = compact(init)
                if kind in ("interface", "@interface"):
                    if init_txt is None:
                        init_txt = default_value(typ, dims)
                elif init_txt is None:
                    m = [t for t in m if t.text != "final"]      # без инициализатора final недопустим
                head = m + typ + [Tok("ident", nm, 0, 0)] + dims
                out.append(fmt(head) + (" = " + init_txt if init_txt else "") + ";")


def render_type(td):
    body = []
    render_items(td["kind"], td["items"], body)
    return fmt(td["header"]) + " {\n" + "\n".join(body) + "\n}"


def transform(path, src):
    """Вернуть (текст шапочной заглушки, сведения) или бросить ParseError/SkipFile."""
    sink = {"pkg": None, "imports": [], "decls": [], "refs": [], "tparams": [], "names": [], "methods": []}
    toks = strip_annotations(lex(unicodize(src)))
    p = P(toks, path, sink)
    pkg, types = p.compilation_unit()
    body = [render_type(td) for td in types]
    text = "\n".join(body)
    used = {t.text for t in lex(text) if t.kind == "ident"}
    lines = []
    if pkg:
        lines.append(f"package {pkg};")
        lines.append("")
    for static, name, star in sink["imports"]:
        if star:
            if static:
                continue                      # статический импорт по требованию нужен только в телах методов
            lines.append(f"import {name}.*;")
            continue
        last = name.rsplit(".", 1)[-1]
        if last not in used:
            continue
        if static:
            lines.append(f"import static {name};")
        else:
            lines.append(f"import {name};")
    lines.append("")
    lines.append(text)
    lines.append("")
    sink["tparams"] = sorted(p.tparams)
    return "\n".join(lines), sink


def java_files(root):
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.endswith(".java") and f not in ("package-info.java", "module-info.java"):
                yield os.path.join(dp, f)


def main():
    args = sys.argv[1:]
    log_path = refs_path = None
    allow_jdk = set()
    for opt in ("--log", "--refs", "--allow-jdk"):
        while opt in args:
            k = args.index(opt)
            if opt == "--log":
                log_path = args[k + 1]
            elif opt == "--refs":
                refs_path = args[k + 1]
            else:
                allow_jdk.add(os.path.abspath(args[k + 1]))
            del args[k:k + 2]
    out_dir = os.path.abspath(args[0])
    roots = [os.path.abspath(a) for a in args[1:]]
    os.makedirs(out_dir, exist_ok=True)
    ok = failed = skipped = 0
    problems = []
    refs = {}
    for root in roots:
        for f in java_files(root):
            rel = os.path.relpath(f, root).replace(os.sep, "/")
            try:
                src = open(f, encoding="utf-8", errors="replace").read()
            except OSError as e:
                problems.append((rel, "чтение: " + str(e)))
                failed += 1
                continue
            try:
                text, sink = transform(f, src)
            except SkipFile:
                skipped += 1
                continue
            except (ParseError, ValueError, IndexError) as e:
                failed += 1
                problems.append((rel, str(e)))
                continue
            if rel in refs:
                skipped += 1          # первый слой важнее
                continue
            if sink["pkg"] and root not in allow_jdk and sink["pkg"].split(".")[0] in ("java", "javax", "jdk", "sun"):
                skipped += 1          # заглушки JRE внутри библиотек: настоящие классы даёт SDK
                continue
            dst = os.path.join(out_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", errors="replace") as fh:
                fh.write(text)
            refs[rel] = sink
            ok += 1
    print(f"шапочных заглушек: {ok}, ошибок разбора: {failed}, пропущено: {skipped}")
    if problems:
        if log_path:
            with open(log_path, "w", encoding="utf-8") as fh:
                for rel, msg in problems:
                    fh.write(f"{rel}\t{msg}\n")
        for rel, msg in problems[:15]:
            print("   ", rel, "|", msg[:160])
    if refs_path:
        with open(refs_path, "w", encoding="utf-8") as fh:
            json.dump(refs, fh, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
