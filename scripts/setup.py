#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「用户画像」编译成「筛选口径」。

新人只需要填一份 profile.json（我是谁、住哪、想找什么、给多少钱、会什么），
本脚本负责把它翻译成 match.py 用的 config.json，并告诉他还差什么。

用法：
  python3 setup.py --template                                  # 生成 profile.example.json
  python3 setup.py --profile profile.json --out config.json    # 编译口径
  python3 setup.py --profile profile.json --out config.json --check

设计原则：
  - 口径只从 profile 来，不在脚本里写死任何城市、薪资、技能
  - 缺必填项直接报错并说清怎么补，不猜、不留默认值糊过去
  - 通勤表可以为空，脚本会把风险说出来，而不是悄悄出一张空看板
"""
import argparse
import json
import os
import sys

# 只收录已人工核对过的城市编码。没收录的不要瞎猜，让用户去页面上确认。
KNOWN_CITY_CODE = {
    "成都": "101270100",
}

TEMPLATE = {
    "_说明": {
        "city": "目标城市，如 成都",
        "city_code": "BOSS 直聘的城市参数，可留空，内置表里有的会自动补；其余需在 BOSS 城市切换页的 URL 里确认（city= 后面的数字）",
        "direction": "岗位方向关键词，1-3 个，直接拼进搜索页，如 [\"短视频剪辑\",\"视频剪辑\"]",
        "exclude_words": "岗位名里出现这些词就剔除，防止标题写剪辑实际是销售/标注",
        "expect": "期望月薪区间，单位 K，如 [4,7]",
        "salary_floor": "薪资上限低于这个值直接剔除，单位 K；不填则取 expect 的下限",
        "max_commute": "能接受的最远单程通勤（分钟），超过就剔除，默认 90",
        "comfort_commute": "舒适通勤线（分钟），之内算近，默认 35",
        "home": "住处。address 只用于人看；coord 是 [纬度, 经度]，测通勤必须用它做起点",
        "skills": "自己会的工具/技能，用来生成加分规则，如 [\"剪映\",\"PR\",\"DaVinci Resolve\"]",
        "boosts": "想加权的岗位特征，如 [\"短剧\",\"信息流\",\"经验不限\"]",
        "commute": "片区 → 实测单程分钟数。第一次可以留空，但必须补测，否则无法判断通勤"
    },
    "city": "成都",
    "city_code": "",
    "direction": ["短视频剪辑", "视频剪辑", "后期制作"],
    "exclude_words": ["编导", "摄像", "主播", "运营", "销售", "标注"],
    "expect": [4, 7],
    "salary_floor": 4,
    "max_commute": 90,
    "comfort_commute": 35,
    "home": {"address": "", "coord": []},
    "skills": ["剪映", "PR"],
    "boosts": ["短剧", "信息流", "经验不限"],
    "commute": {}
}


def die(msg):
    print("错误：" + msg, file=sys.stderr)
    sys.exit(2)


def build_score_rules(profile):
    """技能各 +1，加分方向各 +2，总分封顶 6。"""
    rules = []
    for s in [x for x in profile.get("skills", []) if str(x).strip()][:3]:
        rules.append({"name": str(s), "any": [str(s)], "points": 1})
    for b in [x for x in profile.get("boosts", []) if str(x).strip()][:3]:
        rules.append({"name": str(b), "any": [str(b)], "points": 2})
    total = sum(r["points"] for r in rules)
    return rules, min(6, total)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", action="store_true", help="生成 profile.example.json")
    ap.add_argument("--profile")
    ap.add_argument("--out", default="config.json")
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    a = ap.parse_args()

    if a.template:
        path = os.path.abspath("profile.example.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(TEMPLATE, f, ensure_ascii=False, indent=2)
        print(json.dumps({"模板": path, "下一步": "复制成 profile.json，按自己的情况改，再跑 --profile profile.json"},
                         ensure_ascii=False, indent=2))
        return

    if not a.profile:
        die("缺少 --profile。先跑 --template 生成模板，或直接写一份 profile.json")

    if not os.path.exists(a.profile):
        die(f"找不到 {a.profile}")

    p = json.load(open(a.profile, encoding="utf-8"))
    tips = []

    city = str(p.get("city", "")).strip()
    if not city:
        die("profile 里缺 city（目标城市）。不知道城市就没法拼搜索页")

    city_code = str(p.get("city_code", "")).strip() or KNOWN_CITY_CODE.get(city, "")
    if not city_code:
        die(f"缺 {city} 的 city_code。打开 BOSS 直聘切到{city}，看地址栏 city= 后面那串数字填进 profile.city_code")

    direction = [str(x).strip() for x in p.get("direction", []) if str(x).strip()]
    if not direction:
        die("profile 里缺 direction（岗位方向关键词），至少一个")

    expect = p.get("expect") or []
    if not (isinstance(expect, list) and len(expect) == 2):
        die("profile.expect 要写成两个数字的区间，如 [4, 7]（单位 K）")
    expect = [float(expect[0]), float(expect[1])]
    if expect[0] > expect[1]:
        die("profile.expect 的下限比上限大，检查一下")

    floor = p.get("salary_floor")
    floor = float(floor) if floor not in (None, "") else expect[0]

    max_commute = p.get("max_commute") or 90
    comfort = p.get("comfort_commute") or 35
    if comfort > max_commute:
        die("comfort_commute（舒适线）不能大于 max_commute（最远）")

    home = p.get("home") or {}
    coord = home.get("coord") or []
    if not (isinstance(coord, list) and len(coord) == 2):
        tips.append("没填住处坐标 home.coord，测不了通勤。用地图工具取一次住处的经纬度，填成 [纬度, 经度]")

    commute = {str(k): int(v) for k, v in (p.get("commute") or {}).items()}
    if not commute:
        tips.append("通勤表是空的。第一次先用 --allow-unknown-commute 出一版「待测通勤」看板，再用地图工具逐片区测完补进来")
    else:
        tips.append(f"已带 {len(commute)} 个片区的实测通勤；新片区没测前会落在「待测通勤」")

    rules, max_score = build_score_rules(p)
    if not rules:
        tips.append("既没填 skills 也没填 boosts，所有岗位匹配分都会是 0，看板里就分不出优先级了")

    config = {
        "city": city,
        "city_code": city_code,
        "keywords": direction,
        "exclude_title_words": [str(x) for x in p.get("exclude_words", []) if str(x).strip()],
        "salary_floor": int(floor) if float(floor).is_integer() else floor,
        "expect": [int(x) if float(x).is_integer() else x for x in expect],
        "commute": commute,
        "commute_near_max": int(comfort),
        "commute_mid_max": int(round((comfort + max_commute) / 2)),
        "commute_far_max": int(max_commute),
        "max_score": max_score,
        "score_rules": rules,
        "home": {"address": home.get("address", ""), "coord": coord if len(coord) == 2 else []},
    }

    if a.check:
        print(json.dumps({"校验": "通过", "配置": config, "提示": tips}, ensure_ascii=False, indent=2))
        return

    out = os.path.abspath(a.out)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print(json.dumps({
        "config": out,
        "提示": tips,
        "看板参数建议": {
            "expect": config["expect"],
            "max_score": max_score,
            "domain": [max(0, config["salary_floor"] - 2), 20]
        },
        "下一步": [
            f"采集 {city} 的岗位（关键词：{'、'.join(direction)}），存成 raw/raw_日期.json",
            "逐条打开详情页读 JD，写「这岗位实际做什么」，存成 raw/jd_日期.json",
            "python3 scripts/match.py --raw raw/xxx.json --jd raw/jd_xxx.json --config config.json --out 台账.csv" +
            ("（通勤没测完时加 --allow-unknown-commute）" if not commute else ""),
            "python3 scripts/render_board.py --data jobs.json --out ./看板 --png"
        ]
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
