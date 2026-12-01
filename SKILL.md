---
name: job-hunt-board
display_name: "求职岗位看板"
description: 把招聘平台（如 BOSS 直聘）的岗位搜索结果，筛成一张能直接做决定的卡片看板：哪些能投、通勤多久、给多少钱、要什么条件、点一下就跳原帖。当用户提到找工作、投简历、岗位筛选、岗位台账、岗位监控、抓招聘网站岗位、通勤可不可行、这岗位值不值得投、把岗位做成图表或看板或网页时使用；也用于为某城市某岗位方向建立每日自动更新的监控任务。
---

# 求职岗位看板

## 交付物

一次完整执行产出三样，缺一样算没做完：

1. `jobs.json` — 结构化岗位数据，渲染脚本的唯一输入
2. `看板.html` — 卡片式看板，每张卡链到原招聘页，双击可离线打开
3. `看板.png` — 同一版式的图片，便于发微信或贴群

## 工作流

### 第 0 步 先让用户交简历、登录 BOSS（首次调用就从这里开始）

**不要先问城市，不要先去开浏览器。** 第一句就把这两件事讲清楚，然后等他：

1. **要简历** —— Word / PDF / 截图 / 直接贴文字都行。用来看他会什么、能投哪一档、读 JD 时门槛够不够。
2. **让他登录 BOSS 直聘** —— 扫码只能他本人做；没登录态拿不到完整列表，更读不到 JD 正文。

可直接发送的话术、以及"没简历 / 简历是图 / 说他已登录 / 登录掉线 / 拒绝登录"的处理分支见
[references/kickoff.md](references/kickoff.md)。登录后必须重新观察页面再取元素，不要复用登录前的引用。

两件事齐了，再补画像剩下的信息（缺了就问，不要替他假设"大概住市中心""应该会剪映"）：

1. 目标城市 + 岗位方向（1-3 个关键词）
2. 期望薪资区间 + 薪资下限（低于多少不投）
3. **住处**——具体到小区，并让他提供经纬度；这是通勤实测的起点，没有它就判断不了通勤
4. 能接受的最远单程通勤（分钟）
5. 会什么工具、做过什么项目（决定哪些技能加分）

拿到画像后编译成筛选口径，**不要手写 config.json**：

```bash
python3 scripts/setup.py --template                                # 首次：生成模板
python3 scripts/setup.py --profile profile.json --out config.json  # 编译口径 + 列出还缺什么
```

`setup.py` 会把画像翻译成关键词、薪资下限、通勤分档阈值、加分规则，并在输出的 `提示` 里说明还差什么（通常是"通勤表是空的"）。
口径变了改 `profile.json` 重跑，不要改脚本。

完整的上手流程与卡点排查见 [references/onboarding.md](references/onboarding.md)。

### 第 1 步 采集列表

按目标城市和岗位方向拼接搜索页，逐关键词取首页，合并去重。BOSS 直聘的地址模板、选择器、薪资字符解码方式、翻页失效等细节见 [references/pitfalls.md](references/pitfalls.md)，不要凭记忆写选择器。

遇到未登录拦截时，用 `interaction_request_action`（browserControl）把屏幕交给用户登录，登录后 `resync` 再重新观察页面，不要复用旧 ref。

### 第 2 步 读 JD，写"这岗位实际做什么"

对每条候选打开详情页读正文，用不超过 40 字写清：服务谁、剪什么、一天产出多少、怎么结算。

这一步不做，看板就退化成招聘 App 的复读机。必须识别的包装话术见 pitfalls 的"岗位性质陷阱"。凡判断为销售、数据标注、拉注册、纯刷量的，直接剔除并记下原因。

### 第 3 步 打分筛选

```bash
python3 scripts/match.py --raw raw/raw_YYYYMMDD.json --jd raw/jd_YYYYMMDD.json \
  --config config.json --out jobs_YYYYMMDD.csv
```

脚本负责薪资解码与区间解析、硬门槛剔除、关键词命中、匹配分（0-6）、通勤分档、跨天去重、追加写表。筛选口径读 `--config` 指向的配置；口径变了改配置，不要改脚本。

**通勤还没测完时加 `--allow-unknown-commute`**：未实测片区的岗位不剔除，状态记「待测通勤」，排在可投后面。
第一次给用户出结果时一定要带这个开关，否则通勤表为空 = 空看板，用户会以为工具坏了。

### 第 4 步 通勤实测

用地图工具的公交路线规划（`route_plan_v2`，mode=transit），起点固定用住处坐标，逐片区取真实耗时。

铁律：**只写实测值**。没实测的片区要么去查，要么标"未实测"，禁止按直线距离估算分钟数。测过的片区写回 `profile.json` 的 `commute`，重跑 `setup.py` 自动带进 config，下次直接复用。

### 第 5 步 出看板

```bash
python3 scripts/render_board.py --data jobs.json --out ./看板 --png
```

排版规则由脚本保证，不要手改 HTML：

- 一岗一卡，按通勤升序、同通勤按匹配分降序
- 卡面顺序：通勤徽章 → 岗位名 → 公司 → 薪资条 → 经验学历 → 需求一句 → 状态与原帖链接
- 薪资条与"期望区间"同一把尺子，一眼看出是否落在期望带
- 匹配分用 6 个点表示，不写数字
- 可直接投的前 7 个标顺位，并给一张"按这个顺序投"的结论卡
- 整张卡可点击，`target="_blank"`，不覆盖当前页

`jobs.json` 字段定义见 [assets/example_jobs.json](assets/example_jobs.json)，照着填。

## 每日更新

用户要"每天盯着"时，建定时任务而不是手动跑：任务里写清城市、关键词、薪资下限、只监控哪些岗位方向、输出路径、看板覆盖规则，以及"新岗位必须先读 JD 再进看板"。任务写法见 `doubao-cron-scheduler` 技能，不要自创字段。

## 交付前自查

- [ ] 开跑前已经要到简历、并确认用户已登录 BOSS（不是"他说登录了"就算，要看到岗位卡片）
- [ ] 跑之前有 `profile.json`，`config.json` 由 `setup.py` 生成而不是手写
- [ ] 每条岗位都有 `href`，随手点两张确认能打开
- [ ] 通勤数字都能对应到一次真实查询
- [ ] 被剔除的岗位有原因记录，数量对得上
- [ ] 看板里有"按这个顺序投"的结论，而不只是数据堆
- [ ] HTML 与 PNG 同版，文件名不带日期后缀（每日覆盖）

## 参考文件

- [references/kickoff.md](references/kickoff.md) — 首轮话术：先要简历、再让用户登录 BOSS，含各种应对分支
- [references/onboarding.md](references/onboarding.md) — 新人上手：要准备什么、六步跑通、卡点排查
- [references/pitfalls.md](references/pitfalls.md) — 采集与判断的踩坑清单
- [references/config.md](references/config.md) — 筛选口径字段说明 + 通勤实测表模板
- [assets/example_jobs.json](assets/example_jobs.json) — `jobs.json` 完整示例
- [assets/profile.example.json](assets/profile.example.json) — 用户画像模板（`setup.py --template` 生成）
- `scripts/match.py` — 解码、筛选、打分、去重
- `scripts/render_board.py` — 渲染 HTML/PNG 看板
