#!/usr/bin/env python3
"""Syntax-check ModSounds.java without a JDK.

There is no `javac` in the sandbox, so the patched file is parsed with `javalang`
(`pip install --target /tmp/pylibs javalang`). The check is syntactic: it proves
that the file parses and that every `RegistryObject<SoundEvent>` constant is one
`registerVariableRangeSound("<key>")` call with a unique name and a unique key.
It does not resolve types and does not prove that the mod compiles.

Usage:
    PYTHONPATH=/tmp/pylibs python3 java_syntax_check.py <ModSounds.java> [...]
Exit codes: 0 parsed and consistent, 1 parse error or inconsistency, 3 javalang missing.
"""
import sys

try:
    import javalang
except ImportError:
    print("SKIP: javalang is not installed")
    sys.exit(3)


def check(path):
    src = open(path, encoding="utf-8").read()
    try:
        tree = javalang.parse.parse(src)
    except Exception as exc:  # javalang raises JavaSyntaxError and friends
        print("FAIL %s: %s: %s" % (path, type(exc).__name__, exc))
        return False
    if len(tree.types) != 1:
        print("FAIL %s: %d top-level types" % (path, len(tree.types)))
        return False
    body = tree.types[0].body
    methods = [d.name for d in body if isinstance(d, javalang.tree.MethodDeclaration)]
    names, keys, bad, registry = [], [], [], 0
    for f in (d for d in body if isinstance(d, javalang.tree.FieldDeclaration)):
        arg = f.type.arguments[0].type.name if getattr(f.type, "arguments", None) else None
        if f.type.name == "DeferredRegister":
            registry += 1
            continue
        if (f.type.name, arg) != ("RegistryObject", "SoundEvent"):
            bad.append("%s: unexpected field type %s<%s>" % (f.declarators[0].name, f.type.name, arg))
            continue
        d = f.declarators[0]
        calls = [n for _p, n in d.initializer.filter(javalang.tree.MethodInvocation)] if d.initializer else []
        if len(calls) != 1 or calls[0].member != "registerVariableRangeSound" \
                or len(calls[0].arguments) != 1 or not isinstance(calls[0].arguments[0], javalang.tree.Literal):
            bad.append("%s: initializer is not one registerVariableRangeSound(\"key\") call" % d.name)
            continue
        names.append(d.name)
        keys.append(calls[0].arguments[0].value.strip('"'))
    dup_names = sorted({n for n in names if names.count(n) > 1})
    dup_keys = sorted({k for k in keys if keys.count(k) > 1})
    ok = (not bad and not dup_names and not dup_keys and registry == 1
          and all(m in methods for m in ("registerVariableRangeSound", "register")))
    print("%s %s: parsed; RegistryObject<SoundEvent> constants %d, unique keys %d, "
          "DeferredRegister fields %d, methods %s"
          % ("ok  " if ok else "FAIL", path, len(names), len(set(keys)), registry, methods))
    for b in bad + ["duplicate name: " + n for n in dup_names] + ["duplicate key: " + k for k in dup_keys]:
        print("     " + b)
    return ok


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(0 if all([check(p) for p in sys.argv[1:]]) else 1)
