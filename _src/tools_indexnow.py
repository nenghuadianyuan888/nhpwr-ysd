# -*- coding: utf-8 -*-
"""构建后提交：把当天新发布的新闻页（中文 + 英文）推给 IndexNow。

IndexNow 由 Bing 主导，同时被 Yandex / Seznam / Naver 采纳，是 Bing 侧最快的收录通道；
Google 不支持 IndexNow，走 sitemap 每日刷新 + GSC 里的 sitemap 自动重读。
用法：python _src/tools_indexnow.py ysd.nhpwr.com
"""
import datetime
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

KEY = "8f3d2a91c47b4e6d9a05f1b8c2e7d436"
HOST = sys.argv[1] if len(sys.argv) > 1 else "yf.nhpwr.com"
SITE_ID = "A" if HOST.startswith("yf") else "B"
ENDPOINTS = ("https://api.indexnow.org/indexnow", "https://www.bing.com/indexnow")

urls = ["https://%s/" % HOST, "https://%s/news/" % HOST, "https://%s/en/news/" % HOST]
added = 0

try:
    from sitegen.config import SITES
    from tools_make_drafts import drafts_for

    today = datetime.date.today().strftime("%Y-%m-%d")
    for d in drafts_for(SITES[SITE_ID]):
        if d["date"] == today:
            urls.append("https://%s%s" % (HOST, d["url"]))
            urls.append("https://%s%s" % (HOST, d["url_en"]))
            added += 1
except Exception as exc:  # 生成器异常不影响站点发布
    print("drafts lookup failed:", exc)

urls = sorted(set(urls))
print("today new articles: %d, urls to submit: %d" % (added, len(urls)))

payload = {"host": HOST, "key": KEY, "keyLocation": "https://%s/%s.txt" % (HOST, KEY),
           "urlList": urls[:10000]}
for ep in ENDPOINTS:
    try:
        req = urllib.request.Request(
            ep,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        resp = urllib.request.urlopen(req, timeout=25)
        print(ep, resp.status, len(payload["urlList"]))
    except Exception as exc:
        print(ep, "ERR", exc)
