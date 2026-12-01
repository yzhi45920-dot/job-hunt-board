# 新人开工指南

这套东西不预设任何人。你下载下来，它不知道你在哪个城市、住哪、会什么、要多少钱。
所以第一件事不是采集，而是**把简历给出去、把 BOSS 登录上**，再把自己的情况写进 `profile.json`，剩下的事脚本会自动翻译。

## 一、先准备这几样

| 要准备的 | 用来干什么 | 没有会怎样 |
| --- | --- | --- |
| **简历**（Word / PDF / 截图 / 直接贴文字） | 决定哪些技能加分、JD 门槛够不够得着 | 匹配分全是 0，分不出先后 |
| **BOSS 直聘账号**（能扫码登录） | 抓岗位列表、读 JD 正文 | 只拿得到残缺列表，看板退化成招聘 App 的复读机 |
| 目标城市 + 岗位方向 | 拼搜索页、决定关键词 | 不知道搜什么，跑不起来 |
| **住处的经纬度** | 通勤实测的起点 | 所有岗位通勤都是「未实测」，看板判断不了该不该投 |
| 期望薪资下限 | 低于这个数的岗位直接剔除 | 会捞回一堆 3K 的坑位 |

住处坐标不是精确到门牌，小区级就够。用地图工具搜一次自己的小区，拿 `[纬度, 经度]` 两个数就行。

## 二、六步跑通

### 0. 交简历、登录 BOSS

把简历发给助手（任何格式都行），然后在弹出的浏览器窗口里扫码登录 `zhipin.com`。
这两件事只有你本人能做，助手代办不了。做完再往下走。

登录成功的标志很简单：打开搜索结果页，能看到岗位卡片成行出现，就不是登录页了。

### 1. 生成并填写 profile

```bash
python3 scripts/setup.py --template      # 产出 profile.example.json
cp profile.example.json profile.json     # 按自己的情况改
```

至少改这几项：`city`、`city_code`、`direction`、`expect`、`home.coord`、`skills`。
`city_code` 是 BOSS 直聘地址栏里 `city=` 后面那串数字，切到目标城市复制一次即可；成都已内置（`101270100`）。

### 2. 编译成筛选口径

```bash
python3 scripts/setup.py --profile profile.json --out config.json
```

它会做三件事：把画像翻译成 `config.json`、按你的技能和偏好生成加分规则、把「还差什么」直接列出来。
**不要手写 config.json**，口径一律由这一步生成，改了画像重跑一次即可。

如果输出的 `提示` 里说通勤表是空的，正常，继续往下走。

### 3. 采集岗位

按 `city` + `direction` 拼搜索页，逐关键词取首页，合并去重。选择器和薪资字符解码见 [pitfalls.md](pitfalls.md)。
产出 `raw/raw_日期.json`（列表）和 `raw/jd_日期.json`（详情页正文），字段见 SKILL.md。

### 4. 先出一版「待测通勤」看板

```bash
python3 scripts/match.py --raw raw/raw_日期.json --jd raw/jd_日期.json \
  --config config.json --out 台账.csv --allow-unknown-commute
```

`--allow-unknown-commute` 是新手必须带上的开关：没测过的片区不剔除，标成「待测通勤」排在可投后面。
**不带这个参数，通勤表为空的结果就是一张空表**——这是新人最常卡住的地方。

### 5. 测通勤，再出正式版

用地图工具的公交路线规划（`route_plan_v2`，mode=transit），起点填 `profile.json` 里的 `home.coord`，
逐片区拿到真实单程分钟数，写回 `profile.json` 的 `commute`：

```json
"commute": {"华阳": 30, "孵化园": 48, "中和": 55}
```

再跑一次 `setup.py` 重新生成 `config.json`，去掉 `--allow-unknown-commute` 重跑 `match.py`，
最后 `render_board.py` 出 HTML + PNG。

**只写实测值。** 按直线距离估出来的分钟数，只会在面试路上变成迟到。

## 三、跑通了的判定标准

- `setup.py` 输出的 `提示` 里不再有「通勤表是空的」
- `match.py` 的统计里 `待测通勤` 为 0，`可投` 是个非零的、你愿意投的数
- 看板里随手点两张卡，能跳到 BOSS 原帖
- 看板里有「按这个顺序投」的结论，而不只是数据堆

## 四、卡点排查

| 现象 | 原因 | 怎么办 |
| --- | --- | --- |
| 看板是空的 | 通勤表为空且没加 `--allow-unknown-commute` | 加参数先出待测版，或先测通勤 |
| 所有岗位匹配分都是 0 | `skills` / `boosts` 都是空的 | 填上自己会的工具和想加权的方向，重跑 setup |
| `setup.py` 报缺 city_code | 内置表里没有这个城市 | 去 BOSS 切到该城市，复制地址栏 `city=` 的数字 |
| 采集只有「加载中」 | BOSS 是前端渲染，普通 HTTP 抓不到 | 必须用能操作浏览器的 agent |
| 采集被拦登录 | 没有登录态 | 把屏幕交给用户登录，登录后重新观察页面，不要复用旧元素引用 |
| 出不了 PNG 只有 HTML | 没装 playwright + Chromium | `pip install playwright && playwright install chromium`；只发 HTML 也能用 |
| 中文变方框 | 缺 CJK 字体 | 装 Noto Sans CJK 或任意中文字体 |

## 五、这套东西的边界

- **只支持 BOSS 直聘**。换平台（猎聘、前程无忧、拉勾）需要重写选择器和翻页逻辑，`pitfalls.md` 里的坐标不通用。
- **每个关键词只取第一页**。BOSS 的 `&page=2` 不生效，翻页要另想办法。
- **判断靠读 JD**。没有 JD 正文，就只能按标题和标签筛，和招聘 App 的复读机没区别。
- **通勤必须人工确认一次**。地图工具的公交方案有时会给出绕路方案，明显不合理的要换个出发时间再查一次。
