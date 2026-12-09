#!/usr/bin/env python3
"""Скачать исходники классов JDK (openjdk/jdk, ветка jdk-17+35) для «шапочных» заглушек.

  fetch_jdk.py jdk_stub_tops.json [/tmp/jdksrc2]
Список — полные имена классов (java.util.concurrent.CompletableFuture). Файл ищется в
src/<модуль>/share/classes/<путь>.java; сначала угадывается модуль по пакету, затем перебор.
"""
import base64
import json
import os
import subprocess
import sys

TAG = "jdk-17+35"
MODULES = ["java.base", "java.management", "java.desktop", "java.xml", "java.naming", "java.net.http",
           "jdk.unsupported", "jdk.jfr", "java.sql", "java.compiler", "java.instrument", "java.logging",
           "java.prefs", "java.rmi", "java.scripting", "java.security.jgss", "java.security.sasl",
           "java.transaction.xa", "java.datatransfer", "jdk.management", "jdk.jdwp.agent", "jdk.attach",
           "jdk.crypto.ec", "jdk.crypto.cryptoki", "jdk.localedata", "jdk.zipfs", "jdk.compiler", "jdk.jartool",
           "jdk.jlink", "jdk.jshell", "jdk.nio.mapmode", "jdk.random", "jdk.security.auth", "jdk.security.jgss"]


def guess(fqn):
    if fqn.startswith(("java.awt.", "javax.swing.", "javax.sound.", "javax.imageio.", "java.beans.")):
        return "java.desktop"
    if fqn.startswith(("java.lang.management.", "javax.management.")):
        return "java.management"
    if fqn.startswith("java.sql."):
        return "java.sql"
    if fqn.startswith(("javax.tools.", "javax.lang.model.", "javax.annotation.processing.")):
        return "java.compiler"
    if fqn.startswith("sun.misc."):
        return "jdk.unsupported"
    if fqn.startswith("jdk.jfr."):
        return "jdk.jfr"
    if fqn.startswith("java.net.http."):
        return "java.net.http"
    if fqn.startswith(("org.w3c.dom.", "org.xml.sax.", "javax.xml.")):
        return "java.xml"
    if fqn.startswith("javax.naming."):
        return "java.naming"
    return "java.base"


def fetch(path, module):
    url = f"repos/openjdk/jdk/contents/src/{module}/share/classes/{path}?ref={TAG.replace('+', '%2B')}"
    r = subprocess.run(["gh", "api", url, "--jq", ".content"], capture_output=True, text=True, timeout=40)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    try:
        return base64.b64decode("".join(r.stdout.split()))
    except Exception:
        return None


def main():
    tops = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/jdksrc2"
    ok = miss = cached = 0
    missing = []
    for fqn in tops:
        path = fqn.replace(".", "/") + ".java"
        dst = os.path.join(out, path)
        if os.path.exists(dst):
            cached += 1
            continue
        g = guess(fqn)
        order = [g] + [m for m in MODULES if m != g][:4]
        data = None
        used = None
        for m in order:
            data = fetch(path, m)
            if data is not None:
                used = m
                break
        if data is None:
            miss += 1
            missing.append(fqn)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as fh:
            fh.write(data)
        ok += 1
    print(f"скачано {ok}, уже было {cached}, не найдено {miss}")
    for m in missing:
        print("   нет:", m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
