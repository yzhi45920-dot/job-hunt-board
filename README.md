# 求职岗位看板 · job-hunt-board

把招聘平台（BOSS 直聘）上搜到的几十条岗位，筛成**一张能直接做决定的卡片看板**：
哪些能投、通勤多久、给多少钱、要什么条件、点一下就跳回原帖。

> **第一次用，先做两件事**：①把简历发给助手（Word / PDF / 截图 / 贴文字都行）②在浏览器里扫码登录 BOSS 直聘。
> 这两件只有你本人能做——简历决定加分规则和门槛判断，登录态决定能不能读到 JD 正文。
>
> **在线版图文指南：[yzhi45920-dot.github.io/job-hunt-board](https://yzhi45920-dot.github.io/job-hunt-board/)**（五件事，手机也能看）
> 也可以下 [`docs/开工指南.html`](docs/开工指南.html) 双击打开，离线看。

一份完整执行产出三样东西：

| 产物 | 说明 |
| --- | --- |
| `jobs.json` | 结构化岗位数据，渲染脚本的唯一输入 |
| `看板.html` | 卡片式看板，每张卡可点击跳转原招聘页，可离线双击打开 |
| `看板.png` | 同版式图片，便于发微信或贴群 |

## 看板长这样

[<img src="docs/board-preview.png" width="620" alt="成都短视频剪辑岗看板预览">](docs/board-preview.png)

> 一屏 15 个岗位：通勤徽章、薪资条（浅黄是期望区间 4–7K）、6 个匹配点、需求一句、状态与"原帖 ↗"。
> 可直接投的前 7 个标了顺位，右侧结论卡给出"按这个顺序投"。整张卡可点击，直接跳 BOSS 原帖。

## 它解决什么问题

招聘 App 的岗位列表信息密度极低：通勤多远、给多少钱、到底干什么，全靠一条条点进去猜。
这套流程把**决策所需的信息压到一屏**里，并且剔除掉标题写着"剪辑"、实际在卖房或做数据标注的坑位，最后给出"按这个顺序投"的结论。

## 别人怎么用：交简历、登 BOSS，然后填一份画像

**第一件事不是跑脚本，而是交两样东西给助手**：简历（任何格式）和 BOSS 登录态（扫码，只有你本人能做）。
技能被调用时会主动向你要这两样，话术模板在 [`references/kickoff.md`](references/kickoff.md)——
没简历就口述经历，助手替你整理；没登录态就读不到 JD 正文，看板会退化。

这两件齐了，再填画像。这套东西不在脚本里写死城市、薪资、技能，换人用只换一份 `profile.json`：

```bash
python3 scripts/setup.py --template                    # 生成 profile.example.json
cp profile.example.json profile.json                   # 按自己的情况改
python3 scripts/setup.py --profile profile.json --out config.json
```

`profile.json` 里必须填的是：**城市 + 岗位方向、期望薪资、住处经纬度、能接受的最远通勤、自己会的工具**。
`setup.py` 会把它们翻译成筛选口径（关键词、薪资下限、通勤分档阈值、加分规则），并直接列出「还差什么」。

第一次跑没有通勤数据很正常，`match.py` 加 `--allow-unknown-commute` 先出一版「待测通勤」看板，测完再出正式版。
**不加这个参数、通勤表又为空，结果是一张空表**——这是新人最常踩的坑。

完整的准备清单、六步跑通、卡点排查见 [`references/onboarding.md`](references/onboarding.md)，图文版见 [`docs/开工指南.html`](docs/开工指南.html)。

## 工作流（7 步）

0. **交简历、登录 BOSS** — 向用户要简历，请他扫码登录；确认搜索结果页能看到岗位卡片再往下走。
1. **填画像** — `profile.json` + `setup.py` 编译出 `config.json`，口径一律由脚本生成，不手写。
2. **采集列表** — 按城市 + 岗位方向拼搜索页，逐关键词取首页，合并去重。
3. **读 JD** — 打开详情页，用不超过 40 字写清"这岗位实际做什么"，识别包装话术，剔除销售/标注/拉注册类岗位。
4. **打分筛选** — `match.py` 负责薪资解码与区间解析、硬门槛剔除、关键词命中、匹配分（0–6）、通勤分档、跨天去重。
5. **通勤实测** — 用地图工具的公交路线规划，起点固定住处坐标，逐片区取**真实耗时**。只写实测值，禁止按直线距离估算。
6. **出看板** — `render_board.py` 输出 HTML + PNG。排版规则由脚本保证，不要手改 HTML。

## 快速开始

```bash
# 0. 画像 → 口径
python3 scripts/setup.py --profile profile.json --out config.json

# 1-2. 采集 + 读 JD 产出 raw/raw_YYYYMMDD.json 与 raw/jd_YYYYMMDD.json（走浏览器，见 references/pitfalls.md）

# 3. 筛选 + 打分（通勤没测完时加 --allow-unknown-commute）
python3 scripts/match.py --raw raw/raw_YYYYMMDD.json --jd raw/jd_YYYYMMDD.json \
  --config config.json --out 台账_YYYYMMDD.csv --allow-unknown-commute

# 4. 出看板（HTML + PNG）
python3 scripts/render_board.py --data jobs.json --out ./看板 --png
```

`jobs.json` 的字段定义照着 [`assets/example_jobs.json`](assets/example_jobs.json) 填，那是一份 15 条岗位的完整真实样例。

## 目录结构

```
job-hunt-board/
├── SKILL.md                     # 技能说明与工作流
├── agents/
│   ├── doubao.yaml              # 豆包技能元信息
│   └── openai.yaml
├── assets/
│   ├── example_jobs.json        # jobs.json 完整示例（15 条真实岗位）
│   └── profile.example.json     # 用户画像模板（setup.py --template 生成）
├── docs/
│   ├── 开工指南.html            # 图文版上手说明（五件事，可直接双击打开）
│   └── board-preview.png        # 看板成品预览图
├── references/
│   ├── kickoff.md               # 首轮话术：先要简历、再让用户登录 BOSS
│   ├── onboarding.md            # 新人上手：准备什么、六步跑通、卡点排查
│   ├── config.md                # 筛选口径字段说明 + 通勤实测表
│   └── pitfalls.md              # 采集与判断的踩坑清单
└── scripts/
    ├── setup.py                 # 画像 → 筛选口径（profile.json → config.json）
    ├── match.py                 # 解码 / 筛选 / 打分 / 去重
    └── render_board.py          # 渲染 HTML / PNG 看板
```

## 依赖

- Python 3.8+
- 出 PNG 需要 Playwright + Chromium（`pip install playwright && playwright install chromium`）；只出 HTML 则无此依赖

## 安装在豆包 / Claude Skills

把整个 `job-hunt-board/` 目录放进 skills 目录即可（豆包：`~/.doubao/agent_mode/workspace/.user_skills/`）。

## 已知坑（详见 `references/pitfalls.md`）

- BOSS 直聘搜索页是前端渲染，抓取必须走浏览器，不能用普通 HTTP 请求
- 薪资数字用 Unicode 私有区字符混淆（`\ue031`–`\ue03a` 对应 `0`–`9`），直接正则取数字会全错
- 列表页 URL 加 `&page=2` 无效，仍然返回第 1 页，所以每个关键词只取首页
- 通勤数据只认实测值，估算出来的分钟数会让你在面试路上崩溃

## License

MIT
