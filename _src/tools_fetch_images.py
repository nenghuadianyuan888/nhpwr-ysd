# -*- coding: utf-8 -*-
"""首次构建时按 _src/assets_manifest.json 拉取产品图；已存在则跳过。"""
import json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
man = json.load(open(os.path.join(ROOT, "assets_manifest.json"), encoding="utf-8"))
n = 0
for rel, url in man.items():
    out = os.path.join(ROOT, rel)
    if os.path.exists(out) and os.path.getsize(out) > 1024:
        continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    data = urllib.request.urlopen(req, timeout=60).read()
    if len(data) < 1024:
        print("WARN short", rel, len(data)); continue
    open(out, "wb").write(data)
    n += 1
    print("fetched", rel, len(data))
print("done, fetched", n)
