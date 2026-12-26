# -*- coding: utf-8 -*-
"""生成 180 天、每天 10 篇的定时草稿库 -> _src/drafts.json"""
import json, os, sys, datetime, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sitegen.config import SITES, ARTICLE_TYPES

LONGTAIL = [
    "山区基站远供怎么算压降", "光电复合缆远供的芯数怎么选", "5G AAU 拉远电源容量怎么定", "隧道照明远供分段方案",
    "海岛远供海缆怎么选型", "矿用防爆远供的本安参数怎么看", "铁路区间远供的防雷等级", "高速公路门架远供取电方式",
    "远端机宽压输入范围要留多少余量", "远供线路绝缘监测怎么设置阈值", "局端升压机 N+1 怎么配", "远供线缆铜芯还是铝芯",
    "长距离直流供电的接地方案", "远供系统年电费怎么核算", "光伏直供远供的可行性", "储能电站远供的备电联动",
    "远供线路雷击跳闸的排查顺序", "远端机高低温试验要求", "远供设备 IP65 与 IP67 的差别", "远供线路压降 8% 还是 10%",
    "远供系统监控用什么通信方式", "共站铁塔远供的计量方式", "远供线路分段点设在哪里", "远供直流断路器怎么选",
    "远供电缆的载流量修正系数", "远端机带载启动的冲击电流", "远供系统空载电压偏高怎么办", "远供线路施工的弯曲半径",
    "远供设备防腐等级怎么定", "远供系统谐波对通信的干扰", "局端与远端距离超过 30 km 的方案", "远供线路双回路冗余怎么做",
    "远端机输出纹波对摄像头的影响", "远供系统的防雷器怎么配", "远供线路接地电阻的验收值", "远供设备进线防水做法",
    "远供系统投运前的试验项目", "远供线路故障定位方法", "远端机远程复位怎么实现", "远供系统扩容的三种方式",
    "远供设备在高海拔的降额", "远供线路冬季覆冰的影响", "远供系统与油机备电的切换", "远供线路的防盗措施",
    "远供设备柜内温升的计算", "远供系统的电磁兼容测试", "远端机安装在抱杆上的要求", "远供线路穿管的必要性",
    "远供系统选型的三张表", "远供与本地取电的投资对比",
]


def drafts_for(cfg):
    sub = cfg["sub"]
    today = datetime.date.today()
    out = []
    fams = cfg["families"]
    n = 0
    for day in range(1, 181):
        d = today + datetime.timedelta(days=day)
        for k in range(10):
            fam = fams[(n * 7) % len(fams)]
            subi = fam["subs"][(n * 3) % len(fam["subs"])]
            tid, tname, tname_en, tdesc = ARTICLE_TYPES[(n // 10) % len(ARTICLE_TYPES)]
            kw = LONGTAIL[n % len(LONGTAIL)]
            variant = ["（工程问答）", "（现场记录）", "（2027 版）", "（含算例）", "（选型示例）"][n % 5]
            title = "%s：%s%s" % (kw, fam["name"], variant)
            slug = "%s-%s" % (tid, hashlib.md5(("%s-%d" % (sub, n)).encode()).hexdigest()[:8])
            rec = dict(type=tid, type_name=tname, type_name_en=tname_en, topic=kw, slug=slug,
                       title=title, family=fam["id"], family_name=fam["name"], family_name_en=fam["name_en"],
                       v=subi[2], i=subi[3], km=subi[4], views=300 + (n * 37) % 9000, date=d.strftime("%Y-%m-%d"))
            rec["url"] = "/news/%s/%s/" % (tid, slug)
            rec["url_en"] = "/en/news/%s/%s/" % (tid, slug)
            out.append(rec)
            n += 1
    return out


def main(site_id):
    out = drafts_for(SITES[site_id])
    path = os.path.join("_src", "drafts.json") if os.path.isdir("_src") else "drafts.json"
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("drafts", len(out), "->", path, out[0]["date"], out[-1]["date"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "A")
