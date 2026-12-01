#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 jobs.json 渲染成可点击的卡片看板（HTML + PNG）。

用法：
  python3 render_board.py --data jobs.json --out ./看板 [--png]

jobs.json 结构见 assets/example_jobs.json。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

BAND = {
    "near": {"color": "#0E9A8A", "badge_bg": "#E4F6F3", "badge_fg": "#0B7F73"},
    "mid": {"color": "#2F6FB5", "badge_bg": "#E8F0FA", "badge_fg": "#2A63A6"},
    "far": {"color": "#7B8794", "badge_bg": "#EDF0F3", "badge_fg": "#5B6673"},
}

CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
body { background:#EDF1F5; font-family:"Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei",sans-serif;
       -webkit-font-smoothing:antialiased; }
.poster { width:1800px; margin:0 auto; background:#F7F9FB; padding:54px 56px 40px; }
.head { border-bottom:2px solid #0E2438; padding-bottom:20px; margin-bottom:24px; }
.eyebrow { font-size:15px; letter-spacing:3px; color:#8A97A6; font-weight:500; margin-bottom:12px; }
h1 { font-size:46px; line-height:1.1; color:#0E2438; font-weight:700; letter-spacing:-0.5px; }
h1 em { font-style:normal; color:#0E9A8A; }
.sub { font-size:16px; color:#64748B; margin-top:14px; }
.legend { display:flex; gap:26px; margin-top:20px; font-size:14.5px; color:#5B6B7C; align-items:center; flex-wrap:wrap; }
.legend div { display:flex; align-items:center; gap:7px; }
.legend b { display:inline-block; width:24px; height:9px; border-radius:5px; }
.legend .dot { display:inline-block; width:9px; height:9px; border-radius:50%; background:#0E9A8A; margin-right:3px; }
.legend .click { margin-left:auto; background:#0E2438; color:#B9F0E7; padding:8px 16px; border-radius:99px;
                 font-weight:700; letter-spacing:.5px; }
.grid { display:grid; grid-template-columns:repeat(4,1fr); gap:18px; }
.card-link { display:flex; text-decoration:none; color:inherit; }
.card { width:100%; background:#fff; border-radius:18px; padding:22px 22px 18px; position:relative;
        box-shadow:0 1px 2px rgba(16,36,58,.06), 0 8px 22px rgba(16,36,58,.06);
        display:flex; flex-direction:column; min-height:250px;
        transition:transform .18s ease, box-shadow .18s ease; }
.card-link:hover .card { transform:translateY(-4px); box-shadow:0 4px 10px rgba(16,36,58,.10), 0 16px 34px rgba(16,36,58,.14); }
.card-link:hover .go { color:#0E9A8A; }
.card.near { border-top:4px solid #0E9A8A; }
.card.mid  { border-top:4px solid #2F6FB5; }
.card.far  { border-top:4px solid #7B8794; }
.card.rec  { background:linear-gradient(180deg,#F2FBF9 0%,#FFFFFF 42%); }
.card.weak { background:#FBFBFC; box-shadow:0 1px 2px rgba(16,36,58,.05); }
.card.weak h3, .card.weak .pay b { color:#7C8A99; }
.badge { display:inline-block; font-size:13px; font-weight:700; padding:4px 10px; border-radius:99px; }
.near .badge { background:#E4F6F3; color:#0B7F73; }
.mid  .badge { background:#E8F0FA; color:#2A63A6; }
.far  .badge { background:#EDF0F3; color:#5B6673; }
.tag { font-size:12px; font-weight:700; padding:4px 9px; border-radius:6px;
       background:#FFF1D6; color:#9A6A12; letter-spacing:.5px; }
.toprow { display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; gap:8px; }
.dots { font-size:13px; color:#0E9A8A; letter-spacing:2px; }
.dots i { font-style:normal; color:#DDE5EC; }
h3 { font-size:22px; color:#0E2438; font-weight:700; line-height:1.3; }
.comp { font-size:14px; color:#7C8A99; margin-top:6px; }
.pay { margin:16px 0 8px; display:flex; align-items:baseline; gap:6px; }
.pay b { font-size:30px; color:#0E2438; font-weight:700; letter-spacing:-0.5px; }
.pay span { font-size:14px; color:#94A3B8; }
.track { position:relative; height:8px; background:#EEF2F6; border-radius:5px; margin-bottom:16px; }
.track .exp { position:absolute; top:0; height:8px; background:#FFE0A3; border-radius:5px; }
.track .fill { position:absolute; top:0; height:8px; border-radius:5px; }
.near .fill { background:#0E9A8A; }
.mid  .fill { background:#2F6FB5; }
.far  .fill { background:#7B8794; }
.chip { align-self:flex-start; font-size:12.5px; color:#5B6B7C; background:#F1F5F9;
        padding:4px 10px; border-radius:6px; margin-bottom:10px; }
.need { font-size:15px; color:#22303F; line-height:1.55; }
.foot { margin-top:auto; padding-top:14px; font-size:13px; font-weight:700; color:#0E9A8A;
        display:flex; justify-content:space-between; align-items:center; gap:8px; }
.weak .foot { color:#9AA8B6; }
.foot .ord { font-size:12px; font-weight:700; color:#0B7F73; background:#E4F6F3;
             padding:3px 8px; border-radius:99px; margin-left:6px; }
.foot.alt { color:#94A3B8; font-weight:500; }
.go { font-size:12.5px; color:#A9B6C2; font-weight:600; white-space:nowrap; }
.summary { background:#0E2438; border-radius:18px; padding:24px; color:#fff; display:flex; flex-direction:column; }
.summary h4 { font-size:15px; letter-spacing:2px; color:#7FD3C7; margin-bottom:14px; }
.summary ol { list-style:none; counter-reset:s; }
.summary li { counter-increment:s; font-size:15px; line-height:1.5; padding-left:30px;
              position:relative; margin-bottom:12px; color:#E7EEF5; }
.summary li::before { content:counter(s); position:absolute; left:0; top:1px; width:20px; height:20px;
              border-radius:50%; background:#1F4A6B; color:#9FE3D8; font-size:12px; font-weight:700;
              text-align:center; line-height:20px; }
.summary a { color:#BFE9E2; text-decoration:none; border-bottom:1px dashed #3C6785; }
.summary p { margin-top:auto; font-size:12.5px; color:#7D93A6; line-height:1.6; }
.footer { margin-top:26px; padding-top:16px; border-top:1px solid #DDE5EC;
          display:flex; justify-content:space-between; font-size:13px; color:#94A3B8; }
"""


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def build_html(data):
    meta = data.get("meta", {})
    jobs = sorted(data["jobs"], key=lambda j: (j["minutes"], -j["score"]))
    domain = meta.get("domain", [4, 20])
    exp = meta.get("expect", [4, 7])
    dmin, dmax = domain
    exp_left = max(0.0, (exp[0] - dmin) / (dmax - dmin) * 100)
    exp_w = (exp[1] - exp[0]) / (dmax - dmin) * 100

    cards = []
    for j in jobs:
        band = j.get("band", "mid")
        left = max(0.0, (j["low"] - dmin) / (dmax - dmin) * 100)
        width = max(1.2, (j["high"] - j["low"]) / (dmax - dmin) * 100)
        total = j.get("max_score", 6)
        dots = "".join("<b>●</b>" if i < j["score"] else "<i>●</i>" for i in range(total))
        cls = band
        if j.get("status") == "rec":
            cls += " rec"
        if j["score"] == 0:
            cls += " weak"
        tag = f'<span class="tag">{esc(j["tag"])}</span>' if j.get("tag") else ""
        if j.get("status") == "rec" and j.get("rank"):
            foot = f'<span>★ 建议先投<span class="ord">第 {j["rank"]} 顺位</span></span>'
        elif j.get("status") == "rec":
            foot = '<span>★ 建议先投</span>'
        elif j["score"] == 0:
            foot = '<span>✕ 不建议投</span>'
        else:
            foot = '<span class="foot alt">· 可作备选</span>'
        cards.append(f"""<a class="card-link" href="{esc(j['href'])}" target="_blank" rel="noopener noreferrer">
<article class="card {cls}">
  <div class="toprow"><span class="badge">{j['minutes']}′ · {esc(j['area'])}</span>{tag}<span class="dots">{dots}</span></div>
  <h3>{esc(j['name'])}</h3>
  <div class="comp">{esc(j['company'])}</div>
  <div class="pay"><b>{j['low']}-{j['high']}K</b><span>/月</span></div>
  <div class="track"><div class="exp" style="left:{exp_left:.2f}%;width:{exp_w:.2f}%"></div>
    <div class="fill" style="left:{left:.2f}%;width:{width:.2f}%"></div></div>
  <div class="chip">{esc(j.get('req',''))}</div>
  <p class="need">{esc(j.get('need',''))}</p>
  <div class="foot">{foot}<span class="go">原帖 ↗</span></div>
</article></a>""")

    sm = data.get("summary") or {}
    items = "".join(
        f'<li><a href="{esc(it["href"])}" target="_blank" rel="noopener noreferrer">{esc(it["label"])}</a>'
        f'<br><span style="color:#94AFC2">{esc(it.get("sub",""))}</span></li>'
        for it in sm.get("items", []))
    summary = f"""<article class="summary">
  <h4>{esc(sm.get('title','按这个顺序投'))}</h4>
  <ol>{items}</ol>
  <p>{esc(sm.get('note',''))}</p>
</article>"""

    legend = f"""<div><b style="background:#0E9A8A"></b> {esc(meta.get('legend_near','近档'))}</div>
      <div><b style="background:#2F6FB5"></b> {esc(meta.get('legend_mid','中档'))}</div>
      <div><b style="background:#FFE0A3"></b> 你的期望 {exp[0]}-{exp[1]}K</div>
      <div><span class="dot"></span><span class="dot"></span><span class="dot"></span> 匹配度（满 {meta.get('max_score',6)}）</div>
      <div class="click">{esc(meta.get('click_hint','点卡片 → 打开原帖'))}</div>"""

    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{esc(meta.get('title','岗位看板'))}</title><style>{CSS}</style></head>
<body><div class="poster">
  <div class="head">
    <div class="eyebrow">{esc(meta.get('eyebrow',''))}</div>
    <h1>{esc(meta.get('title',''))}，<em>{esc(meta.get('highlight',''))}</em></h1>
    <div class="sub">{esc(meta.get('subtitle',''))}</div>
    <div class="legend">{legend}</div>
  </div>
  <div class="grid">{''.join(cards)}{summary}</div>
  <div class="footer"><span>{esc(meta.get('footer_left',''))}</span><span>{esc(meta.get('footer_right',''))}</span></div>
</div></body></html>"""


def find_chromium():
    for p in ("/usr/local/bin/chromium", "/usr/bin/chromium", "/usr/bin/chromium-browser",
              "/usr/bin/google-chrome"):
        if os.path.exists(p):
            return p
    for name in ("chromium", "chromium-browser", "google-chrome"):
        p = shutil.which(name)
        if p:
            return p
    return None


def shoot(html_path, png_path):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("跳过 PNG：未安装 playwright", file=sys.stderr)
        return False
    exe = find_chromium()
    try:
        with sync_playwright() as pw:
            kw = {"args": ["--no-sandbox", "--disable-dev-shm-usage", "--font-render-hinting=none"]}
            if exe:
                kw["executable_path"] = exe
            b = pw.chromium.launch(**kw)
            pg = b.new_page(viewport={"width": 1800, "height": 1400}, device_scale_factor=2)
            pg.goto("file://" + os.path.abspath(html_path))
            pg.wait_for_timeout(600)
            pg.locator(".poster").screenshot(path=png_path)
            b.close()
        return True
    except Exception as e:
        print(f"跳过 PNG：{e}", file=sys.stderr)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True, help="输出前缀，如 ./看板 → 看板.html / 看板.png")
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()

    data = json.load(open(a.data, encoding="utf-8"))
    html = build_html(data)
    base = os.path.splitext(os.path.abspath(a.out))[0]
    os.makedirs(os.path.dirname(base), exist_ok=True)
    html_path = base + ".html"
    open(html_path, "w", encoding="utf-8").write(html)
    print("HTML:", html_path, f"({len(data['jobs'])} 个岗位)")

    if a.png:
        png_path = base + ".png"
        if shoot(html_path, png_path):
            print("PNG :", png_path)


if __name__ == "__main__":
    main()
