#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""preview_server.py — статический сервер витрины Художника (зона 04-artist/).

Отдаёт только файлы внутри 04-artist/ (без .git и чужих зон). Корень и /viewer/
ведут на универсальную витрину с Плоторождённым: панель превью платформы
открывает именно корень, поэтому точка входа обязана показывать текущую сдачу,
а не старую страницу Нексуса (она осталась доступна по /viewer/index.html).

Bind 0.0.0.0 для live-preview платформы. Без внешних зависимостей.

Запуск: .venv/bin/python 04-artist/tools/preview_server.py [порт] [модель]
По умолчанию показывает flesh_amalgam; модель точки входа — второй аргумент.
Второй аргумент «blocks» открывает дашборд тайлинга BIOME BLOCK SUITE,
«fx» — FX Preview Dashboard пакета PARTICLES & FX SUITE.
"""
import http.server
import socketserver
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # 04-artist/
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
# Модель точки входа задаётся вторым аргументом: панель превью открывает корень,
# поэтому какой моб показывается сразу — решает этот параметр. Остальные 43
# модели всегда доступны в выпадающем списке витрины.
MODEL = sys.argv[2] if len(sys.argv) > 2 else "flesh_amalgam"
# «blocks» — дашборд тайлинга BIOME BLOCK SUITE (вкладка на каждый блок).
# «fx» — FX Preview Dashboard (вкладка на каждую категорию эффектов).
# Панель превью открывает корень, поэтому точка входа = текущая сдача.
ENTRY = ("/viewer/blocks.html" if MODEL == "blocks"
         else "/viewer/fx.html" if MODEL == "fx"
         else "/viewer/hive.html" if MODEL == "hive"
         else "/viewer/quadrant.html" if MODEL == "quadrant"
         else "/viewer/flesh_veins.html" if MODEL == "flesh_veins"
         else "/viewer/entity.html?model=" + MODEL)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def do_GET(self):
        if self.path.split("?")[0] in ("/", ""):
            self.send_response(302)
            self.send_header("Location", ENTRY)
            self.end_headers()
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("0.0.0.0", PORT), Handler) as httpd:
    print("Витрина 04-artist/ на http://0.0.0.0:%d/ -> %s" % (PORT, ENTRY), flush=True)
    httpd.serve_forever()
