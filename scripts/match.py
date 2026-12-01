#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把抓取到的原始岗位列表变成可投清单（CSV）。

用法：
  python3 match.py --raw raw.json --config config.json --out 岗位台账.csv [--jd jd.json]
                   [--allow-unknown-commute]

  --allow-unknown-commute  通勤还没测完时用：未实测片区的岗位不剔除，
                           状态记为「待测通勤」，排在可投之后。第一次上手必用，
                           否则通勤表为空的结果是一张空表。

输入：
  raw.json   列表，元素含 name / company / area / salary / tags / href
  jd.json    可选，列表，元素含 href / jd（详情页正文）
  config.json 筛选口径，模板见 references/config.md

输出：
  UTF-8-BOM CSV，按通勤分钟升序、匹配分降序；被剔除的条目也保留并写明原因。
"""
import argparse
import csv
import datetime as dt
import json
import os
import re

# BOSS 直聘把薪资数字放在 Unicode 私有区：\ue031-\ue03a 依次是 0-9
DECODE = {chr(0xE031 + i): str(i) for i in range(10)}

COLUMNS = ["日期", "岗位", "公司", "区域", "通勤", "薪资", "经验学历",
           "这岗位实际做什么", "匹配分", "状态", "链接"]


def decode_salary(s):
    if not s:
        return s
    return "".join(DECODE.get(ch, ch) for ch in s)


def parse_salary(raw, floor):
    """返回 (low, high, 文本, 问题)。解析不出就返回 (None, None, 原文, 原因)。"""
    text = decode_salary(raw).strip()
    units = re.findall(r"(\d+(?:\.\d+)?)\s*[-~—]\s*(\d+(?:\.\d+)?)", text)
    if "元/分" in text or "元每分" in text:
        nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]
        return None, None, text, "按分钟计件，不是月薪"
    if not units:
        nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]
        if len(nums) == 1:
            lo = hi = nums[0]
            return lo, hi, text, None
        return None, None, text, "薪资无法解析"
    lo, hi = float(units[0][0]), float(units[0][1])
    if "元" in text and "K" not in text and "k" not in text:
        lo, hi = lo / 1000, hi / 1000
    return lo, hi, text, None


def area_of(raw):
    parts = [p for p in str(raw or "").split("·") if p.strip()]
    return parts[-1] if parts else ""


def commute_of(area, config):
    table = config.get("commute", {})
    for key, minutes in sorted(table.items(), key=lambda kv: -len(kv[0])):
        if key and key in area:
            return key, minutes
    return "", None


def band_of(minutes, config):
    if minutes is None:
        return "unknown"
    if minutes <= config.get("commute_near_max", 35):
        return "near"
    if minutes <= config.get("commute_mid_max", 70):
        return "mid"
    return "far"


def score_of(job, jd, config):
    hay = " ".join([job.get("name", ""), job.get("tags", ""), jd or ""])
    total = 0
    hits = []
    for rule in config.get("score_rules", []):
        words = rule.get("any") or rule.get("all") or []
        ok = all(w in hay for w in words) if rule.get("all") else any(w in hay for w in words)
        if ok:
            total += rule.get("points", 0)
            hits.append(rule.get("name", "+"))
    return min(total, config.get("max_score", 6)), hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--jd")
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--allow-unknown-commute", action="store_true",
                    help="通勤未实测的岗位保留为「待测通勤」，不剔除")
    a = ap.parse_args()

    config = json.load(open(a.config, encoding="utf-8"))
    raw = json.load(open(a.raw, encoding="utf-8"))
    jd_map = {}
    if a.jd and os.path.exists(a.jd):
        for item in json.load(open(a.jd, encoding="utf-8")):
            jd_map[item.get("href")] = item.get("jd", "")

    floor = config.get("salary_floor", 0)
    exclude_words = config.get("exclude_title_words", [])
    seen = set()
    if os.path.exists(a.out):
        with open(a.out, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("链接"):
                    seen.add(row["链接"])

    rows = []
    stats = {"total": len(raw), "new": 0, "dupe": 0, "out": 0, "ok": 0, "unknown": 0}
    for job in raw:
        href = job.get("href", "")
        if href in seen:
            stats["dupe"] += 1
            continue
        seen.add(href)
        stats["new"] += 1
        area = area_of(job.get("area"))
        key, minutes = commute_of(area, config)
        lo, hi, sal_text, sal_problem = parse_salary(job.get("salary"), floor)
        score, hits = score_of(job, jd_map.get(href, ""), config)

        reason = ""
        if any(w in job.get("name", "") for w in exclude_words):
            reason = "岗位方向不符"
        elif sal_problem:
            reason = sal_problem
        elif hi is None:
            reason = "薪资无法解析"
        elif hi < floor:
            reason = f"薪资上限低于 {floor}K"
        elif minutes is None and not a.allow_unknown_commute:
            reason = "区域未实测通勤"
        elif minutes is not None and minutes > config.get("commute_far_max", 90):
            reason = f"单程 {minutes} 分钟，过远"

        if reason:
            stats["out"] += 1
            status = "剔除"
        elif minutes is None:
            stats["unknown"] += 1
            status = "待测通勤"
        else:
            stats["ok"] += 1
            status = "可投"

        rows.append({
            "日期": a.date,
            "岗位": job.get("name", ""),
            "公司": job.get("company", ""),
            "区域": area,
            "通勤": f"{minutes} 分钟" if minutes is not None else "未实测",
            "薪资": f"{lo:g}-{hi:g}K" if lo is not None and hi is not None else sal_text,
            "经验学历": job.get("tags", ""),
            "这岗位实际做什么": reason or "待补：读 JD 后一句话",
            "匹配分": score,
            "状态": status,
            "链接": href,
        })

    order = {"可投": 0, "待测通勤": 1, "剔除": 2}
    rows.sort(key=lambda r: (order[r["状态"]],
                             int(re.findall(r"\d+", r["通勤"])[0]) if re.findall(r"\d+", r["通勤"]) else 999,
                             -int(r["匹配分"])))

    exists = os.path.exists(a.out)
    with open(a.out, "a", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        if not exists:
            w.writeheader()
        w.writerows(rows)

    print(json.dumps({"统计": stats, "可投": stats["ok"], "待测通勤": stats["unknown"],
                      "剔除": stats["out"], "输出": os.path.abspath(a.out)},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
