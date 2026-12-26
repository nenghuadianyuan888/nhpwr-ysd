# -*- coding: utf-8 -*-
"""数据装配：把配置展开成 1000 产品 / 1000 案例 / 1000 文章。"""
import hashlib
import random

from .config import INDUSTRIES, ARTICLE_TYPES, CITIES, SITE_A, SITE_B, COMPANY
from .engine import (Rand, fmt_v, fmt_i, fmt_p, kw_power, engineering,
                     product_content, product_content_en, APP_EN)

VAR_EN = {"标准型": "Standard", "经济型": "Economy", "增强散热型": "Enhanced Cooling",
          "宽温型": "Wide-Temperature", "高防护型": "High-Protection", "双路冗余型": "Dual-Redundant",
          "长距离型": "Long-Range", "低损耗型": "Low-Loss", "光伏输入型": "PV-Input",
          "成套一体化型": "Integrated"}

VARIANTS = [
    ("标准型", 0.60, 1.00, "标配监控，适合常规无人值守站点"),
    ("经济型", 0.70, 0.80, "短距离、轻负载场合的紧凑配置"),
    ("增强散热型", 0.80, 1.00, "高温车间与封闭柜内安装"),
    ("宽温型", 0.90, 1.00, "−40 ℃ 严寒与昼夜温差大的野外"),
    ("高防护型", 1.00, 1.00, "沿海盐雾、粉尘与暴雨环境"),
    ("双路冗余型", 1.10, 1.10, "一级站点与不可中断负载"),
    ("长距离型", 1.20, 1.40, "超出常规供电半径的线路"),
    ("低损耗型", 1.35, 1.00, "按年电费最优核算的线损配置"),
    ("光伏输入型", 1.50, 1.20, "光伏组串直供与离网站点"),
    ("成套一体化型", 1.70, 1.00, "机柜、配电与监控一体化交付"),
]


def slug(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:10]


def build_products(site):
    out = []
    for fi, fam in enumerate(site["families"]):
        for si, sub in enumerate(fam["subs"]):
            name, name_en, v, i_base, km, apps, cable, env = sub
            for vi, (vt, pf, kf, vdesc) in enumerate(VARIANTS):
                i = round(i_base * pf, 1)
                if i >= 100:
                    i = round(i)
                dist = round(km * kf, 1)
                kw = round(kw_power(v, i), 2)
                model = "NH-%s-%s%02d%02d" % ("YG" if site["sub"] == "yf" else "YS",
                                              fam["id"][:2].upper(), si + 1, vi + 1)
                pname = "%s %s %s/%s %s" % (fmt_p(kw), fam["name"], fmt_v(v), fmt_i(i), vt)
                pname_en = "%s %s %s/%s %s" % (fmt_p(kw), fam["name_en"], fmt_v(v).replace(" ", ""),
                                               fmt_i(i).replace(" ", ""), VAR_EN.get(vt, vt))
                p = dict(
                    family=fam["id"], family_name=fam["name"], family_name_en=fam["name_en"],
                    subcat=name, subcat_en=name_en, sub_id="%s-%02d" % (fam["id"], si + 1),
                    name=pname, name_en=pname_en, model=model, v=v, i=i, kw=kw, km=dist,
                    apps=apps, app_en=APP_EN.get(apps[0], apps[0]), cable=cable, env=env,
                    variant=vt, vdesc=vdesc,
                )
                p["slug"] = "%s-%s" % (model.lower(), slug(pname)[:4])
                p["url"] = "/products/%s/%s/%s/" % (p["family"], slug(name)[:8], p["slug"])
                p["url_en"] = "/en/products/%s/%s/%s/" % (p["family"], slug(name)[:8], p["slug"])
                p["sub_slug"] = slug(name)[:8]
                out.append(p)
    return out


# ---------------- 案例 ----------------
def build_cases(site, products):
    rnd = Rand(site["sub"], "cases")
    by_ind = {}
    for p in products:
        for a in p["apps"]:
            by_ind.setdefault(a, []).append(p)
    cases = []
    total = 1000
    per = total // len(INDUSTRIES)
    years = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]
    for ii, (iid, iname, iname_en, demand) in enumerate(INDUSTRIES):
        for k in range(per):
            r = Rand(site["sub"], "case", iid, k)
            city = r.pick(CITIES)
            base_km = [1.5, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30][r.randrange(13)]
            km = round(base_km * r.r.uniform(0.85, 1.25), 1)
            cap = r.pick([1.5, 3, 5, 8, 10, 15, 20, 30, 50, 80])
            year = r.pick(years)
            client = r.pick(["运营商分公司", "铁塔公司", "铁路局电务段", "高速公路管理处", "隧道管理所",
                             "矿业集团", "海岛驻军", "平台运营方", "园区管委会", "水务集团"])
            # 选型号：匹配距离与容量
            cand = [p for p in products if abs(p["km"] - km) <= 4 and p["kw"] * 1.6 >= cap]
            if not cand:
                cand = [p for p in products if abs(p["km"] - km) <= 6] or products
            r.shuffle(cand)
            if len(cand) < 3:
                cand = cand + products[:3]
            models = cand[:3]
            title = "%s%s %s 公里 %s 远供项目（%d 年）" % (city, iname, ("%g" % km), fmt_p(cap), year)
            c = dict(industry=iid, industry_name=iname, slug="%s-%s" % (iid, slug(title)[:6]),
                     title=title, city=city, km=km, power=fmt_p(cap), year=year,
                     days=r.num(18, 60), client=client,
                     models=[(m["model"], m["name"], m["url"], m["url"]) for m in models],
                     products=models)
            c["url"] = "/cases/%s/%s/" % (iid, c["slug"])
            c["url_en"] = "/en/cases/%s/%s/" % (iid, c["slug"])
            cases.append(c)
    return cases


CASE_OVERVIEW = [
    "{city}这处{industry}站点在{year}年扩容，原有取电点在 {d0} 公里外，扩容后负荷到 {cap}，原电缆压降超过 12%，末端设备频繁欠压重启。项目要求在不新敷大截面电缆的前提下，把可用容量提到 {cap} 以上。",
    "{year}年，{city}的{industry}项目需要给 {km} 公里外的 {n} 个点位供电。现场没有低压取电条件，市电接入需新建线路并办理路由审批，工期跟不上设备投运。业主希望用一条电缆把电送过去，并要求末端电压不低于额定值的 92%。",
    "{city}{industry}在{year}年的改造中遇到的问题是线路太长：{km} 公里、{cap} 负荷，用 400 V 送电时末端压降接近 15%，设备在负载高峰时反复保护。业主方的约束是路由已定、电缆不能重敷，只能更换供电方式。",
]
CASE_DIFF = [
    "难点有三：一是距离 {km} 公里，按原 400 V 方案压降不达标；二是沿线有雷暴与积水路段，防雷与防水等级要求高；三是站点无人值守，故障必须能远程定位，不能靠人跑现场。",
    "约束集中在三点：路由已批复不能改线；杆塔与机柜空间有限，设备尺寸受限；投运时间只有 {days} 天，必须成套供货、现场只做接线与调试。",
    "现场条件是高温高湿，夏季柜内温度超过 55 ℃；同时业主的运维班组只有两人，要求设备具备远程复位与告警分级，日常巡检半月一次即可。",
]
CASE_SOLUTION = [
    "方案把输送电压提高到 {kv} 级：局端一台 {m0}，线路沿用原路由但按 {cable} 核算压降，末端配 {m1} 降压到负载电压。沿线每 {seg} 公里设一处分段箱，含直流断路器、二级防雷与绝缘监测。{m2} 作为备件随机交付。",
    "采用 {m0} 作为局端，{m1} 作为远端，线路按 {cable} 敷设，分段处加装防雷与监测单元。监控数据经 4G 回传至业主平台，欠压、过流、绝缘下降三类告警分级推送。",
    "供电系统按 {kv} 输送、末端降压的方式组网，局端 {m0} 与远端 {m1} 成套出厂，现场只需接电缆与控制线。机柜内预留一路备用出线，便于后期扩容。",
]
CASE_RESULT = [
    "投运后实测末端电压为额定值的 {vr}%，满载压降 {du}%，线路损耗 {loss} kW。相比原方案，年线损电费下降约 {save} 万元，投运 6 个月未发生欠压保护。",
    "系统投运后末端电压稳定在 {vr}%，线路损耗 {loss} kW；雷雨季经历 4 次强雷击，防雷器动作 2 次，未造成停电。运维班组反馈告警定位准确，平均处理时间从 4 小时降到 40 分钟。",
    "实测满载压降 {du}%，末端电压 {vr}%，满足 92% 的要求；年耗电比原交流方案低约 {kwh} kWh。项目从下单到送电 {days} 天，比原计划提前 8 天。",
]
CASE_QUOTE = [
    "同样的路由，换成高压直流后压降直接降下来了，没有再动土。",
    "告警能直接指到哪一段，我们不用再从头查到尾。",
    "柜子是整套发过来的，现场两天就接完了。",
    "雷雨季没再跳闸，这一点比参数更实在。",
]
CASE_SERVICE = [
    "交付含工厂测试报告、线路压降计算书、保护定值单与竣工图；投运后首年每季度回访一次，备件常备于济南仓。",
    "提供 2 年质保与 24 小时响应，省内 24 小时到场；随机提供一套调试工装与备件包，含防雷模块与风扇。",
    "交付时对业主运维班组做 4 小时培训，含参数整定、告警处理与备件更换；后续固件升级免费。",
]


def case_content(c, site):
    r = Rand(c["slug"], "cc", site["sub"])
    m = c["products"]
    e = engineering(m[0])
    kv = fmt_v(m[0]["v"])
    d = dict(city=c["city"], industry=c["industry_name"], year=c["year"], km=("%g" % c["km"]),
             cap=c["power"], days=c["days"], kv=kv, m0=m[0]["name"], m1=m[1]["name"], m2=m[2]["name"],
             cable=m[0]["cable"], seg=max(1, round(c["km"] / 3.0, 1)),
             vr="%.1f" % (100 - e["drop_pct"]), du="%.1f" % e["drop_pct"],
             loss="%.2f" % (e["loss"] / 1000.0), save="%.1f" % (e["kwh"] * 0.65 / 10000.0),
             kwh="%.0f" % (e["kwh"] / 1000.0) , d0="%g" % (c["km"] * 1.2),
             n=r.num(3, 12))
    return dict(
        overview=r.pick(CASE_OVERVIEW).format(**d),
        diff=r.pick(CASE_DIFF).format(**d),
        solution=r.pick(CASE_SOLUTION).format(**d),
        result=r.pick(CASE_RESULT).format(**d),
        quote=r.pick(CASE_QUOTE),
        service=r.pick(CASE_SERVICE),
    )


# ---------------- 文章 ----------------
KW_POOL = {
    "xuanxing": ["直流远供设备怎么选", "远供电压等级选择", "光电复合缆远供选型", "远端机功率怎么定",
                 "远供线缆截面选择", "5G 基站远供方案选型", "隧道远供设备选型", "海岛远供系统选型",
                 "高压直流远供选型", "远供系统冗余配置"],
    "yuanli": ["直流远供的工作原理", "局端升压级拓扑", "远端机降压电路", "远供线路模型与压降",
               "绝缘监测原理", "光电复合缆结构", "双极远供的电位分布", "远供防雷回路",
               "软开关在远供中的应用", "远供系统效率链"],
    "jisuan": ["远供压降计算方法", "线路损耗与年电费核算", "电缆截面反算实例", "远供距离与电压的平衡点",
               "远端机容量校核", "分段供电的负荷分配", "远供保护定值整定", "线缆温升与载流量校核",
               "多站共享的容量分摊", "远供系统投资回收期测算"],
    "anzhuang": ["远供电缆敷设要求", "光电复合缆接头处理", "局端柜安装与接线", "远端机抱杆安装",
                 "远供系统接地做法", "户外柜基础与防水", "长距离线路分段施工", "远供系统调试步骤",
                 "机房取电改造施工", "海岛海缆登陆施工"],
    "fanglei": ["远供线路防雷设计", "SPD 选型与安装位置", "接地电阻与等电位", "雷击侵入路径分析",
                "屏蔽与布线抗干扰", "海岛防腐与防雷", "隧道内接地做法", "多级防雷配合",
                "防雷器劣化判断", "雷雨季前检查清单"],
    "guzhang": ["末端电压偏低的排查", "远供线路绝缘告警处理", "远端机频繁重启原因", "防雷器动作后的处理",
                "线路短路定位方法", "过流保护误动分析", "通信中断的排查顺序", "柜内过温降额处理",
                "海缆故障定位", "多站共享时的环流问题"],
    "yunwei": ["远供系统巡检项目", "防雷器更换周期", "柜内滤网清理", "蓄电池与远供的配合",
               "红外测温在远供中的应用", "备件清单怎么配", "远程监控数据怎么看", "线路老化评估",
               "年检与停电计划", "运维成本核算"],
    "biaozhun": ["通信远供相关标准梳理", "铁路供电规范要点", "矿山防爆供电要求", "直流配电设计规范",
                 "光伏直流侧安全要求", "防雷接地标准对照", "海缆敷设规范", "隧道机电供电规范",
                 "电磁兼容要求", "验收试验项目清单"],
    "duibi": ["直流远供与交流远供对比", "高压远供与低压远供对比", "光伏直供与蓄电池方案对比",
              "铜缆与铝缆的经济性", "集中供电与分散取电对比", "单极与双极送出对比",
              "风冷与自然散热对比", "一体化机柜与分体供货对比", "自建线路与租用杆路对比",
              "直流远供与本地发电对比"],
    "gongcheng": ["某 8 公里基站远供工程复盘", "隧道群远供项目实施记录", "海岛 20 公里海缆远供案例",
                  "铁路区间远供改造记录", "高速外场远供组网实践", "矿区井下远供施工要点",
                  "光伏直供偏远站点实践", "应急抢险远供现场记录", "园区多站共享远供实践",
                  "超长距离远供的失败教训"],
}

ART_SECTIONS = {
    "xuanxing": ["先确定供电半径与负荷", "再定电压等级", "线缆与截面", "保护与监控配置", "常见选型误区"],
    "yuanli": ["系统由哪几段构成", "升压级如何工作", "线路上的电压分布", "远端降压与稳压", "效率与损耗的来处"],
    "jisuan": ["电流与功率的换算", "压降公式与参数", "截面反算", "线损与年电费", "结果校核"],
    "anzhuang": ["施工前的准备", "电缆敷设", "接头与终端", "柜体安装与接线", "通电前检查"],
    "fanglei": ["雷击从哪里进来", "分级防护的布局", "SPD 参数怎么看", "接地与等电位", "验收与复检"],
    "guzhang": ["先看现象再动手", "电压类故障", "绝缘与接地故障", "通信与监控故障", "处理后的验证"],
    "yunwei": ["日常巡检", "季度与年度项目", "易损件与备件", "数据驱动的维护", "成本与周期"],
    "biaozhun": ["通信行业要求", "铁路与公路要求", "矿山与防爆", "直流配电与光伏", "验收与试验"],
    "duibi": ["比较的维度", "投资对比", "运行成本对比", "可靠性与维护", "什么情况选哪种"],
    "gongcheng": ["项目背景", "方案选择过程", "实施中的问题", "运行数据", "可复用的经验"],
}


def build_articles(site):
    arts = []
    fams = site["families"]
    for ti, (tid, tname, tname_en, tdesc) in enumerate(ARTICLE_TYPES):
        pool = KW_POOL[tid]
        for k in range(100):
            r = Rand(site["sub"], "art", tid, k)
            fam = fams[(k // len(pool)) % len(fams)]
            sub = fam["subs"][(k * 3 + k // len(pool)) % len(fam["subs"])]
            kw = pool[k % len(pool)]
            v, i = sub[2], sub[3]
            km = sub[4]
            tag = r.pick(["", "", "（附计算表）", "（工程经验）", "（2026 版）", "（含案例）"])
            title = "%s：%s %s" % (kw, fam["name"], tag) if tag else "%s：%s" % (kw, fam["name"])
            title = title.strip()
            a = dict(type=tid, type_name=tname, type_name_en=tname_en, topic=kw, slug="%s-%s" % (tid, slug(title)[:6]),
                     title=title, family=fam["id"], family_name=fam["name"], family_name_en=fam["name_en"],
                     v=v, i=i, km=km, views=r.num(320, 9800), date="2026-%02d-%02d" % (r.num(1, 12), r.num(1, 28)))
            a["url"] = "/news/%s/%s/" % (tid, a["slug"])
            a["url_en"] = "/en/news/%s/%s/" % (tid, a["slug"])
            arts.append(a)
    return arts


ART_LEAD = [
    "把 {kw} 讲清楚，关键是先把距离、负荷与允许压降三个数摆在一起看：{v} 等级、{i} 电流、{km} 公里的线路，答案往往只有一个区间。",
    "现场问到 {kw} 时，工程师通常先反问三件事：供电半径多长、末端负载多大、有没有既有的电缆路由。这三个答案决定了后续全部配置。",
    "{kw} 不是孤立的参数问题。同样 {i} 的电流，送 1 公里和送 10 公里是两套完全不同的方案，本文按 {v} 级系统展开。",
]
ART_BODY = [
    ("第一步：把负荷折算成电流",
     "额定功率除以电压得到线路电流。{v} 系统里 {i} 的电流，对应约 {pkw} 的输送功率；如果是恒功率负载，还要按最低输入电压下的最大电流校核，通常比额定电流高 10%–20%。"),
    ("第二步：算压降",
     "两线制回路的压降为 ΔU=2ρLI/S，铜的 ρ 取 0.0175 Ω·mm²/m。{km} 公里、{i} 电流、按 8% 允许压降反算，需要的截面约 {need} mm²，向上取标准截面。"),
    ("第三步：看线损与年电费",
     "线损为 I²·2ρL/S，本工况下约 {loss} W。按全年 8760 小时、0.65 元/kWh 计，年电费约 {fee} 元；把截面加一档，投资增加但年电费下降，通常 3–5 年可回收。"),
    ("第四步：定保护与监控",
     "局端设过流与欠压保护，线路首末端各设一级防雷，分段点加绝缘监测。远端机上报输入电压、电流与柜温，欠压告警阈值取额定值的 90%，复位延时 30 s 防止抖动。"),
    ("第五步：核对接地与施工条件",
     "单点接地，接地电阻不大于 4 Ω；电缆与交流动力线保持 300 mm 以上间距；接头做防水处理并留检修余量。施工完成后先空载送电，再逐级带载。"),
]
ART_FAQ = [
    ("同样的功率，为什么电压越高线缆越细？", "线路电流与电压成反比，压降正比于电流、反比于截面；电压提高一倍，同样压降下所需截面约减半。"),
    ("远供线路能不能与光纤同缆？", "可以，光电复合缆就是把光纤与电源线做在同一护套内；但电源线的发热会影响光纤衰减，选型时要核对缆的允许电流。"),
    ("末端电压低于多少算不合格？", "一般要求不低于额定值的 90%，通信设备通常按 -40 V 作为欠压门限；具体以设备手册与验收规范为准。"),
    ("为什么建议分段供电？", "单段线路越长，故障影响面越大、定位越难；分段后可缩小停电范围，也便于按负荷增长逐段扩容。"),
]


ART_PREFIX = [
    "先把结论放前面：{kw}这个问题，答案落在「电压等级 + 线缆截面 + 分段方式」三个选项的组合里，不是单一参数能定。",
    "做过同类项目的工程师都知道，{kw}最容易出错的地方不在设备本身，而在把距离算短了、把压降算小了。",
    "这里给一套可以直接照着算的顺序，按 {v} 与 {i} 的工况逐步推，最后落到可采购的机型与线缆。",
    "本文不谈概念，只按数字走：{km} 公里、{i} 电流、{v} 电压等级，每一步都给可核对的算式。",
    "工程上判断 {kw} 是否成立，看三个数就够了：末端允许的最低电压、线路总电阻、以及最热天的负载峰值。",
    "如果现场已经有一段旧线路想复用，先别急着选机型——把旧缆的截面与长度代入 {kw} 的算式，往往结论会变。",
    "在 {km} 公里这个量级，{kw} 的边界条件通常由压降主导，线损次之，保护与接地决定长期可靠性。",
    "把 {kw} 拆开看，它同时约束了四件事：供电半径、末端容量、线缆投资与年运行电费，任意一项超标都要回头改方案。",
]

ART_EXTRA = [
    ("常见误判", "把 12 V 或 24 V 的短距经验直接搬到 {km} 公里，末端电压会掉到设备欠压门限以下；先按 {v} 等级重算，再谈线径。"),
    ("现场复核", "到现场先量三处：取电点空开容量、路由实际长度（含水平与垂直段）、末端设备的最低工作电压，这三项决定方案能不能落地。"),
    ("投资对比", "同样 {pkw} 的输送功率，提高一档电压等级通常能省下 30%–50% 的铜量；把这笔差价与局端设备溢价放在一张表里比，多数项目在 2 年内持平。"),
    ("施工细节", "接头是远供线路的薄弱点：压接后做绝缘恢复、加防水胶带与热缩管，接头两侧各留 1 m 余量，便于日后检修不剪缆。"),
    ("验收口径", "送电验收按三级带载做：30% 负载看空载电压偏差，70% 负载看温升，100% 负载连续 2 h 看末端电压是否仍在门限以上。"),
    ("扩容预留", "线缆截面按 5 年后的负载预留一档，比事后换缆便宜得多；局端机柜按 N+1 模块位预留，扩容只加模块不改柜。"),
    ("安全联锁", "检修必须做到可见断点：线路首端设隔离开关并挂牌，远端机内设放电电阻，断电后 5 min 内不得开盖。"),
    ("数据回传", "把末端电压、电流与柜温三个量回传到监控平台，欠压与过温设两级阈值，能提前发现接触电阻变大这类慢性故障。"),
]


def article_body(a, site):
    r = Rand(a["slug"], "ab", site["sub"])
    e = engineering(dict(v=a["v"], i=a["i"], km=a["km"]))
    d = dict(kw=a["topic"], v=fmt_v(a["v"]), i=fmt_i(a["i"]), km=("%g" % a["km"]),
             pkw=fmt_p(kw_power(a["v"], a["i"])), need="%.1f" % e["need"], loss="%.0f" % e["loss"],
             fee="%.0f" % (e["kwh"] * 0.65))
    heads = ART_SECTIONS[a["type"]]
    body = [x[1].format(**d) for x in ART_BODY]
    sections = []
    for idx, h in enumerate(heads):
        pre = r.pick(ART_PREFIX).format(**d) + " " if idx < 2 else ""
        sections.append((h, pre + body[idx % len(body)]))
    for h, t in r.picks(ART_EXTRA, 2):
        sections.insert(len(sections) - 1, (h, t.format(**d)))
    faqs = r.picks(ART_FAQ, 3)
    return dict(lead=r.pick(ART_LEAD).format(**d), sections=sections, faqs=faqs)
