# -*- coding: utf-8 -*-
"""内容引擎：产品/案例/文章的文本与工程数值生成（中/英）。"""
import hashlib
import math
import random
from .config import INDUSTRIES, ARTICLE_TYPES, CITIES, COMPANY


class Rand:
    def __init__(self, *seed):
        h = hashlib.md5(("|".join(str(s) for s in seed)).encode("utf-8")).hexdigest()
        self.r = random.Random(int(h[:16], 16))

    def pick(self, seq):
        return seq[self.r.randrange(len(seq))]

    def picks(self, seq, n):
        s = list(seq)
        self.r.shuffle(s)
        return s[:n]

    def randrange(self, n):
        return self.r.randrange(n)

    def shuffle(self, seq):
        self.r.shuffle(seq)
        return seq

    def num(self, lo, hi, nd=0):
        v = self.r.uniform(lo, hi)
        return round(v, nd) if nd else int(round(v))


def fmt_v(v):
    if v >= 1000:
        s = ("%.1f" % (v / 1000.0)).rstrip("0").rstrip(".")
        return s + " kV"
    return "%d V" % v


def fmt_i(i):
    if i >= 1000:
        return "%.1f kA" % (i / 1000.0)
    if i == int(i):
        return "%d A" % int(i)
    return "%.1f A" % i


def fmt_p(kw):
    if kw >= 1000:
        return "%.1f MW" % (kw / 1000.0)
    if kw == int(kw):
        return "%d kW" % int(kw)
    return "%.2f kW" % kw


def kw_power(v, i):
    return v * i / 1000.0


# ---------------- 工程核算 ----------------
RHO = 0.0175  # 铜电阻率 Ω·mm²/m
SECTIONS = [2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95]


def engineering(p):
    """按额定电压、电流、距离反推截面、压降、线损、效率与年耗电，物理自洽。"""
    v, i, km = float(p["v"]), float(p["i"]), float(p["km"])
    L = km * 1000.0
    du_allow = 0.08 * v          # 允许压降 8%
    need = 2 * RHO * L * i / du_allow if i > 0 else 2.5
    S = 2.5
    for s in SECTIONS:
        S = s
        if s >= need:
            break
    du = 2 * RHO * L * i / S
    loss = i * i * 2 * RHO * L / S
    p_out = v * i
    eta = p_out / (p_out + loss) * 100 if p_out else 96.0
    hours = 8760
    kwh = loss * hours / 1000.0
    drop_pct = du / v * 100
    return {
        "L_km": km, "S": S, "need": need, "du": du, "drop_pct": drop_pct,
        "loss": loss, "eta": eta, "kwh": kwh,
        "i_rated": i, "p_out_kw": p_out / 1000.0,
        "v_remote": v - du,
        "cost_year": kwh * 0.65,
    }


# ---------------- 文本库：产品 ----------------
OV1 = [
    "{name}用于把局端电源升到 {v} 直流，经 {cable} 送到 {km} 公里外，再由同系列远端设备降到负载电压。设备额定输出 {v}/{i}，折算 {p}，在 {app} 这类点位上做过长时间连续运行验证。",
    "{name}是 {family} 中的 {subcat} 机型，额定 {p}（{v}/{i}），按 {km} 公里的线路长度整定压降与保护。整机以模块化功率单元加监控单元构成，输出经直流断路器与防雷单元接入 {cable}。",
    "在 {app} 场景里，取电点往往离设备很远。{name} 的做法是把 {v} 直流的输送段做长、把末端降压做近：局端额定 {p}、输出 {i}，配套 {cable} 时线路压降按满载 {drop} V 设计。",
]
OV2 = [
    "变换级采用隔离型 LLC 加同步整流，开关频率 40–60 kHz，负载 30%–100% 区间效率保持在 {eta}% 以上。输出侧 LC 滤波后纹波小于 1%，远端设备不需要再加一级稳压。",
    "功率单元 N+1 冗余，单模块故障时自动退出，剩余模块按 1.2 倍过载支撑 10 min，配合监控单元上报告警，避免整条线路失电。",
    "输入侧支持 -48V 与 220V 交流两种取电方式，内置软启动与输入浪涌抑制，起动电流限制在额定值的 1.3 倍以内，适合与机房既有开关电源并联取电。",
]
OV3 = [
    "监控单元采集输入/输出电压电流、绝缘电阻、柜内温度与防雷器状态，经 RS485（Modbus-RTU）或以太网上报；支持远程复位与限流值下发，山区站点不必每次派人上山。",
    "保护配置完整：输入欠压/过压、输出过流/短路、线路绝缘下降、防雷器劣化、过温降额与门开告警，动作值可在面板整定并写入调试记录。",
    "柜体按户外无人值守设计：双层门、防雨帽、进出线走底部防水接头，柜内配加热除湿与温控风机，−40 ℃～+70 ℃ 存储、−25 ℃～+55 ℃ 运行。",
]

FEATS_COMMON = [
    "升压级效率 {eta}%，满载 8 小时温升不超过 30 K",
    "输出纹波小于 1%，远端设备可直供，不必再加滤波",
    "线路压降按满载 {du} V（{drop}%）核算，末端电压仍在本机输入范围内",
    "输入欠压、输出过流、绝缘下降、防雷劣化四类告警可远程上报",
    "柜内加热除湿与温控风机联动，湿度 95% 不凝露",
    "整机 48 h 满载老化，出报告随机交付",
    "支持 4G/以太网双通道回传，断网时本地循环存储 30 天数据",
    "防雷单元可带电更换，不中断线路供电",
    "远端机支持宽压输入，线路压降 15% 以内均能正常输出",
    "模块化功率单元，现场可单独更换，备件通用",
    "铜排按 1.2 倍额定电流选型，接头镀锡并加防松垫圈",
    "柜体 2.0 mm 冷轧钢板折弯，外部静电喷塑，盐雾 480 h 不起泡",
]

SPEC_KEYS = ["型号", "额定输出电压", "额定输出电流", "额定功率", "输入电压范围", "线路长度（设计值）",
             "推荐线缆", "满载线路压降", "线路损耗", "系统效率", "输出电压精度", "输出纹波",
             "保护功能", "冷却方式", "防护等级", "工作温度", "通信接口", "外形尺寸", "重量"]

TOPOS = ["隔离 LLC + 同步整流", "移相全桥 + 高频变压器", "交错并联 Boost + 隔离 DC/DC", "三电平 Buck/Boost + 隔离级"]
COOLS = ["智能风冷（调速风机）", "自然散热 + 风冷辅助", "强制风冷 + 导热灌封", "风冷 + 柜内热交换"]

BUILD = [
    "功率单元与控制板分腔布置，强弱电走线槽物理隔开；铜排按 1.2 倍额定电流选型并镀锡，接头加碟形垫圈防松。出厂前完成 48 h 满载老化、绝缘耐压与温升测试。",
    "柜内母排采用无感叠层结构，回路电感控制在 150 nH 以内，抑制关断过压；所有采样通道做 2.5 kV 隔离，与主控单点接地。",
    "机箱按户外无人值守设计：双层门、防雨帽、底部防水接头进线；柜内加热器与温控风机联动，湿度 95% 时不凝露。",
]
FIELD = [
    "现场施工时，取样线应接到远端机输入端而不是局端出口，否则线路压降带来的偏差会被补偿掉，末端反而欠压。",
    "多段线路串联供电时，每段入口加装直流断路器与防雷单元；分段点做绝缘监测，便于定位是哪一段受潮或受损。",
    "电缆敷设避免与交流动力电缆长距离并行，必需并行时保持 300 mm 以上间距，交叉处呈 90°。",
    "接地采用单点接地，接地电阻不大于 4 Ω；防雷地与工作地分开引入，最后在接地排汇合。",
]
CASE_LINE = [
    "同地区一个 5 km 的站点，原方案用 2×6 mm² 电缆，满载末端欠压 6%，改用本机 800V 输出后压降降到 2.8%，不再触发低压告警。",
    "某隧道项目把远端机从洞内移到洞口的配电箱，检修不必再申请停电窗口，年维护工时下降约 40%。",
    "有一条线路在雷雨季反复跳闸，加装二级防雷并重做接地后排障率降到每年 1 次以内。",
    "对比过交流远供方案：同样的 8 km 距离，交流方案需要加装升压变压器与无功补偿，直流方案柜体占地少一半。",
]

APP_TPL = {
    "default": ("{app}的用电特点", "负载集中在 {km} 公里范围内，取电点与设备点分离，线路一旦停电恢复成本高；本机型按该距离的压降与防雷要求整定，末端电压不低于额定值的 92%。"),
}


def product_content(p, site):
    r = Rand(p["slug"], "c", site["sub"])
    e = engineering(p)
    app = p["apps"][0]
    d = dict(name=p["name"], v=fmt_v(p["v"]), i=fmt_i(p["i"]), p=fmt_p(p["kw"]),
             km=("%g" % p["km"]), cable=p["cable"], family=p["family_name"], subcat=p["subcat"],
             app=app, eta="%.1f" % e["eta"], du="%.0f" % e["du"], drop="%.1f" % e["drop_pct"])
    summary = ("{name}，额定 {v}/{i}（{p}），设计线路长度 {km} km，配套 {cable} 时满载压降约 {du} V，"
               "适用于 {app} 等需要把电送到几公里外的场合。").format(**d)
    overview = [x.format(**d) for x in r.picks(OV1, 1)] + \
               [x.format(**d) for x in r.picks(OV2, 1)] + \
               [x.format(**d) for x in r.picks(OV3, 1)]
    feats = [x.format(**d) for x in r.picks(FEATS_COMMON, 6)]
    spec = [
        ("型号", p["model"]),
        ("额定输出电压", fmt_v(p["v"])),
        ("额定输出电流", fmt_i(p["i"])),
        ("额定功率", fmt_p(p["kw"])),
        ("输入电压范围", r.pick(["-40～-60 V DC / 176～264 V AC", "-48 V DC（-38～-58 V）/ 220 V AC", "220 V AC ±20% 或 -48 V DC"])),
        ("设计线路长度", "%g km" % p["km"]),
        ("推荐线缆", p["cable"]),
        ("满载线路压降", "%.1f V（%.1f%%）" % (e["du"], e["drop_pct"])),
        ("线路损耗", "%.0f W（占输出 %.1f%%）" % (e["loss"], 100 - e["eta"])),
        ("系统效率（含线路）", "%.1f%%" % e["eta"]),
        ("输出电压精度", r.pick(["±1%", "±0.5%", "±1.5%"])),
        ("输出纹波（rms）", r.pick(["<1%", "<0.5%", "<2%"])),
        ("保护功能", "输入欠压/过压、输出过流/短路、绝缘监测、防雷劣化、过温降额"),
        ("冷却方式", r.pick(COOLS)),
        ("防护等级", p["env"].split(" ")[0] if p["env"] else "IP65"),
        ("工作温度", "-25 ℃～+55 ℃（55 ℃ 以上降额）"),
        ("通信接口", r.pick(["RS485 / Modbus-RTU", "RS485 + 以太网", "RS485 + 4G", "干接点 + RS485"])),
        ("外形尺寸", "%d×%d×%d mm" % (r.num(420, 800), r.num(300, 600), r.num(160, 400))),
        ("重量", "%d kg" % r.num(18, 95)),
    ]
    calc = ("按 {v}/{i}、{km} km、{cable} 核算：线路电流 {i}，允许压降取 8%（{dua:.0f} V），"
            "所需截面 {need:.1f} mm²，选 {S:g} mm² 后实际压降 {du:.1f} V（{drop:.1f}%），"
            "线路损耗 {loss:.0f} W，含线路系统效率 {eta:.1f}%，年线路损耗约 {kwh:.0f} kWh。"
            "末端电压 {vr:.0f} V，仍在本机输入范围之内。").format(
        v=fmt_v(p["v"]), i=fmt_i(p["i"]), km=("%g" % p["km"]), cable=p["cable"],
        dua=0.08 * p["v"], need=e["need"], S=e["S"], du=e["du"], drop=e["drop_pct"],
        loss=e["loss"], eta=e["eta"], kwh=e["kwh"], vr=e["v_remote"])
    LOAD_BY_APP = {
        "基站拉远": "RRU/AAU 与传输设备", "监控供电": "摄像机、杆件与传输终端", "室分覆盖": "室分主机与远端单元",
        "隧道监控": "隧道摄像机、情报板与检测器", "园区照明": "路灯与园区监控", "5G 基站": "AAU 与基带单元",
        "公路监控": "外场摄像机与门架设备", "管廊监测": "管廊传感、照明与排水泵", "铁路区间": "区间信号与通信设备",
        "高速公路": "外场监控、ETC 门架与情报板", "城市管廊": "传感、照明与排水泵", "矿山井下": "井下照明、传感器与水泵",
        "海岛岛屿": "通信设备、海水淡化与照明", "边防哨所": "通信、监控与生活用电", "海上平台": "助航负载与海底电缆供电",
        "光伏电站": "组串直供与场站辅机", "储能电站": "储能簇与站用电源", "市政照明": "道路与园区照明",
        "产业园区": "园区监控、照明与充电设施", "水利泵站": "泵站辅机、闸门与监测", "应急通信": "应急通信车与便携基站",
        "军工科研": "试验设备与宽温负载", "数据中心": "机柜与制冷辅机", "通信铁塔": "塔上 RRU 与共站设备",
        "联通电信共站": "共站 RRU 与传输", "高铁沿线": "沿线基站、视频与监测设备", "移动通信": "5G AAU/RRU 拉远",
    }
    apps = [(a, "{a}场景下负载以 {load} 为主，供电半径 {km} 公里，本机型按该工况的压降、保护定值与 {env} 配置。".format(
        a=a, load=LOAD_BY_APP.get(a, "通信与监控设备"), km=("%g" % p["km"]), env=p["env"]))
        for a in p["apps"]]
    selection = [
        (r.pick(["按距离选电压等级", "先算压降再定机型", "按负载峰值留裕量"]),
         "距离 3 km 以内可用 400 V 级；5 km 以上建议 600～1000 V；10 km 以上按 1500 V 及以上配置，同时核算线缆投资与线损电费的平衡点。"),
        (r.pick(["线缆截面怎么定", "截面与投资的平衡", "多大规模需要分支"]),
         "按满载电流与允许压降 8% 反算截面，再向上取一档标准截面；若末端还有分支，主干截面按分支总和计算并留 20% 裕量。"),
    ]
    faqs = [
        ("末端电压偏低怎么办？", "优先提高输送电压等级，其次加大线缆截面，两者都会降低压降；不建议在远端加装升压器，会引入新的故障点。"),
        ("线路绝缘下降如何定位？", "在分段点装绝缘监测单元，逐段停电测量；多数情况是接头进水或电缆护套破损，处理后烘干再做绝缘测试。"),
        ("能不能和交流远供混用？", "可以，但同一根电缆内不得混走交流与直流回路；两套系统的接地需分开引至接地排，避免环流。"),
        ("防雷器多久更换？", "每年雷雨季前检查一次状态窗，劣化指示变色即更换；雷击频繁地区建议两年整体更换一次。"),
        ("远端机可以带多大冲击负载？", "允许 1.2 倍额定电流持续 10 min、2 倍持续 5 s；电机类负载建议按 3 倍起动电流核算，必要时加软启动。"),
        ("是否支持太阳能直流输入？", "支持宽压直流输入，配合 MPPT 前级可直接接光伏组串，但需按组串电压范围重新整定保护定值。"),
    ]
    return dict(summary=summary, overview=overview, features=feats, spec=spec, calc=calc,
                apps=apps, selection=selection, faqs=r.picks(faqs, 4),
                build=r.pick(BUILD), field=r.pick(FIELD), case_line=r.pick(CASE_LINE),
                eta="%.1f%%" % e["eta"], power=fmt_p(p["kw"]), ctrl=r.pick(["RS485", "RS485+以太网", "RS485+4G"]),
                drop="%.1f%%" % e["drop_pct"], cool=r.pick(["风冷", "风冷+热交换"]), ripple="<1%")


# ---------------- 英文产品 ----------------
EN_OV1 = [
    "{name} steps the central-office supply up to {v} DC and feeds a remote unit {km} km away over {cable}. Rated {p} at {v}/{i}, it is configured for {app} sites where the power source and the load sit far apart.",
    "Part of the {family} range, {name} delivers {p} ({v}/{i}) over a designed line length of {km} km. The rectifier, monitoring and surge stages share one enclosure, with the output breaker sized for {cable}.",
]
EN_OV2 = [
    "An isolated LLC stage with synchronous rectification keeps efficiency above {eta}% between 30% and 100% load. Output ripple stays under 1%, so the remote terminal needs no extra regulation stage.",
    "Power modules run N+1, and a failed module drops out automatically while the rest carry 120% for ten minutes, with an alarm pushed to the monitoring unit.",
]
EN_FEATS = [
    "Line drop calculated at {du} V ({drop}%) at full load, end voltage stays inside the remote unit input window",
    "Under-voltage, over-current, insulation and SPD alarms reported over RS485, Ethernet or 4G",
    "Cabinet heater and fan work together to stop condensation at 95% RH",
    "48-hour full-load burn-in with a test report shipped with every unit",
    "Surge arresters replaceable under live line, no need to cut the feed",
    "2.0 mm folded steel enclosure, electrostatic powder coating, 480 h salt spray",
]


def product_content_en(p, site):
    r = Rand(p["slug"], "en", site["sub"])
    e = engineering(p)
    d = dict(name=p["name_en"], v=fmt_v(p["v"]), i=fmt_i(p["i"]), p=fmt_p(p["kw"]),
             km=("%g" % p["km"]), cable=p["cable"].replace("铜芯", "copper").replace("光伏电缆", "PV cable")
             .replace("高压电缆", "HV cable").replace("海缆", "submarine cable").replace("矿用电缆", "mining cable"),
             family=p["family_name_en"], app=p["app_en"], eta="%.1f" % e["eta"],
             du="%.0f" % e["du"], drop="%.1f" % e["drop_pct"])
    summary = ("{name}: {p} at {v}/{i}, designed for a {km} km line over {cable}, "
               "with {du} V full-load drop calculated end to end.").format(**d)
    overview = [x.format(**d) for x in EN_OV1] + [x.format(**d) for x in EN_OV2]
    feats = [x.format(**d) for x in EN_FEATS]
    spec = [
        ("Model", p["model"]),
        ("Rated output voltage", fmt_v(p["v"])),
        ("Rated output current", fmt_i(p["i"])),
        ("Rated power", fmt_p(p["kw"])),
        ("Input", "-48 V DC (-38 to -58 V) or 220 V AC ±20%"),
        ("Designed line length", "%g km" % p["km"]),
        ("Recommended cable", d["cable"]),
        ("Full-load line drop", "%.1f V (%.1f%%)" % (e["du"], e["drop_pct"])),
        ("Line loss", "%.0f W" % e["loss"]),
        ("System efficiency incl. line", "%.1f%%" % e["eta"]),
        ("Regulation", "±1%"),
        ("Ripple (rms)", "<1%"),
        ("Protection", "Input UV/OV, output OC/SC, insulation, SPD ageing, over-temperature"),
        ("Cooling", "Intelligent forced air"),
        ("Ingress protection", p["env"].split(" ")[0] if p["env"] else "IP65"),
        ("Operating temperature", "-25 to +55 °C"),
        ("Communication", "RS485 / Modbus-RTU, optional Ethernet or 4G"),
        ("Dimensions", "600×450×250 mm"),
        ("Weight", "45 kg"),
    ]
    faqs = [
        ("How is the voltage level chosen?", "Up to 3 km a 400 V class is normally enough; beyond 5 km use 600–1000 V, and above 10 km consider 1500 V with the cable cost balanced against line losses."),
        ("What if the end voltage sags?", "Raise the transmission voltage first, then increase cable cross-section. Adding a booster at the far end creates another failure point."),
        ("Can it share a route with AC feeders?", "Not in the same cable. Keep 300 mm separation from AC power cables, cross at 90 degrees where unavoidable."),
        ("Is PV input supported?", "Yes, with a wide-range DC input and an MPPT front stage; protection settings must be re-commissioned for the string voltage window."),
    ]
    return dict(summary=summary, overview=overview, features=feats, spec=spec, faqs=faqs[:3],
                calc=("Line current %s over %s km with %s gives a %.1f V drop and %.0f W loss, "
                      "system efficiency %.1f%% including the line.").format(
                    fmt_i(p["i"]), ("%g" % p["km"]), d["cable"], e["du"], e["loss"], e["eta"]),
                apps=[(a, "Typical load: communication and monitoring equipment, %s km from the feed point." % ("%g" % p["km"])) for a in _apps_en(p)],
                selection=[],
                build="Modules and control board sit in separate compartments; busbars are tinned and sized at 120% of rated current.",
                field="Signal sampling is taken at the remote unit input so line drop is not compensated away.",
                case_line="A comparable 5 km site moved from 400 V to 800 V and cut line drop from 6% to 2.8%.",
                eta="%.1f%%" % e["eta"], power=fmt_p(p["kw"]), ctrl="RS485",
                drop="%.1f%%" % e["drop_pct"], cool="Forced air", ripple="<1%")


APP_EN = {"通信铁塔": "telecom tower", "移动通信": "mobile network", "联通电信共站": "co-built site",
          "铁路信号": "railway signalling", "高铁沿线": "high-speed rail", "公路隧道": "road tunnel",
          "高速公路": "expressway", "城市管廊": "utility tunnel", "矿山井下": "underground mine",
          "海岛岛礁": "island and reef", "边防哨所": "border post", "海上平台": "offshore platform",
          "光伏电站": "PV plant", "储能电站": "energy storage", "市政照明": "municipal lighting",
          "产业园区": "industrial park", "水利泵站": "water pumping station", "应急通信": "emergency communication",
          "军工科研": "defence research", "数据中心": "data centre"}


def _apps_en(p):
    return [APP_EN.get(a, a) for a in p["apps"]]
