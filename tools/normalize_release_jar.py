#!/usr/bin/env python3
"""Normalize timestamps in a release JAR, as in the 4.5.0 publisher."""
import os
import re
import sys
import zipfile

path = sys.argv[1]
tmp = path + ".norm"
with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
    for info in src.infolist():
        data = src.read(info.filename)
        if info.filename == "META-INF/MANIFEST.MF":
            data = re.sub(rb"Implementation-Timestamp: [^\r\n]*", b"Implementation-Timestamp: 0", data)
        zi = zipfile.ZipInfo(info.filename, date_time=(1980, 1, 1, 0, 0, 0))
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        zi.internal_attr = info.internal_attr
        zi.create_system = info.create_system
        dst.writestr(zi, data)
os.replace(tmp, path)
