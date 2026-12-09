"""Лексер Java и вспомогательные операции над токенами (для генератора «шапочных» заглушек)."""
import re

UNICODE_ESC = re.compile(r"(?<!\\)\\u([0-9a-fA-F]{4})")

TOKEN_RE = re.compile(r"""
    (?P<ws>\s+)
  | (?P<comment>//[^\n]*|/\*.*?\*/)
  | (?P<textblock>\"\"\"(?:\\.|[^\"\\])*?\"\"\")
  | (?P<string>\"(?:\\.|[^\"\\])*\")
  | (?P<char>'(?:\\.|[^'\\])*')
  | (?P<number>
        0[xX][0-9a-fA-F_]+[lL]?
      | 0[bB][01_]+[lL]?
      | \d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?\d+)?[lLfFdD]?
      | \.\d[\d_]*(?:[eE][+-]?\d+)?[lLfFdD]?
    )
  | (?P<ident>[^\W\d$][\w$]*|\$[\w$]+)
  | (?P<op>[^\s])
""", re.S | re.X)


class Tok:
    __slots__ = ("kind", "text", "start", "end")

    def __init__(self, kind, text, start, end):
        self.kind = kind
        self.text = text
        self.start = start
        self.end = end

    def __repr__(self):
        return f"Tok({self.kind},{self.text!r})"


def unicodize(src):
    """Юникод-экранирования \\uXXXX Java обрабатывает до лексического разбора."""
    def rep(m):
        cp = int(m.group(1), 16)
        return "?" if 0xD800 <= cp <= 0xDFFF else chr(cp)      # суррогаты в UTF-8 не кодируются
    return UNICODE_ESC.sub(rep, src)


def lex(src):
    toks = []
    pos = 0
    n = len(src)
    while pos < n:
        m = TOKEN_RE.match(src, pos)
        if m is None:
            pos += 1
            continue
        kind = m.lastgroup
        if kind not in ("ws", "comment"):
            toks.append(Tok(kind, m.group(0), m.start(), m.end()))
        pos = m.end()
    return toks


def skip_balanced(toks, i):
    """i указывает на открывающую скобку ( [ { — вернуть индекс за соответствующей закрывающей."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    open_tok = toks[i].text
    if open_tok not in pairs:
        raise ValueError("не открывающая скобка: " + open_tok)
    close = pairs[open_tok]
    depth = 0
    n = len(toks)
    while i < n:
        t = toks[i].text
        if t == open_tok:
            depth += 1
        elif t == close:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("незакрытая скобка")


def angle_balanced(toks, i):
    """i указывает на '<' — вернуть индекс за соответствующим '>' или None, если это не список аргументов типа."""
    if toks[i].text != "<":
        return None
    depth = 0
    n = len(toks)
    while i < n:
        t = toks[i].text
        if t == "<":
            depth += 1
        elif t == ">":
            depth -= 1
            if depth == 0:
                return i + 1
        elif t in (";", "{", "}", ")", "(") and depth > 0:
            return None
        i += 1
    return None


def strip_annotations(toks):
    """Убрать все аннотации (с аргументами), кроме объявления @interface."""
    out = []
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        if t.text == "@" and i + 1 < n and toks[i + 1].kind == "ident":
            nxt = toks[i + 1]
            if nxt.text == "interface" and t.end == nxt.start:
                out.append(t)
                out.append(nxt)
                i += 2
                continue
            i += 1
            while i < n and toks[i].kind == "ident":
                i += 1
                if i + 1 < n and toks[i].text == "." and toks[i + 1].kind == "ident":
                    i += 1          # точку пропускаем здесь, имя — на следующей итерации
                    continue
                break
            if i < n and toks[i].text == "(":
                try:
                    i = skip_balanced(toks, i)
                except ValueError:
                    pass
            continue
        out.append(t)
        i += 1
    return out


_NO_SPACE_BEFORE = {",", ";", ")", "]", ">", "."}
_NO_SPACE_AFTER = {"(", "[", ".", "@", "<"}


def fmt(toks):
    """Склеить токены в корректный текст Java."""
    out = []
    for t in toks:
        s = t.text if isinstance(t, Tok) else str(t)
        if out:
            prev = out[-1]
            if not (s in _NO_SPACE_BEFORE or prev in _NO_SPACE_AFTER):
                out.append(" ")
        out.append(s)
    return "".join(out)
