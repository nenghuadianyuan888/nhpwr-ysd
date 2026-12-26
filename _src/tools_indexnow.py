# -*- coding: utf-8 -*-
"""构建后把最新 URL 推给 IndexNow（Bing / Yandex / Seznam）。"""
import glob, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
KEY = "8f3d2a91c47b4e6d9a05f1b8c2e7d436"
HOST = sys.argv[1] if len(sys.argv) > 1 else "yf.nhpwr.com"
DIST = os.path.join(ROOT, "dist-" + HOST.split(".")[0])
LIMIT = 200

urls = []
sm = os.path.join(DIST, "sitemap.xml")
if os.path.exists(sm):
    import re
    locs = re.findall(r"<loc>(.*?)</loc>", open(sm, encoding="utf-8").read())
    urls = locs[-LIMIT:]
if not urls:
    print("no urls"); sys.exit(0)

payload = {"host": HOST, "key": KEY, "keyLocation": "https://%s/%s.txt" % (HOST, KEY), "urlList": urls}
for ep in ("https://api.indexnow.org/indexnow", "https://www.bing.com/indexnow"):
    try:
        req = urllib.request.Request(ep, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json; charset=utf-8"})
        r = urllib.request.urlopen(req, timeout=20)
        print(ep, r.status, len(urls))
    except Exception as e:
        print(ep, "ERR", e)
