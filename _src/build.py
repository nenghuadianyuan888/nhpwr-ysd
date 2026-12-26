# -*- coding: utf-8 -*-
"""静态站构建：python3 build.py A|B  ->  dist-A / dist-B"""
import glob
import json
import os, hashlib
import re
import shutil
import sys
from datetime import date

from jinja2 import Environment, FileSystemLoader, select_autoescape

from sitegen.config import COMPANY, INDUSTRIES, ARTICLE_TYPES, SITES, SITE_A, SITE_B
from sitegen.assemble import (build_products, build_cases, build_articles, case_content,
                              article_body, slug, KW_POOL)
from sitegen.engine import (Rand, fmt_v, fmt_i, fmt_p, engineering, product_content,
                            product_content_en, kw_power)

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "site", "assets")
TODAY = date.today()
KEY = "8f3d2a91c47b4e6d9a05f1b8c2e7d436"

CUTS = ["co-generator", "remote-terminal", "remote-front", "isolate-cabinet", "rrru-remote",
        "outdoor-pair", "stainless-cabinet", "isolate-pair", "rack-4u", "distribution-open",
        "rack-black", "aluminum-unit", "hv-cabinet"]


def main(sid):
    cfg = SITES[sid]
    SITE_ID = cfg["sub"]
    DIST = os.path.join(ROOT, "dist-" + SITE_ID)
    URL = "https://" + cfg["domain"]
    env = Environment(loader=FileSystemLoader(os.path.join(ROOT, "sitegen", "templates")),
                      autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    env.filters["vfmt"] = fmt_v
    env.filters["ifmt"] = fmt_i

    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    shutil.copytree(ASSETS, os.path.join(DIST, "assets"))

    # ---------- 装配 ----------
    products = build_products(cfg)
    fams, fam_map = [], {}
    for fi, fam in enumerate(cfg["families"]):
        subs = []
        ps = [p for p in products if p["family"] == fam["id"]]
        for si, sub in enumerate(fam["subs"]):
            sps = [p for p in ps if p["subcat"] == sub[0]]
            if not sps:
                continue
            vs = [x["v"] for x in sps]
            iss = [x["i"] for x in sps]
            subs.append(dict(id=sps[0]["sub_id"], slug=sps[0]["sub_slug"], name=sub[0], name_en=sub[1],
                             short=sub[0].split(" ")[0] + sub[0].split(" ")[-1], v=sub[2], i=sub[3], km=sub[4],
                             apps=sub[5], cable=sub[6], env=sub[7],
                             v_range=("%s–%s" % (fmt_v(min(vs)), fmt_v(max(vs)))) if min(vs) != max(vs)
                             else "%s / %s" % (fmt_v(min(vs)), fmt_p(max(x["kw"] for x in sps))),
                             i_range="%s–%s" % (fmt_i(min(iss)), fmt_i(max(iss))),
                             desc="%s，额定 %s / %s，设计线路 %g km，适配 %s。" % (
                                 sub[0], fmt_v(sub[2]), fmt_i(sub[3]), sub[4], sub[5][0]),
                             products=sps))
        f = dict(id=fam["id"], name=fam["name"], name_en=fam["name_en"], desc=fam["desc"],
                 desc_en=fam.get("desc_en", fam["desc"]),
                 subs=subs, products=ps, n_products=len(ps), no=fi + 1)
        f["preview"] = ps[:8]
        f["kw"] = "%s–%s" % (fmt_v(min(p["v"] for p in ps)), fmt_v(max(p["v"] for p in ps))) if ps else ""
        f["intro"] = [
            "%s按电压等级与供电半径分成 10 个系列，每个系列 10 个型号；先按距离算压降，再按负载定功率。" % fam["name"],
            "选型时把四个数摆在一起：供电半径、末端负载、允许压降与安装环境。距离超过 5 km 时，提高输送电压比加粗电缆更经济。" % (),
        ]
        f["tech"] = ["隔离升压 + 高频变换，输出纹波小于 1%",
                     "线路压降与线损在选型阶段给出计算书",
                     "防雷、绝缘监测与远程监控按站点条件配置",
                     "柜体防护 IP54–IP67，按室内、户外、沿海、井下选型"]
        f["accept"] = "出厂做 48 h 满载老化、绝缘耐压与温升试验，随机交付测试报告、压降计算书与保护定值单。"
        f["accept"] = f["accept"]
        fams.append(f)
        fam_map[fam["id"]] = f

    # 每页配图
    def img_for(key, pool=CUTS):
        return "/assets/img/cut/%s.png" % pool[abs(hash(key)) % len(pool)]

    FAM_IMG = {
        "juduan": ["co-generator", "hv-cabinet", "isolate-cabinet"],
        "yuanduan": ["remote-terminal", "remote-front", "isolate-pair"],
        "jizhan": ["rrru-remote", "remote-front", "outdoor-pair"],
        "gaoya": ["hv-cabinet", "co-generator", "distribution-open"],
        "guangdian": ["isolate-cabinet", "stainless-cabinet", "isolate-pair"],
        "laru": ["rrru-remote", "isolate-pair", "remote-terminal"],
        "suidao": ["outdoor-pair", "stainless-cabinet", "distribution-open"],
        "kuang": ["stainless-cabinet", "outdoor-pair", "hv-cabinet"],
        "haidao": ["aluminum-unit", "outdoor-pair", "stainless-cabinet"],
        "jiance": ["rack-4u", "rack-black", "distribution-open"],
        "xt": ["co-generator", "hv-cabinet", "isolate-cabinet"],
        "shengjiang": ["co-generator", "distribution-open", "hv-cabinet"],
        "wuji": ["rrru-remote", "remote-terminal", "remote-front"],
        "tielu": ["outdoor-pair", "remote-front", "stainless-cabinet"],
        "gaosu": ["outdoor-pair", "distribution-open", "aluminum-unit"],
        "guangfu": ["isolate-cabinet", "aluminum-unit", "isolate-pair"],
        "kuangshan": ["stainless-cabinet", "outdoor-pair", "hv-cabinet"],
        "yingji": ["rack-black", "rack-4u", "distribution-open"],
    }
    for i, f in enumerate(fams):
        pool = FAM_IMG.get(f["id"], CUTS)
        f["hero_img"] = "/assets/img/cut/%s.png" % pool[0]
        for j, p in enumerate(f["products"]):
            p["img"] = "/assets/img/cut/%s.png" % pool[j % len(pool)]

    cases = build_cases(cfg, products)
    for c in cases:
        c["img"] = "/assets/img/cut/%s.png" % CUTS[int(hashlib.md5(c["slug"].encode()).hexdigest()[:6],16) % len(CUTS)]
        c["industry_en"] = next(x[2] for x in INDUSTRIES if x[0] == c["industry"])

    arts = build_articles(cfg)
    # 定时草稿库：只放出发布日期 <= 今天的条目（每天 10 篇自动上线）
    # 定时草稿：按日期确定性生成，只放出发布日期 <= 今天的条目（每天 10 篇自动上线）
    try:
        from tools_make_drafts import drafts_for
        today_s = TODAY.strftime("%Y-%m-%d")
        live = [x for x in drafts_for(cfg) if x["date"] <= today_s]
        seen = set(a["slug"] for a in arts)
        arts = arts + [x for x in live if x["slug"] not in seen]
    except Exception as e:
        print("drafts skipped:", e)
    for a in arts:
        a["img"] = "/assets/img/cut/%s.png" % CUTS[int(hashlib.md5(a["slug"].encode()).hexdigest()[:6],16) % len(CUTS)]
        a["type_en"] = next(x[2] for x in ARTICLE_TYPES if x[0] == a["type"])

    inds = [dict(id=i[0], name=i[1], name_en=i[2], demand=i[3],
                 fam=fams[idi % len(fams)]["name"] if False else fams[0]["name"],
                 fam_en=fams[0]["name_en"]) for idi, i in enumerate(INDUSTRIES)]
    for k, i in enumerate(inds):
        i["fam"] = fams[(k * 3) % len(fams)]["name"]
        i["fam_en"] = fams[(k * 3) % len(fams)]["name_en"]

    site = dict(company=COMPANY, tel=COMPANY["tel"], mobile=COMPANY["mobile"],
                whatsapp=COMPANY["whatsapp"], email=COMPANY["email"], url=URL,
                year=TODAY.year, build_date=TODAY.strftime("%Y-%m-%d"),
                n_pages=0, n_pages_en=0, accent=cfg["accent"], main_kw=cfg["main_kw"],
                main_kw_en=cfg.get("main_kw_en", ""),
                intro=cfg["intro"], domain=cfg["domain"])

    mega = [dict(id=f["id"], name=f["name"], name_en=f["name_en"], subs=f["subs"]) for f in fams]

    urls_zh, urls_en = [], []

    def write(path, html):
        if path in ("", "/"):
            fp = os.path.join(DIST, "index.html")
        elif path.endswith(".html") or path.endswith(".xml") or path.endswith(".txt") or path.endswith(".json"):
            fp = os.path.join(DIST, path.lstrip("/"))
        else:
            fp = os.path.join(DIST, path.strip("/"), "index.html")
        os.makedirs(os.path.dirname(fp) or DIST, exist_ok=True)
        with open(fp, "w", encoding="utf-8") as fh:
            fh.write(html)

    def page(**kw):
        base = dict(title="", desc="", keywords="", path="/", alt=None, ogtype="website",
                    og_image="/assets/img/og.jpg", jsonld=[], body_class="light", h1="")
        base.update(kw)
        if not base["h1"]:
            base["h1"] = base["title"].split(" - ")[0].split("_")[0]
        return base

    def render(tpl, **ctx):
        ctx.setdefault("site", site)
        ctx.setdefault("mega", mega)
        ctx.setdefault("inds", inds)
        ctx.setdefault("lang", "en" if tpl.startswith("en_") else "zh-CN")
        return env.get_template(tpl).render(**ctx)

    def ld(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

    ORG = COMPANY["name"]

    def org_ld():
        return ld({"@context": "https://schema.org", "@type": "Organization", "name": ORG,
                   "alternateName": COMPANY["brand"], "url": URL,
                   "logo": URL + "/assets/img/favicon.svg",
                   "telephone": COMPANY["tel"], "email": COMPANY["email"],
                   "address": {"@type": "PostalAddress", "streetAddress": COMPANY["addr"],
                               "addressLocality": "济南市", "addressRegion": "山东省", "addressCountry": "CN"},
                   "contactPoint": [{"@type": "ContactPoint", "telephone": COMPANY["tel"],
                                     "contactType": "sales", "areaServed": "CN", "availableLanguage": ["zh-CN", "en"]}],
                   "sameAs": [URL + "/llms.txt"]})

    def crumb_ld(items):
        return ld({"@context": "https://schema.org", "@type": "BreadcrumbList",
                   "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": URL + u}
                                       for i, (n, u) in enumerate(items)]})

    def en_p(p):
        q = dict(p)
        q["url"] = p["url_en"]
        q["name"] = p["name_en"]
        q["family_name"] = p["family_name_en"]
        q["subcat"] = p["subcat_en"]
        return q

    # ---------- 首页 ----------
    feat = [products[i] for i in (0, 120, 240, 360, 480, 600, 720, 840)]
    home_arts = arts[:6]
    home_cases = cases[:6]
    featured = [products[i] for i in (0, 130, 260, 390, 520, 650, 780, 910)]
    page_home = page(title="%s_%s" % ("_".join(cfg["title_kws"]), ORG),
                     desc="%s：%s。局端升压、线路送出、远端降压成套供货，覆盖 %s 等 20 个行业，1000 个型号按距离与负载选型。" % (
                         ORG, "、".join(cfg["title_kws"][:3]), cfg["intro"][:0] or "通信、铁路、公路"),
                     keywords=",".join(cfg["title_kws"] + ["直流远供", "远端机", "局端电源", "光电复合缆远供"]),
                     path="/", jsonld=[org_ld(), ld({
                         "@context": "https://schema.org", "@type": "WebSite", "name": ORG, "url": URL,
                         "potentialAction": {"@type": "SearchAction",
                                             "target": URL + "/products/?q={search_term_string}",
                                             "query-input": "required name=search_term_string"}})])
    write("/", render("home.html", page=page_home, fams=fams, featured=featured,
                      cases=home_cases, arts=home_arts, hero_img=img_for("home"),
                      active="home"))
    urls_zh.append("/")

    page_en_home = page(title="%s | DC Remote Power Feeding Systems" % COMPANY["name"],
                        desc="DC remote feeding equipment and long-distance power systems: 48 V to 10 kV, up to 100 km reach, 1000 models for telecom, rail, highway, tunnel, island and mining sites.",
                        keywords="DC remote power feeding, remote power system, HVDC feeder, remote terminal unit",
                        path="/en/", alt="/", jsonld=[org_ld()])
    write("/en/", render("en_home.html", page=page_en_home, fams=fams,
                         featured=[en_p(p) for p in featured],
                         hero_img=img_for("home"), active="home"))
    urls_en.append("/en/")

    # ---------- 关于 / 联系 ----------
    def simple(zh_tpl, en_tpl, zh_path, en_path, title, desc, en_title, en_desc, h1, en_h1):
        pg = page(title=title, desc=desc, keywords=cfg["main_kw"], path=zh_path,
                  alt=en_path, jsonld=[org_ld(), crumb_ld([("首页", "/"), (h1, zh_path)])], h1=h1)
        write(zh_path, render(zh_tpl, page=pg, hero_img="/assets/img/cut/co-generator.png", active="about"))
        urls_zh.append(zh_path)
        pge = page(title=en_title, desc=en_desc, path=en_path, alt=zh_path,
                   jsonld=[org_ld()], h1=en_h1)
        write(en_path, render(en_tpl, page=pge, hero_img="/assets/img/cut/co-generator.png"))
        urls_en.append(en_path)

    simple("about.html", "en_about.html", "/about/", "/en/about/",
           "公司介绍_%s_直流远供设备厂家" % ORG,
           "%s公司介绍：位于济南高新区，专注直流远供设备与远距离供电系统的设计制造，局端、线路、远端成套交付。" % ORG,
           "About Nenghua | DC Remote Power Feeding Manufacturer",
           "Jinan Nenghua Electromechanical Equipment Co., Ltd. designs and manufactures DC remote feeding equipment and long-distance power systems.",
           "公司介绍", "Company")
    simple("contact.html", "en_contact.html", "/contact/", "/en/contact/",
           "联系我们_%s_直流远供设备选型" % ORG,
           "联系%s：电话 %s，手机/微信 %s，提供供电半径与负载即可获得选型与压降计算书。" % (ORG, COMPANY["tel"], COMPANY["mobile"]),
           "Contact Nenghua | Remote Power Feeding Engineering",
           "Contact our engineers for remote feeding sizing, voltage drop calculation and quotations.",
           "联系我们", "Contact")

    # ---------- 产品 ----------
    pg = page(title="直流远供设备产品中心_10 大类 100 系列 1000 型号_%s" % ORG,
              desc="直流远供设备产品中心：局端远供电源、远端机、基站远供、高压直流远供、光电复合缆远供、隧道/矿用/海岛远供与监控配电单元，共 1000 个型号，按供电半径与负载选型。",
              keywords="直流远供设备,局端远供电源,远端机,光电复合缆远供,基站远供电源",
              path="/products/", alt="/en/products/",
              jsonld=[org_ld(), crumb_ld([("首页", "/"), ("产品中心", "/products/")])],
              h1="直流远供设备产品中心")
    write("/products/", render("products_index.html", page=pg, fams=fams, hero_img="/assets/img/cut/co-generator.png", active="products"))
    urls_zh.append("/products/")

    pge = page(title="DC Remote Power Feeding Products | 1000 Models", path="/en/products/", alt="/products/",
               desc="Remote feeding products: central-office power, remote terminals, HVDC feeders, composite-cable feeders, tunnel, mining and island systems.", h1="Products")
    write("/en/products/", render("en_products.html", page=pge, fams=fams, hero_img="/assets/img/cut/co-generator.png"))
    urls_en.append("/en/products/")

    for f in fams:
        fpath = "/products/%s/" % f["id"]
        pg = page(title="%s_%s_直流远供设备_%s" % (f["name"], f["name"], ORG),
                  desc="%s：%s 共 %d 个型号，额定 %s，按供电半径与末端负载选型，随机提供压降计算书与测试报告。" % (
                      f["name"], f["desc"], f["n_products"], f["kw"]),
                  keywords="%s,%s厂家,%s选型" % (f["name"], f["name"], cfg["main_kw"]),
                  path=fpath, alt="/en/products/%s/" % f["id"],
                  jsonld=[org_ld(), crumb_ld([("首页", "/"), ("产品中心", "/products/"), (f["name"], fpath)])],
                  h1="%s（10 个系列 · %d 个型号）" % (f["name"], f["n_products"]))
        write(fpath, render("family.html", page=pg, fam=f, all_fams=fams, featured=f["preview"],
                            hero_img=f["hero_img"], active="products"))
        urls_zh.append(fpath)

        pge = page(title="%s | Nenghua Remote Power" % f["name_en"], path="/en/products/%s/" % f["id"],
                   alt=fpath, desc=f["desc"], h1=f["name_en"])
        write("/en/products/%s/" % f["id"],
              render("en_family.html", page=pge, fam=dict(f, products=[en_p(p) for p in f["products"]],
                                                          preview=[en_p(p) for p in f["preview"]]),
                     hero_img=f["hero_img"]))
        urls_en.append("/en/products/%s/" % f["id"])

        for s in f["subs"]:
            spath = "/products/%s/%s/" % (f["id"], s["slug"])
            intro = [
                "%s，额定 %s / %s，设计线路长度 %g km，推荐 %s。" % (s["name"], fmt_v(s["v"]), fmt_i(s["i"]), s["km"], s["cable"]),
                "该系列共 10 个型号，功率从经济型到成套一体化型分布，可按末端负载与冗余要求选择。",
            ]
            points = ["按 8% 允许压降反算截面，选型时给出实际压降与年线损电费",
                      "输入侧支持 -48V 直流或 220V 交流取电，内置软启动",
                      "防雷、绝缘监测与远程复位按站点条件配置",
                      "柜体防护与防腐等级按室内、户外、沿海、井下区分"]
            table = [("额定电压", fmt_v(s["v"])), ("额定电流", fmt_i(s["i"])),
                     ("设计线路长度", "%g km" % s["km"]), ("推荐线缆", s["cable"]),
                     ("典型场景", " / ".join(s["apps"])), ("防护等级", s["env"])]
            pg = page(title="%s_%s_%s_%s" % (s["name"], f["name"], cfg["main_kw"], ORG),
                      desc="%s（%s）：额定 %s / %s，线路 %g km，适配 %s，共 10 个型号，随机提供压降与线损计算。" % (
                          s["name"], f["name"], fmt_v(s["v"]), fmt_i(s["i"]), s["km"], "、".join(s["apps"])),
                      keywords="%s,%s,%s" % (s["name"], f["name"], s["apps"][0]),
                      path=spath, alt="/en/products/%s/" % f["id"],
                      jsonld=[org_ld(), crumb_ld([("首页", "/"), ("产品中心", "/products/"), (f["name"], fpath), (s["name"], spath)])],
                      h1=s["name"])
            write(spath, render("subcat.html", page=pg, fam=f, sub=s, intro=intro, points=points,
                                table=table, products=s["products"], hero_img=f["hero_img"], active="products"))
            urls_zh.append(spath)

            pge = page(title="%s | %s" % (s["name_en"], f["name_en"]), path="/en/products/%s/" % f["id"], alt=spath,
                       desc="%s — %s, %s km line, %s models." % (s["name_en"], f["name_en"], s["km"], 10), h1=s["name_en"])
            write("/en/products/%s/%s/" % (f["id"], s["slug"]),
                  render("en_subcat.html", page=pge, fam=f, sub=s,
                         products=[en_p(p) for p in s["products"]], hero_img=f["hero_img"]))

    # 产品详情
    for p in products:
        f = fam_map[p["family"]]
        c = product_content(p, cfg)
        sub = [s for s in f["subs"] if s["id"] == p["sub_id"]][0]
        pg = page(title="%s_%s_%s_%s" % (p["name"], p["subcat"], f["name"], ORG),
                  desc="%s：额定 %s / %s（%s），线路 %g km，满载压降约 %.0f V，适配 %s；随机提供选型计算书与测试报告。" % (
                      p["name"], fmt_v(p["v"]), fmt_i(p["i"]), fmt_p(p["kw"]), p["km"],
                      engineering(p)["du"], "、".join(p["apps"])),
                  keywords="%s,%s,%s,%s" % (p["name"], p["subcat"], f["name"], p["apps"][0]),
                  path=p["url"], alt=p["url_en"], ogtype="product",
                  jsonld=[org_ld(), crumb_ld([("首页", "/"), ("产品中心", "/products/"),
                                              (f["name"], "/products/%s/" % f["id"]),
                                              (p["subcat"], "/products/%s/%s/" % (f["id"], p["sub_slug"])),
                                              (p["name"], p["url"])]),
                          ld({"@context": "https://schema.org", "@type": "Product", "name": p["name"],
                              "sku": p["model"], "brand": {"@type": "Brand", "name": COMPANY["brand"]},
                              "manufacturer": {"@type": "Organization", "name": ORG},
                              "description": c["summary"], "image": URL + p["img"],
                              "offers": {"@type": "Offer", "availability": "https://schema.org/InStock",
                                         "priceCurrency": "CNY", "price": "0",
                                         "priceValidUntil": "2027-12-31", "url": URL + p["url"]}})],
                  h1="%s（%s）" % (p["name"], p["model"]))
        ctx = dict(page=pg, p=p, c=c, img=p["img"], sub_slug=p["sub_slug"], fam=f,
                   related=[x for x in sub["products"] if x["slug"] != p["slug"]][:4],
                   hero_img=p["img"], active="products")
        ctx["c"]["app_cards"] = c["apps"]
        ctx["c"]["extra_build"] = c["build"]
        ctx["c"]["extra_field"] = c["field"]
        ctx["c"]["extra_case"] = c["case_line"]
        ctx["c"]["extra_calc"] = c["calc"]
        ctx["c"]["extra_io"] = "进出线方向可按现场调整，顶部、底部或侧向开孔在订货时确认；柜内预留一路备用出线。"
        ctx["c"]["app_par"] = "以上场景的取电点与设备点均相隔数公里，方案按各场景的压降、防护与维护条件分别整定。"
        write(p["url"], render("product.html", **ctx))
        urls_zh.append(p["url"])

        ce = product_content_en(p, cfg)
        pge = page(title="%s | %s" % (p["name_en"], p["model"]), path=p["url_en"], alt=p["url"],
                   desc=ce["summary"], ogtype="product", h1=p["name_en"])
        ce["app_cards"] = ce["apps"]
        ce["extra_build"] = ce["build"]
        ce["extra_field"] = ce["field"]
        ce["extra_io"] = "Cable entry from top, bottom or side, confirmed at order."
        ce["extra_dim"] = "Rack, wall-mount or cabinet form factor."
        write(p["url_en"], render("product_en.html", page=pge, p=p, c=ce, img=p["img"], fam=dict(f, family_en=f["name_en"])))
        urls_en.append(p["url_en"])

    # ---------- 案例 ----------
    pg = page(title="应用案例_20 个行业 1000 个远供项目_%s" % ORG,
              desc="直流远供与远距离供电应用案例：通信铁塔、5G 基站、铁路信号、公路隧道、高速公路、矿山、海岛、海上平台等 20 个行业，记录距离、容量、配置与实测压降。",
              keywords="直流远供案例,远距离供电案例,基站远供项目,隧道远供工程",
              path="/cases/", alt="/en/cases/",
              jsonld=[org_ld(), crumb_ld([("首页", "/"), ("应用案例", "/cases/")])], h1="应用案例")
    write("/cases/", render("cases_index.html", page=pg, cases=cases[:48], inds=inds,
                            hero_img="/assets/img/cut/remote-terminal.png", active="cases"))
    urls_zh.append("/cases/")

    pge = page(title="Remote Power Projects | 1000 Case Studies", path="/en/cases/", alt="/cases/",
               desc="Case studies of DC remote feeding projects across 20 industries with distance, rating and measured voltage drop.", h1="Cases")
    write("/en/cases/", render("en_cases.html", page=pge, cases=cases[:48], inds=inds, hero_img="/assets/img/cut/remote-terminal.png"))
    urls_en.append("/en/cases/")

    for k, ind in enumerate(inds):
        ics = [c for c in cases if c["industry"] == ind["id"]]
        ipath = "/cases/%s/" % ind["id"]
        paras = [
            "%s的取电条件决定了远供方案：%s。多数站点的取电点在 %s 公里外，末端负载 %s，必须先把电压等级定下来再算线缆截面。" % (
                ind["name"], ind["demand"], "3–15", "1.5–50 kW"),
            "本行业项目里，最常见的失败原因是沿用低压方案硬拉长距离，末端压降超过 15%，设备在负载高峰反复保护。改用高压直流送出后，同样路由的压降可以降到 5% 以内。",
        ]
        points = ["按供电半径选 400 V / 800 V / 1500 V / 3000 V 等级",
                  "分段供电，每 3–5 km 设断路器、防雷与绝缘监测",
                  "末端远端机宽压输入，压降 15% 内仍能稳压输出",
                  "监控数据回传，告警分级推送，减少现场巡检"]
        table = [("典型供电半径", "3–20 km"), ("典型容量", "3–50 kW"),
                 ("常用电压", "600–1500 V DC"), ("线缆", "铜芯 / 光电复合缆 / 海缆"),
                 ("防护", "IP65–IP67"), ("交付周期", "20–45 天")]
        pg = page(title="%s远供方案_%s应用案例_%s" % (ind["name"], ind["name"], ORG),
                  desc="%s的直流远供与远距离供电方案：%s，共 %d 个交付案例，含距离、容量、配置与实测压降。" % (
                      ind["name"], ind["demand"], len(ics)),
                  keywords="%s远供,%s供电方案,直流远供" % (ind["name"], ind["name"]),
                  path=ipath, alt="/en/cases/%s/" % ind["id"],
                  jsonld=[org_ld(), crumb_ld([("首页", "/"), ("应用案例", "/cases/"), (ind["name"], ipath)])],
                  h1="%s远供方案" % ind["name"])
        prods = []
        for c in ics:
            prods.extend(c["products"][:1])
        write(ipath, render("industry.html", page=pg, ind=dict(ind, paras=paras, points=points, table=table),
                            products=prods[:8], cases=ics[:6], cases_all=ics,
                            hero_img="/assets/img/cut/remote-terminal.png",
                            active="cases"))
        urls_zh.append(ipath)

        pge = page(title="%s Remote Power Solutions" % ind["name_en"], path="/en/cases/%s/" % ind["id"], alt=ipath,
                   desc=ind["demand"], h1=ind["name_en"])
        write("/en/cases/%s/" % ind["id"], render("en_industry.html", page=pge, ind=ind,
                                                  products=[en_p(x) for x in prods[:8]], cases=ics[:6],
                                                  hero_img="/assets/img/cut/remote-terminal.png"))

        for c in ics:
            body = case_content(c, cfg)
            pg = page(title="%s_%s远供案例_%s" % (c["title"], ind["name"], ORG),
                      desc="%s：%s %s 公里、容量 %s，%s 天交付，记录方案配置、实测压降与运行数据。" % (
                          c["title"], c["city"], c["km"], c["power"], c["days"]),
                      keywords="%s,%s远供,%s直流远供" % (c["title"], ind["name"], c["city"]),
                      path=c["url"], alt=c["url_en"],
                      jsonld=[org_ld(), crumb_ld([("首页", "/"), ("应用案例", "/cases/"), (ind["name"], ipath), (c["city"], c["url"])])],
                      h1=c["title"])
            write(c["url"], render("case.html", page=pg, c=c, body=body,
                                   related=[x for x in ics if x["slug"] != c["slug"]][:4],
                                   hero_img=c["img"], active="cases"))
            urls_zh.append(c["url"])

            pge = page(title=c["title"], path=c["url_en"], alt=c["url"], desc=body["overview"],
                       h1=c["title"])
            write(c["url_en"], render("en_case.html", page=pge, c=c, body=body, hero_img=c["img"]))

    # ---------- 新闻 ----------
    types = [dict(id=t[0], name=t[1], name_en=t[2], desc=t[3],
                  n=len([a for a in arts if a["type"] == t[0]])) for t in ARTICLE_TYPES]
    pg = page(title="新闻中心_远供技术与行业资讯_%s" % ORG,
              desc="远供技术与行业资讯：选型指南、技术原理、设计计算、安装施工、防雷接地、故障处理、运维保养、标准规范、方案对比与工程解析，共 1000 篇。",
              keywords="直流远供技术,远供选型,压降计算,远供故障处理",
              path="/news/", alt="/en/news/",
              jsonld=[org_ld(), crumb_ld([("首页", "/"), ("新闻中心", "/news/")])], h1="新闻中心")
    write("/news/", render("news_index.html", page=pg, types=types, arts=arts[:48],
                           hero_img="/assets/img/cut/rack-4u.png", active="news"))
    urls_zh.append("/news/")

    pge = page(title="News & Technical Notes | Remote Power Feeding", path="/en/news/", alt="/news/",
               desc="Selection guides, calculations, installation and troubleshooting notes for DC remote feeding systems.", h1="News")
    write("/en/news/", render("en_news.html", page=pge, types=types, arts=arts[:48],
                              hero_img="/assets/img/cut/rack-4u.png"))
    urls_en.append("/en/news/")

    for t in types:
        tas = [a for a in arts if a["type"] == t["id"]]
        tpath = "/news/%s/" % t["id"]
        pg = page(title="%s_%s_%s" % (t["name"], cfg["main_kw"], ORG),
                  desc="%s：%s。共 %d 篇，按产品大类与电压等级分类，可直接对照现场工况查阅。" % (t["name"], t["desc"], len(tas)),
                  keywords="%s,%s,%s" % (t["name"], cfg["main_kw"], t["desc"][:10]),
                  path=tpath, jsonld=[org_ld(), crumb_ld([("首页", "/"), ("新闻中心", "/news/"), (t["name"], tpath)])],
                  h1="%s（%d 篇）" % (t["name"], len(tas)))
        write(tpath, render("newstype.html", page=pg, type=t, types=types, arts=tas[:60],
                            hero_img="/assets/img/cut/rack-4u.png", active="news"))
        urls_zh.append(tpath)

        for a in tas:
            body = article_body(a, cfg)
            r = Rand(a["slug"], "prod")
            prod = [p for p in products if p["family"] == a["family"]]
            prod = prod[r.randrange(max(1, len(prod)))] if prod else products[0]
            body["product"] = prod
            pg = page(title="%s_%s_%s" % (a["title"], a["type_name"], ORG),
                      desc=body["lead"][:100],
                      keywords="%s,%s,%s" % (a["topic"], a["type_name"], a["family_name"]),
                      path=a["url"], alt=a["url_en"], ogtype="article",
                      jsonld=[org_ld(),
                              ld({"@context": "https://schema.org", "@type": "Article", "headline": a["title"],
                                  "datePublished": a["date"], "dateModified": a["date"],
                                  "author": {"@type": "Organization", "name": ORG},
                                  "publisher": {"@type": "Organization", "name": ORG},
                                  "mainEntityOfPage": URL + a["url"], "image": URL + a["img"]}),
                              crumb_ld([("首页", "/"), ("新闻中心", "/news/"), (a["type_name"], tpath), (a["title"], a["url"])])],
                      h1=a["title"])
            write(a["url"], render("article.html", page=pg, a=a, body=body,
                                   related=[x for x in tas if x["slug"] != a["slug"]][:4],
                                   hero_img=a["img"], active="news"))
            urls_zh.append(a["url"])

            pge = page(title=a["title"], path=a["url_en"], alt=a["url"], desc=body["lead"][:120],
                       ogtype="article", h1=a["title"])
            write(a["url_en"], render("en_article.html", page=pge, a=a, body=body, hero_img=a["img"]))

    # ---------- SEO 基建 ----------
    site["n_pages"] = len(urls_zh)
    site["n_pages_en"] = len(urls_en)

    import glob as _glob
    urls_en = sorted(set(urls_en) | set(
        "/" + os.path.relpath(os.path.dirname(f), DIST).replace(os.sep, "/") + "/"
        for f in _glob.glob(os.path.join(DIST, "en", "**", "index.html"), recursive=True)))
    urls_en = [u.replace("/./", "/") for u in urls_en]

    def sitemap(urls, fn, prefix=""):
        items = []
        for u in urls:
            loc = URL + (prefix + u if prefix else u)
            pri = "1.0" if u in ("/", "/en/") else ("0.9" if u.count("/") <= 2 and len(u) < 30 else "0.7")
            items.append('<url><loc>%s</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>%s</priority></url>'
                         % (loc, TODAY.isoformat(), pri))
        body = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(items) + "\n</urlset>\n")
        write(fn, body)

    sitemap(urls_zh, "sitemap.xml")
    sitemap(urls_en, "sitemap-en.xml")

    # robots
    write("robots.txt", """User-agent: *
Allow: /
Disallow: /404.html

User-agent: GPTBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Bytespider
Allow: /

Sitemap: %s/sitemap.xml
Sitemap: %s/sitemap-en.xml
""" % (URL, URL))

    write("indexnow-key.txt", KEY)
    write(".nojekyll", "")
    write("CNAME", cfg["domain"] + "\n")

    # llms.txt
    lines = ["# %s" % ORG, "",
             "> %s · %s。%s" % (cfg["brand"], cfg["main_kw"], cfg["intro"]), "",
             "域名：%s" % URL,
             "主营：直流远供设备、远距离供电系统（局端远供电源、远端机、高压直流远供、光电复合缆远供、监控配电单元）",
             "覆盖：通信铁塔、5G 基站、铁路信号、公路隧道、高速公路、矿山、海岛、海上平台等 20 个行业",
             "规模：10 个产品大类 / 100 个系列 / 1000 个型号；1000 个应用案例；1000 篇技术文章", "",
             "## 核心页面"]
    for u, label in [("/", "首页"), ("/products/", "产品中心"), ("/cases/", "应用案例"),
                     ("/news/", "新闻中心"), ("/about/", "公司介绍"), ("/contact/", "联系我们")]:
        lines.append("- [%s](%s%s)" % (label, URL, u))
    lines += ["", "## 产品大类"]
    for f in fams:
        lines.append("- [%s](%s/products/%s/)：%s" % (f["name"], URL, f["id"], f["desc"]))
    lines += ["", "## 联系方式", "- 电话 %s，手机/微信 %s，邮箱 %s" % (COMPANY["tel"], COMPANY["mobile"], COMPANY["email"]),
              "- 地址 %s" % COMPANY["addr"], "",
              "## 索引", "- sitemap: %s/sitemap.xml" % URL, "- 英文站: %s/en/" % URL,
              "- 结构化数据: %s/structured-data.json" % URL]
    write("llms.txt", "\n".join(lines) + "\n")

    # structured-data.json
    sd = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "name": ORG, "url": URL, "telephone": COMPANY["tel"],
         "email": COMPANY["email"], "address": COMPANY["addr"]},
        {"@type": "WebSite", "name": ORG, "url": URL, "inLanguage": ["zh-CN", "en"]},
        {"@type": "ItemList", "name": "产品大类",
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f["name"],
                              "url": URL + "/products/%s/" % f["id"]} for i, f in enumerate(fams)]}]}
    write("structured-data.json", json.dumps(sd, ensure_ascii=False, indent=1))

    # feed
    feed = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>',
            '<title>%s · 新闻中心</title>' % ORG, '<link>%s/news/</link>' % URL,
            '<description>%s</description>' % cfg["intro"], '<language>zh-CN</language>']
    for a in arts[:60]:
        feed.append("<item><title>%s</title><link>%s%s</link><guid>%s%s</guid><pubDate>%s</pubDate></item>"
                    % (a["title"], URL, a["url"], URL, a["url"], a["date"]))
    feed.append("</channel></rss>")
    write("feed.xml", "\n".join(feed))

    # 404
    write("404.html", """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>页面未找到 - %s</title><meta name="robots" content="noindex">
<link rel="stylesheet" href="/assets/css/site.css"></head>
<body class="light"><main class="wrap" style="padding:120px 0;text-align:center">
<h1 style="font-size:64px;margin:0">404</h1><p>页面不存在或已移动。</p>
<p><a class="btn" href="/">回到首页</a> <a class="btn ghost" href="/products/">产品中心</a></p>
</main></body></html>""" % ORG)

    print("site %s: zh=%d pages, en=%d pages -> %s" % (SITE_ID, len(urls_zh), len(urls_en), DIST))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "A")
