# CONTEXT.md — 项目交接文档（2026-11-04 全量工程优化后）

> 用途：把项目的全部上下文压缩在一页里。继续开发时，把本文档 + README.md + OPTIMIZATION_NOTES.md 一起交给 AI 或自己阅读即可无缝接上。
> 本版覆盖：从"项目是什么"到"两轮全量工程优化的全部结论与验收数据"。
> 更新日期：2026-11-04（北京时间晚间；已在 `F:\量化\nba-quant-20261103` 完成合并与本地复核，见第 10 节）

---

## 0. 项目是什么

**个人研究用** NBA 赛前量化分析工具（注意边界）：

- 定位：个人研究 + 决策辅助 + 纸面跟踪。**不做**自动下注、不接资金、不承诺盈利（合规：大陆体育投注违法，工具只做数据分析）
- 用户三个决策（已确认）：个人研究 / 先做赛前 / 免费数据源起步 / 后续要能在安卓端用
- 数据源：ESPN 免费接口（scoreboard + summary）、SBR 历史收盘线、The Odds API、HoopsAPI、好体育亚盘
- 技术栈：Python 3.12 + FastAPI + SQLite + 原生 HTML/JS PWA（无构建步骤）
- 本机工作副本（打包来源）：`D:\YYMODEL\nba-quant`（从 GitHub zip 解压，无 `.git`）
- **当前活跃工作副本**：`F:\量化\nba-quant-20261103`（有 `.git` 与 `origin`，`.venv` 已就绪，可直接 commit/push；`data/nba.db` 现在由 `data` 分支承载）

---

## 1. 环境（本机）

- Python 3.12.10（全局安装，依赖已装：fastapi 0.162.0、numpy 2.5.4、httpx、pytest、python-dotenv）
- **本机（F:）有 git**：`origin` = `https://github.com/gem08166/nba-quant.git`；网络走 TUN 代理时推送不稳，失败就先 `git pull --rebase origin main` 再重推（**不要**用 `-X ours`，会静默丢本地提交）
- 依赖装法：`python -m pip install -e ".[dev]"`（注意：早前装过 Temp 目录里的旧副本，已重装为工作副本 editable；**跑脚本时务必 `cd D:\YYMODEL\nba-quant`**，否则 `import app` 会解析到错误路径）
- `scripts/inspect.py` 会遮蔽标准库 `inspect`——任何需要 import numpy 的临时脚本请放在仓库根目录跑
- 磁盘 D 盘剩余约 22GB

---

## 2. 当前状态

| 项 | 状态 |
|---|---|
| 数据库 | `data/nba.db`：1427 场（2025-26 全季 1239 + 2026-27 季前 67 + 常规赛 121），8538 条盘口快照，1409 场已完赛，224 条预测，19 个模型 |
| 模型 | 球队模型 n=1338，sigma=(15.20, 19.14)；**新增跨季季前赛锚定**（默认 0.5） |
| 盘口数据 | 实时管线（非 sbr-*）：15 场 / 449 行 / 20 个快照时点 / 12 家书源（刚起步 2 天）；SBR 收盘回填：194 场 × 8 书源（**单时点，无法做线移动检验**） |
| PBP | 107 场 play-by-play（54231 行），players 468、starters 1070 |
| RAPM | 18 个模型，v1 |
| 纸面注单 | **0 条**（演示单 id=1 已在本机删除并备份，避免 ROI +106% 假头条污染收益页） |
| 测试 | **46 passed**（本轮 +8） |
| 数据库托管 | `data/nba.db` 已移出 main，改由独立 `data` 分支（单 commit 快照）承载；本机已 seed |

---

## 3. 核心结论（这是本项目最有价值的部分，别推翻）

### 3.1 模型有预测力，但相对市场无增量信息

| 检验 | 结果 |
|---|---|
| walk-forward 回测（841 场） | 分差 MAE **11.92** / 总分 MAE **15.31** / Brier **0.2035** / 方向 69.4% / ATS 47.6% (n=105) / O-U 50.5% (n=107) |
| 冻结 holdout（943 训 → 395 考） | 分差 MAE **12.13**（常数基线 14.46）/ 总分 **15.57**（基线 16.39）/ Brier **0.1916** / ECE 0.077 / 方向 70.9% |
| 收盘线基准（177 场） | 分差 MAE **9.89** / 总分 MAE **14.99** |
| 模型 vs 收盘线（498 注） | 平均 edge **+6.07%**（t=28.8），但收盘价下注 ROI **−11.32%**，命中 **43.15%** |
| 控制收盘线回归 | 分差 β=**−0.013**（t=−0.04）；总分 β=**−0.507**（t=−1.63） |
| Brier 对比 | 模型 0.2084 vs 市场 0.1844 |
| 最大 edge 分位 | ROI **−27.7%** / 命中 32.8%（胜负最大分位 −42.8% / 19.0%） |

**结论**：模型优于"无脑预测 0 分"（MAE 11.24 vs 12.85），但这些信息已被收盘线定价；控制收盘线后 β≈0 → **模型没有可检测的增量信息**。

### 3.2 三条独立证据指向同一结论（"信号是乐观偏差"）

1. **β≈0**：控制收盘线后模型系数不显著
2. **线移动反向**（`scripts/linemove_analysis.py`）：61 条信号中 36 条有线移动，顺线比例仅 **30.6%**（z=**−2.33**）——模型看好的那侧，市场随后**显著反向**移动
3. **blend 扫描**（`scripts/blend_sweep.py`）：blend=0（纯市场线选边）ROI **+3.14%**；blend≥0.15 全为负（−5.3%~−9.5%）；平均 edge 随 blend 单调上升（+0.4%→+10.2%）——**模型权重伤害选边**

→ **信号定位为「模型 vs 市场分歧观察」，不构成下注依据。** 项目自己的 `research.js` 基准对照卡已诚实写明。

### 3.3 "照信号下注"方向的闸门体系（已建好，等数据）

| 层 | 实现 | 状态 |
|---|---|---|
| 第 0 层：线移动验收 | `scripts/linemove_analysis.py` / `app.cli linemove` / 研究页 gate-card | **首验未通过**（z=−2.33） |
| 第 2 层：bettable 闸门 | `signal`（模型算出 EV）与 `bettable`（价格真实可拿）分离：软书价降级、共识<3 家降级、同场让分/ML 互斥 | 已上线；今日 7 信号 → 1 条 bettable |
| 第 2 层：sharp 锚定 | `NBAQ_SHARP_ANCHOR=1` 用 Pinnacle 类 sharp 书去水值当 fair | 已实现，默认关（实时源暂无 sharp 书） |
| 第 3 层：组合保护 | 同场互斥 `NBAQ_MUTUAL_EXCLUSIVE=1` | 已上线 |

---

## 4. 本轮（两轮）全量工程优化的交付清单

### 第一轮：工程正确性
- **P0-1 Pages 部署慢一个 run**：deploy job 原来重新 checkout 触发 SHA → 永远发布上一轮数据。现在 refresh job 上传 artifact，deploy 只发布同一 run 产物。
- **P0-2 共识退化成单书**：① workflow 里第二书源移到 predict 之前 ② `odds_snapshots.last_seen_at`（报价未变也刷新，修复"稳定线被误判超龄"）③ `NBAQ_MIN_FRESH_BOOKS=3` 新鲜书源不足时回退全量共识并标 stale（旧逻辑有 1 家新鲜就丢掉其余 11 家）。
- **P1-1 PWA sw.js 404**：`export_static.py` 现在把 `sw.js` 复制到站点根目录。
- **P1-2 演示注单**：已删（DB 备份在临时目录）。
- **P1-3 CI 跑 pytest**。
- **P2-1 SQLite 移出 Git**：DB 走独立 `data` 分支（Actions restore + force-push 单 commit 快照），主仓只留 `site/` 和抓取状态。
- **P2-2 CLV 加线移动**：`bets.clv_line`（分，正=拿到更好的线），收益页新增统计卡/列。
- **P2-3 整数盘口走盘感知**：`cover_prob/over_prob` 改为 `P(win)+0.5·P(push)`；`model_clv_history` 改用共享概率函数（spread ROI −7.02%→−5.88%，是口径修正不是数据变化）。
- **P2-4** README 重写 + MIT LICENSE。

### 第二轮：可下注闸门 + 验证体系
- `scripts/linemove_analysis.py`（线移动验收）+ `tests/test_linemove.py`
- `bettable` 闸门（`app/config.py`/`app/jobs/predict.py`/`app/web/app.js`）+ `tests/test_bettable.py`
- `scripts/holdout_eval.py`（冻结 holdout 70/30）+ `app.cli holdout` + `tests/test_holdout.py`
- `scripts/blend_sweep.py`（blend 扫描固化）+ `tests/test_blend_sweep.py`
- 跨季 regime 修正（季前赛锚定）+ `tests/test_season_carry.py`
- 前端：看板"可下注/可下注最佳 EV"统计卡、"可下/仅观察"pill；研究页 gate-card 面板（线移动 + holdout vs walk-forward vs 基线）

---

## 5. 关键设计决策与踩坑记录

### 5.1 切分必须按时间，严禁随机
随机 70/30 会让测试期比赛通过 Elo/球队强度泄漏进训练集。holdout 与 blend_sweep 都按时间切（同日比赛不拆）。

### 5.2 walk-forward vs 冻结 holdout 的分工
- walk-forward（每月重拟合，841 场全用）：模拟真实生产使用，统计功效高，但超参（σ 下限/MARKET_BLEND/regime 修正）是看着全部数据定的
- 冻结 holdout（943→395）：模型参数/σ/Elo 终值全在 cutoff 前生成，量化超参过拟合
- 结论：两者接近（11.92 vs 12.13）→ **无超参过拟合**

### 5.3 跨季 regime 修正：失败方案也要记录
- 第一版"上赛季尾月残差外推"**验收失败**：2026-10 开局 16 场 MAE 13.68→14.25、|bias| 5.36→7.65（方向反：上赛季末得分上行但新赛季低开）→ 废弃
- 替代"本赛季季前赛锚定"（季前赛被训练集排除，但无泄漏且直接测量新赛季环境）：MAE 13.68→**13.39**、|bias| 5.36→**4.19** ✅
- 教训：holdout 场景（as_of 在赛季中）**根本触发不到**跨季分支，必须用生产路径（逐日重训）重放才测得出来
- 局限：只在赛季开局 ~1 周有意义（之后逐日重训自愈），样本仅 16 场 1 个赛季，明年开季需复核

### 5.4 定价层细节（都来自实际踩坑）
- 书源别名归一化（Draft Kings/DraftKings 曾被当两家）
- 离群书源剔除（hao-tiyu ML 反向案例）
- 陈旧最优价降级（1xbet 12h 未更新的 4.01 会虚造 edge → 用共识公允反推"可成交价上限"）
- 单边报价不出 edge（不按 50/50 造假信号）
- ML EV 用共识中位价（最优价仅展示）
- EV 用同一 `ev_price` 算（不做价差假设）

### 5.5 `_next_season_label` 的坑
写错过成 `start+1`/`start+2` → 产出 "2026-26" 这种不存在标签 → 跨季分支静默失效。正确：`f"{start+1}-{str((start+2)%100).zfill(2)}"`。已有测试锁定。

---

## 6. 常用命令

```powershell
cd D:\YYMODEL\nba-quant
python -m pytest -q                                    # 46 passed
python -m app.cli status
python -m app.cli predict --date 2026-11-04
python -m app.cli backtest --test-start 2026-01-01     # walk-forward
python -m app.cli holdout --split 0.7                  # 冻结 holdout
python -m scripts.blend_sweep                          # blend 扫描
python -m scripts.linemove_analysis                    # 线移动验收
python -m scripts.model_clv_history --start 2025-10-21 # 收盘线基准
python -m scripts.export_static --out site             # 导出静态站
```

---

## 7. 待办与下一步（按优先级）

1. ~~【用户操作】git 提交推送~~ **已完成（2026-11-04 晚，本机 F:）**：`data` 分支已 seed，main 已切换到"db 不进主仓"策略。
2. **复核线移动闸门**：实时快照积累 2-4 周后重跑 `app.cli linemove`。若 z 仍 <0 → "照信号下注"方向正式关闭，资源转球员盘（props niche）。**本机复跑（63 信号 / 35 有移动）：顺线 31.4%，z=−2.2，仍未通过。**
3. **评估加固**：7 家 SBR 共识收盘线（现在用单家 sbr-fanduel）、bootstrap CI、回测复用生产 `build_market`。
4. **sharp 书源接入**：`NBAQ_SHARP_ANCHOR` 需要 Pinnacle 进入实时管线（HoopsAPI 侧）。
5. **球员盘（props）**：PBP 107 场 + 阵容重建 + RAPM 已有，是最可能有真实 edge 的 niche（props 市场效率低于主盘）。
6. **明年 10 月**：复核跨季修正（见 5.3）。

---

## 8. 边界与免责

- 仅个人数据分析/建模/回测研究，不提供下注执行、资金通道或收益承诺
- 大陆体育投注违法；执行层面只适用于合规辖区
- 数据源脆弱：SBR 网页抓取、好体育逆向 checksum 多镜像；存在 ToS 风险
- 时区近似：`dates.py` 固定 UTC−5，夏令时期间有 1 小时偏移（影响很小，注释已承认）

---

## 9. 文件索引

```
app/
  config.py            # 阈值与开关（EDGE 5%、MIN_FRESH_BOOKS、BETTABLE_*、SHARP_ANCHOR、SEASON_CARRY）
  db.py                # schema + 迁移（last_seen_at / clv_line）
  api.py               # REST（含 /api/linemove、/api/holdout）
  jobs/
    predict.py         # 共识/定价/bettable 闸门/同场互斥
    settle.py          # 结算 + 价格 CLV + 线移动 CLV
    signal_backtest.py # 信号级回测
    backtest.py        # walk-forward
  models/ratings.py    # 分差/总分模型 + regime 修正 + 跨季季前赛锚定
  pricing/devig.py     # 去水 + 走盘感知概率
  i18n.py              # 球员英文名 → 中文名（查 data/player_zh.json）
  web/                 # PWA 前端（app.js/bets.js/research.js/static.js/live.js/localbets.js）
scripts/
  export_static.py     # 静态站导出（含根级 sw.js）
  holdout_eval.py      # 冻结 holdout
  blend_sweep.py       # MARKET_BLEND 扫描
  linemove_analysis.py # 信号→线移动验收
  build_player_zh.py   # 抓虎扑名单生成中文名映射（data/player_zh.json）
  model_clv_history.py # 模型 vs 收盘线
data/                  # nba.db（现已不进主仓）+ 各报告 JSON
site/                  # 静态站产物（进主仓）
tests/                 # 46 个测试
OPTIMIZATION_NOTES.md  # 两轮优化详解 + git 操作步骤
README.md              # 用户文档（含第 0 节验证结论）
```


---

## 10. 2026-11-04 晚间：合并「新版本」包到本机工作副本

**来源**：`F:\量化\新\nba-quant-20261104-1807.zip`（另一台机器 `D:\YYMODEL\nba-quant` 在基线 `e9fd412` 上做的两轮工程优化，含第 3 轮审查修复）。

### 10.1 合并结论

- 该包对代码是**严格超集**：本机在 `6387939` 的三连修（跨市场闸门 / 共识中位价 EV / 分歧风险分级）都在包内，包额外带：`last_seen_at` 新鲜度、`MIN_FRESH_BOOKS=3`、sharp 锚定、bettable 闸门、同场互斥、走盘感知概率、CLV 线移动、holdout/blend/linemove 三件验收仪器、跨季季前赛锚定。
- 合并方式：代码/测试/脚本整体采用包内版本；`data/nba.db` 保留本机（含 SBR 194 场回填 + 最新盘口）；报告 JSON 全部用本机 DB 重算（不复制对方产物）；`site/` 重新导出。
- 合并时补的两个小修：
  1. `bettable` 增加前置条件（必须 `signal` 且未被 `gated`）——包内旧逻辑会把被分歧闸门拦下的 ML 也标成"可下注"；
  2. `divergence_risk` 写入 prediction details 并在 `/api/games` 暴露（前端此前自己重算）。
  3. **静态站「记一笔」恢复**：原先 `body.static-mode [data-bet]` 直接 `display:none`，Pages 上无法记录纸面注单。现改为浏览器 localStorage（`app/web/localbets.js`，key `nbaq:bets:v1`），收益页本地结算（让分/大小分/胜负，含走盘），并标注「本机浏览器记录 · 不同步」；盘口/伤停的手工修改仍保持只读。
- `app/web/sw.js` 缓存版本 `nbaq-v13` → **`nbaq-v14`**（research/app/bets 均有改动，不升版本会让已装 PWA 继续吃旧缓存）。

### 10.2 数据库托管方式变更（重要）

- `data/nba.db` 不再进 main：`.gitignore` 改为 `data/*`（仅放行 `odds_api_state.json` / `hoops_state.json` / `backup/`）。
- 已在本机 seed `data` 分支（孤儿单 commit，仅 `nba.db`）：`git fetch origin data && git show origin/data:nba.db > data/nba.db`。
- Actions 每次 run 从 `data` 分支 restore、跑完 `wal_checkpoint` 后 force-push 回去，主仓只提交 `site/` 与抓取状态。
- **本机以后同步 DB**：`git fetch origin data` 后 `git show origin/data:nba.db > data/nba.db`（本地改了 DB 也不要 `git add data/nba.db`，它已被忽略）。

### 10.3 本机复核数据（2026-11-04 20:1x，14 场 slate）

| 项 | 结果 |
|---|---|
| `pytest -q` | **46 passed** |
| walk-forward（test-start 2026-01-01） | 分差 MAE 11.9x / 总分 MAE **15.30** / RMSE 19.14 / bias +0.70 |
| 冻结 holdout（70/30，395 场考试） | 分差 12.133 / 总分 15.567 / Brier 0.1916 / ECE 0.0774 |
| blend 扫描（98 注） | blend=0 → ROI **+3.14%**；blend=0.55 → **−9.51%**（模型权重仍伤害选边） |
| 收盘线报告（498 注） | ROI **−10.94%**（ML −15.28 / spread −5.88 / total −11.61），hit 43.35% |
| 线移动（63 信号） | 顺线 **31.4%**（z=−2.2）→ 未通过 |
| 今日信号 | 7 条 signal / **1 条 bettable**（CLE ML +4.8%）；MIN@HOU ML +26.8% 因 1xbet 软书被降级观察 |
| 收益页 | 演示单已删，`0 结算 · ROI —` |

### 10.4 下一步（合并后）
0. **投注助手 P0（2026-11-04 晚已完成）**：①收盘窗口 10→120 分钟（`CLOSING_WINDOW_MIN`）；②新增 `odds-refresh.yml` 每 30 分钟轻量 tick（`watch --once`：抓盘口/收盘/结算/预测/推送，**不提交 main**，只 force-push data 分支 + 部署 Pages）；③ntfy 推送接通（标题 UTF-8 字节修复 ascii 报错），本机 topic 在 `.env`，CI 走 repo secret `NBAQ_NTFY_TOPIC`（待用户在 Settings→Secrets 添加，同时加 `NBAQ_ODDS_API_KEY`、`HOOPS_API_KEY`——此前 CI 里这两个源一直没 key，多书共识只靠 hao-tiyu）；④本机 `app.cli watch` 常驻（会话内）。
1. 推送本机改动并等 Actions 用 `data` 分支跑通一轮（重点看 restore 是否成功、`site/data/static.json` 的 `generated_at` 是否等于本 run）。
2. 线移动检验需继续积累实时快照（当前 63 信号 / 35 有移动），2-4 周后复跑。
### 10.6 手机 APK（Capacitor，2026-11-05 进行中）

- 结论先行：APK 里用 **CapacitorHttp**（原生网络）绕过 CORS → 手机可直连坚果云 WebDAV，"手机做数据采集"和"独立运行"都成立；TWA/PWABuilder 套壳则不行（仍是浏览器内核）。
- 架构：APK = 打包的静态站（`site/`）+ 原生网络桥。数据优先级：坚果云 `nbaq/static.json`（CI 每 30 分钟推）→ `github.io` 兜底；注单本地存 + 坚果云双向同步（`localbets.js::lbDavSync`，hash 去重）；设置（坚果云账号/应用密码/Odds API key）只存手机。
- 阶段 2/3 采集：`collector.js` 把 ESPN scoreboard 的 odds 转成 The Odds API events 形状（价格换十进制），可选并入 Odds API 数据，推 `nbaq/snapshots/inbox/snap-*.json`；PC `betssync.run()` 拉取 → `theodds.ingest_events`（从 store_odds_api 重构出的共享入口）→ 入库 → MOVE done。
- CI：`odds-refresh.yml` 在 export 后跑 `bets-sync --push-static`（推 static.json 到坚果云），secrets 加了 `NBAQ_WEBDAV_USER/PASS`。
- 构建：`mobile/build.ps1`（npm install → 拷 www → cap add/sync → gradlew assembleDebug）→ `mobile/nbaq-debug.apk`。环境：Node 26 + Temurin JDK 17（winget 装好）+ 已有 Android SDK（`%LOCALAPPDATA%\Android\Sdk`）。
3. 收盘线基准下一步从单家 `sbr-fanduel` 改成 8 家共识（`backfill_closing` 已回填 8 书源，报告侧尚未用共识）。

### 10.5 台账坚果云同步（2026-11-05）

- **实测结论：坚果云 WebDAV 无 CORS 头**，浏览器（手机 PWA）直连必挂——同步只能在 PC 服务端做。
- 架构：PC `watch` 每 5 分钟跑 `betssync.run()`（`app/jobs/betssync.py` + `app/jobs/webdav.py`）：
  1. 拉 `nbaq/inbox/*.json`（手机「导出台账」→ 坚果云 app 上传）→ 按 `ref` 去重合并进 bets 表 → MOVE 到 `inbox/done/`；
  2. 拉 `nbaq/bets.json`（云端全量，可能来自另一台 PC）合并；
  3. 推送本地全量台账回 `nbaq/bets.json`（内容 hash 没变就跳过，省坚果云请求配额）。
- `bets` 表新增 `ref` 列（唯一索引）：静态端 = 注单字符串 id（`local-...`），服务端 = `srv-<id>`，云端无 ref 时用 `gen-<md5>` 兜底。
- 手机 PWA 收益页新增「导出台账 / 导入台账」（文件中转，走坚果云 app）。
- 配置：`.env` 里 `NBAQ_WEBDAV_USER`（注册邮箱）+ `NBAQ_WEBDAV_PASS`（坚果云网页 → 账户信息 → 安全选项 → 添加**应用密码**，不要用登录密码）。留空 = 不同步。手动跑：`python -m app.cli bets-sync`。

### 10.7 2026-11-05 本机环境重建与全面复核（D: 工作副本）

- `.venv` 从另一台机器带来的 uv trampoline 在本机无法启动（`uv trampoline failed to spawn Python child process / os error 2`）→ 重命名为 `.venv.old`，用系统 Python 3.12.10 重建，`pip install -e ".[dev]"`。
- 复核结果：`pytest -q` **55 passed**；`app.cli status`（19.9MB DB：1427 场 / 11170 条盘口 / 2212 条预测 / 30 个模型）；`export_static` 正常；`uvicorn` 起服务后 `/api/health`、`/api/games`、`/api/linemove`、`/api/holdout`、`/api/live`、`/api/model-clv`、`/`、`/static/*`、`/sw.js` 全部 200；浏览器实测看板/收益/研究/赛时四页正常，赛时页 9 场进行中。
- 复核中修复 3 个问题：
  1. `nbaq --help` 崩溃：`holdout` 的 help 字符串含未转义 `%`（argparse 会做 %-格式化）→ 改为 "first N percent"。
  2. API 模式研究页「walk-forward（对照）」永远显示 "—"：该行只读 `window.STATIC_PAYLOAD`（静态模式才有）→ 缺省时改为 `await api("/api/backtest")`。
  3. `export_static` 默认日期用 `date('now')`（UTC）：北京时间早上 8 点后 UTC 跨日，会把还在进行的今天 slate 跳过去 → 改用 `current_slate_date()`（UTC-5），无比赛时回退到该日。
- 同步：`export_static --out site` 后把 `site/` robocopy 到 `mobile/www`（与 `build.ps1` 的步骤一致），保持 APK 源与站点一致。
- 本机限制：无 git（PATH 里没有可执行文件）、无 Android SDK / JDK21 / Node → 不能在本机构建或安装 APK；已有 APK 4.08MB，需在有 SDK 的机器重建或在手机上直接安装。
- 数据库：本机 `data/nba.db` 19.9MB（比另一台 8.9MB 新），保留本机不动；主仓仍不跟踪 DB。

### 10.8 2026-11-05 实时注单台账（收益页）

- **数据链路**：`watch --once`（本地 5 分钟 / CI 每 30 分钟）每轮 ingest 实时比分（`games.live_home_score/live_away_score`）→ `settle` 完赛自动结算 → 收益页读取。
- **API**：`/api/bets/analysis` 的每条注单新增 `game_status`、`live_home_score`、`live_away_score`、`final_home_score`、`final_away_score`；静态导出的 `bets.json/static.json` 同字段。
- **前端**：未结算注单显示「目前赢盘/输盘/贴盘 / 目前领先/落后」（API 与静态模式同口径）；收益页可见时每 **30 秒**静默刷新，切回浏览器标签立即刷新。测试：`tests/test_bets_live.py`（2 例）。
- **延迟**：本地 watch ≈ 5 分钟；云端 CI cron ≈ 30 分钟（GitHub cron 可能再晚几分钟）；完赛到结算最多一个 tick。手机端需重建 APK 才能带上新的 bets.js（静态数据本身已同步到 `mobile/www`）。

### 10.9 2026-11-05 watch 常驻（15 分钟间隔）

- 配置：`.env` 增加 `NBAQ_WATCH_INTERVAL=900`（15 分钟）；`CLOSING_WINDOW_MIN=120`（开赛前 2 小时持续抓收盘价）。
- 每轮（15 分钟）：ESPN 比分/盘口/伤停 → 收盘价捕获 → 完赛结算+CLV+ntfy → 预测重算 → 导出静态站+坚果云推送 → 新信号推送。
- 每日 slate 切换时额外：重训模型、DB 备份、好体育、The Odds API（20h 门）、Hoops（24h 10 次预算）、PBP+RAPM。
- 常驻方式：任务计划程序需要管理员权限（本机被拒），改用**启动文件夹 + 隐藏启动脚本**（无需管理员）：
  - `scripts/watch-ctl.ps1`：start / stop / status / restart（内含单实例检查）。
  - `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\nbaq-watch.vbs`：登录时隐藏启动。
- 修复：`pythonw` 下 `sys.stdout` 为 `None` 会让 `Tee` 崩溃（隐藏常驻必踩）→ `Tee.write/flush` 判空；`sys.stderr` 也重定向到日志，traceback 可落盘。测试：`tests/test_watch_tee.py`（2 例）。
- 运维命令：
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts\watch-ctl.ps1 status
  powershell -ExecutionPolicy Bypass -File scripts\watch-ctl.ps1 start
  powershell -ExecutionPolicy Bypass -File scripts\watch-ctl.ps1 stop
  ```
- 实测一轮：ingest 14 场 / 74 伤停 → backup → hao +2 → odds-api 跳过（12.1h<20h）→ hoops 429 退避 → RAPM 3370 stints → closing 3 场 → betssync static_pushed=True。
- 成本：96 轮/天；predictions 约 1344 条/天（~5MB/天，约 150MB/月）；坚果云 static.json 约 23MB/天。若 DB 增长过快，下一步加预测节流或按周归档 predictions。

### 10.10 2026-11-05 注单台账 → 比赛实时板块 跳转

- 收益页台账里的比赛名改为可点击链接（`.linklike`）：点击后：
  - 注单比赛进行中/中场 → 切到「赛时」页，等待实时卡片渲染后滚动到该场并高亮 1.8 秒；
  - 未开赛/已完赛 → 切到「赛前看板」、自动切到该比赛日，滚动并高亮该场。
- 实现：`app/web/app.js` 新增 `focusGameCard` / `window.jumpToGame`（轮询等待数据渲染，最多约 18s）；`live.js` 卡片加 `data-game`；`bets.js` 台账比赛名加 `data-goto-*` 与委托点击；`styles.css` 加 `.linklike` / `.card.flash`。
- 兜底：静态模式（手机）赛时页的 ESPN 直连只返回部分场次时，自动回退到赛前看板定位该场；都找不到才提示。
- 实测：API 模式点击 CLE@OKC 注单 → 赛时页 17s 后定位并高亮（`/api/live` 拉 ESPN 约 15s）；静态模式 → 赛时页未命中后回退看板，13.5s 定位成功。
- 已知体验点：首次点进行中注单需等 `/api/live`（约 15s）才有卡片；若之前已打开过赛时页则是秒级。

### 10.11 2026-11-05 可下注大小分显示盘口 + 赛时每节得分

- **大小分盘口**：此前「可下注」面板/信号徽章/弹窗只给让分显示线，大小分只有方向没有分值。现在三处统一显示 `大小分 · 小分 233.5 @ 1.95`（`fmtTotal(edge.line)`）。顺带修了一个符号 bug：away 让分被二次取负（`edge.line` 本身已是该侧线，之前显示成相反数）。
  - 文件：`app/web/app.js`（`edgeText` / `renderBettablePanel` / 弹窗边缘表）。
- **赛时每节得分**：
  - 后端 `app/jobs/live.py`：`_parse_event` 解析 ESPN `linescores` → `home_linescores` / `away_linescores`（Q1..Q4/OT，缺失为 null）。
  - 静态模式 `app/web/static.js`：`jsParseEvent` 同步解析（`jsLinescores`）。
  - 前端 `app/web/live.js`：新增 `quarterScores()`，赛时/完赛卡片在比分下方显示 `Q1 29:21 Q2 27:21 Q3 35:33 Q4 16:27 合计 107:102`（客:主）。
  - 样式 `styles.css`：`.qs-row/.qs-col`（横向滚动、合计列绿色描边）。
- 实测：`/api/live` 返回 `home_linescores=[21,21,33,27]`；页面赛时卡显示 `Q1 29:21 … 合计 107:102`；可下注面板显示 `大小分 · 大分 218.5 @1.94 +7.7%`。**59 passed**；`site/` 与 `mobile/www` 已重新导出/同步。
- 注意：浏览器若已打开旧页面，需强制刷新（Ctrl+F5）才能拿到新 JS；SW 为 network-first，联网刷新即可。

### 10.12 2026-11-05 赛时板块标注有注单的比赛

- 后端 `app/jobs/live.py`：`live_board` 一次性查出所有 `result='open'` 注单，按 `game_id` 聚合为 `open_bets`（market/side/line/price/stake），随 `/api/live` 每场返回。
- 前端 `app/web/live.js`：`openBetsOf(game)` 合并三处来源（接口 `open_bets` / 本机 `window.LB.read()` / 导出快照），按 id 去重；卡片顶部显示 `注单 N` 琥珀色标签，卡片描边变琥珀色（`.card.has-bet`），比分下方显示每条注单的单据 `让分 客 -3.5 @1.88`、`大小 小 233.5 @1.99`、`胜负 主 @1.64`。
- 未开赛但有注单的场次同样显示（方便赛前确认）。
- 样式：`styles.css` 新增 `.bet-tag` / `.bet-row` / `.bet-chip` / `.card.has-bet`。
- 实测：5 场有未结算注单的卡片全部带 `注单 1/2` 标签与单据；`/api/live` 返回 `open_bets` 正确。**59 passed**；`site/` 与 `mobile/www` 已同步。

### 10.13 2026-11-05 看板卡片显示投注内容

- 赛前看板（`#games`）每张卡片新增：顶部 `注单 N` 琥珀标签、卡片琥珀描边、`.meta` 下方一行单据 chips（`让分 CHA -3.5 @1.88` / `大小 小 233.5 @1.99` / `胜负 OKC @1.64`）。
- 数据来源：`load()` 额外请求 `/api/bets?result=open`，按 `game_id` 聚合后传给 `renderGames(games, betsByGame)`；静态模式走 `static.js` 的 `/api/bets` 映射（同一套代码）。
- 与赛时板块（§10.12）共用 `.bet-tag/.bet-row/.bet-chip/.card.has-bet` 样式，PC 与手机一致。
- 实测：5 场有未结算注单的卡片全部显示标签与投注内容（API 模式 + 静态模式）；**59 passed**；`site/` 与 `mobile/www` 已同步。

### 10.14 2026-11-05 球队名称与赛况中文化

- **球队名**：`app/i18n.py` 新增 `TEAM_SHORT_ZH`（30 队缩写→简称，兼容 ESPN 变体 GS/GSW、NO/NOP、NY/NYK、SA/SAS、UTAH/UTA、WSH/WAS）、`TEAM_FULL_ZH`（英文全名→中文全名）、`team_zh/team_short_zh/matchup_zh`。API `_game_payload` 返回 `matchup_zh`、`home/away.name_zh`、`short_zh`；`bets_analysis` 返回 `matchup_zh`。
- **赛况**：`i18n.play_zh` 三层翻译——球员名前缀（`player_zh.json`，524 人，支持 Jr./重音/后缀）、队名昵称（Nets→篮网…）、动作短语约 60 条正则（三分/跳投/上篮/扣篮/罚球/篮板/犯规/失误/抢断/盖帽/挑战/暂停…），支持 `makes 28-foot three point jumper`、`pullup jump shot`、`free throw 1 of 2` 等模式。API `/api/live` 每条 play 返回 `text_zh`。
- **前端**：`app.js` 内置球队中文映射（`teamShortZh/teamNameZh/matchupZh`），看板卡片/详情弹窗/可下注面板/台账/赛时卡片全部使用中文队名；赛时标题「第N节」、分节表 `第1节…加时`；最近赛况优先用 `text_zh`。
- **静态模式（手机）**：`static.js` 内置同款赛况翻译规则 + 懒加载 `data/player_zh.json`（`export_static.py` 已复制到 `site/data/`），`espnLive` 输出 `matchup_zh/home_name_zh/text_zh`；修复静态模式 `state.date` 未同步到导出日期导致赛时页拉到错误日期的问题。
- 测试：`tests/test_i18n.py`（4 例）；**59 passed**；`site/` 与 `mobile/www` 已重新导出/同步。
- 实测：看板「底特律活塞 / 76人@活塞」、赛时「孟菲斯灰熊 / 步行者@灰熊」、赛况「第4节 38.5 阿龙-内史密斯 进攻犯规 失误」、弹窗「费城76人 @ 底特律活塞」、台账「森林狼 @ 火箭」；静态模式同样中文。

### 10.15 2026-11-05 过时信号自动取消

- 判定（`app/api.py::_expire_edges`，读取时动态计算，不改写 DB 历史）：
  1. 比赛状态已开赛/中场/完赛/延期/取消，或 `tipoff <= now` → 过期；
  2. 信号生成后超过 `NBAQ_SIGNAL_MAX_AGE_HOURS`（默认 12h）未更新 → 过期。
- 过期后：`signal=False`、`bettable=False`，附 `expired=True` 与 `expired_reason`；`/api/games`、`/api/games/{id}`、`/api/edges` 三处统一生效。
- 前端：看板卡片徽章改为「信号已过期 · 比赛已开始或结束」；详情弹窗状态列显示「已过期」（悬停显示原因）；信号/可下注统计与可下注面板自动排除过期项。
- 实测：当前 14 场全部已开赛/完赛 → 信号 0、可下注 0、最佳 EV —，卡片与弹窗均标注已过期。**64 passed**（新增 `tests/test_signal_expiry.py` 5 例）。
- 注意：预测历史保留在 DB（回测/信号回测仍可用），只在展示/闸门层失效。

### 10.16 2026-11-05 信号直接「记一笔」

- **可下注面板**：每行新增「记一笔」按钮（`.bp-row` 改为 div + 第 6 列按钮）；行点击仍打开比赛详情，按钮点击直接打开弹窗并展开内联下注表单（注额/成交价/盘口可改）。
- **看板信号徽章**：未过期信号徽章内同样加「记一笔」按钮（`data-quick-bet` + 边缘序号）。
- **事件**：`#games` / `#bettable-panel` 委托处理 `[data-quick-bet]` → `openGame()` 后 `placeBet(index)`。
- **样式**：`.bp-row` 网格 6 列（加 auto 按钮列），移动端媒体查询 flex 自动换行。
- 验证方式：向 2026-11-05 两场注入 3 家书源的合成总分盘口（214.5）→ 面板出现「热火 @ 勇士 大小分 · 大分 214.5 @1.91 +39.5% 记一笔」→ 点击打开弹窗内联表单 ✅；看板卡片徽章「大小分 · 大分 214.5」带「记一笔」✅。验证后测试盘口已从 DB 删除并重导出（避免假信号残留）。
- 说明：Windows 下 venv 的 `pythonw.exe` 是启动器，会派生基础解释器子进程——任务管理器里看到两个 `pythonw` 属正常（同一逻辑实例，父子进程）；`watch-ctl.ps1 start/stop/status` 按命令行匹配，会同时处理两个进程，不会出现双实例。

### 10.17 2026-11-05 已结束比赛的注单信息

- **看板卡片**：已结束比赛也显示注单，带结果与盈亏——`让分 黄蜂 -3.5 @1.88 负 -5.00`（负红色 / 胜绿色 / 走灰色）；未结算注单仍显示普通单据。`load()` 改为拉取 `/api/bets`（全部）并按比赛聚合。
- **赛时卡片**：`live_board` 的 `open_bets` 更名 `bets` 并包含已结算注单（market/side/line/price/stake/result/profit）；`live.js` 的 `gameBetsOf` 合并后端/本机/导出快照，「注单 N」标签只数未结算，单据 chip 显示结果与盈亏。
- CSS：`.bet-result`（pos 绿 / neg 红）。静态导出无需改动（bets 已含 result/profit）。

### 10.18 2026-11-05 僵尸未结算注单修复 + git 推送稳定性

- **问题**：注单 #5（LAL@SAC total under 234.5）比赛已收尾（103-116）但永远 `open`。根因：`current_slate_date()` 翻到 2026-11-05 后，watch 每 15 分钟只 ingest 当日赛程，11-04 的完赛场次（尤其跨夜 02:00/03:00 开球的最后一场）再也不会被拉取，`settle` 看到的仍是 `STATUS_IN_PROGRESS`。
- **即时修复**：手动 `service.ingest_date("2026-11-04")` + `app.cli settle` → 注单 #5 结算 over/under 正确，台账 6 结算 3胜3负 ROI +14.05%。
- **根治**：`app/jobs/watch.py` 主循环新增「pending-day sweep」——每轮查询有 `open` 注单且 `slate_date < 今日` 的历史日期，逐日补 ingest；结算收敛（该日无 open+final 残留）后从 `settle_pending` 列表移除，不重复请求 ESPN 完赛场次（次日比分已稳定）。
- 测试：`tests/test_watch_pending.py`（SQL 语义：历史进行中/完赛日被选中、当日被排除、已结算不触发）。**65 passed**。
- **git 推送稳定性**：`git push`/`fetch` 到 github.com 间歇性失败（`Connection was reset` / `Failed to connect ... Timed out`），诊断确认是到 `20.205.243.166:443` 的 TCP **间歇性丢包**（裸 TCP 3 连 2 超时 1 次 0.1s 连通；httpx/curl 均可复现同样抖动）。非配置问题：无代理、无 TLS 指纹问题、凭证正常。**处理方式：循环重试**（实测 1-8 次内必通）。
- **与云端 auto-refresh 分叉的标准操作**（每晚 2 次 SGV tick + 手动触发都会在远端追加提交）：
  1. `git fetch origin`（失败重试）
  2. `git stash push -- site/data/static.json`（若 working tree 有 watch 导出的 dirty）
  3. `git rebase origin/main`；`static.json` 冲突一律 `checkout --theirs`（云端数据更新）
  4. `git stash drop`（丢弃本地 stale 导出，watch 下轮会重新生成）
  5. `git push origin main`（失败循环重试）
  可用一行：`git pull --rebase origin main` + 数据文件冲突取 theirs。
- 提交：`2b696f8`（实时台账/信号体验）、`9af00da→09771dc`（僵尸结算修复）均已推送 GitHub；Actions 自动触发 refresh-and-deploy。

### 10.19 2026-11-05 赛后复盘板块（信号历史）

- **需求**：赛时页给已结束比赛加「赛后板块」：显示赛后数据 + 该场曾经出现过的信号。
- **数据源**：`predictions` 表保留每场全部历史版本（每场最多 171 行），每次 re-predict 的 `details.edges` 都在里面。「曾经出现的信号」= 全部历史版本中 `signal=True` 的边缘，按 (market, side, line) 去重合并。
- **后端**（`app/jobs/live.py`）：
  - `merge_signal_versions(rows)`：合并同一信号的多次出现——记录 `ev_max`/`edge_max`（历史最高）、`price_best`（曾出现的最优价）、`price_last`、`first_seen`/`last_seen`、`n_seen`、`bettable_ever`/`gated_ever`（曾可下注/曾被分歧闸门拦下）。
  - `signal_history(conn, game_id, home, away)`：SQL 用 `details LIKE '%"signal"%'` 预过滤 + 解析；完赛时用 `signal_backtest.settle_edge` 给每条信号附 `result`（won/lost/push）。
  - **缓存**：`_SIGNAL_CACHE` 按 game_id、TTL 600s、超 500 条清空——`/api/live` 每 30s 被本机+手机轮询，全量解析 JSON 太重。
  - `live_board`：state ∈ (post, in) 的比赛附 `signals_history`（仅 post 附结算结果）。
- **前端**（`live.js` + `styles.css`）：
  - `postBlock(game)`：赛后复盘卡片——赛前预测 vs 实际（分差/总分误差、主胜方向 ✓/✗）、纸面注单结算汇总（条数/盈亏/ROI）、信号 chips（市场 方向 线 @最优价 EV · 可下注/观察 · 命中/落空，悬停显示出现次数/书源/首见/最近时间）。
  - `settleSignal()`：JS 版结算（与 `settle_edge` 同逻辑），静态模式/本机快照在客户端结算。
  - `static.js espnLive`：静态模式用导出快照的 `prediction.edges`（signal=True）近似信号历史（无去重历史，命中结果客户端结算）。
  - CSS：`.post-block`/`.post-title`（🏁）/`.post-sig-title`/`.bet-chip.sig`（蓝边）。
- **测试**：`tests/test_post_signals.py` 5 例（去重合并、跨线分离、观察标记、完赛结算、无最终比分不结算）。**70 passed**。
- **验证**：`/api/live?date=2026-11-04` 14 场全部有 `signals_history`（如 MIN@HOU：ML 客 @4.01 EV+47.5% 出现 168 次 → 命中；CHI@NY 大小 U233.5 EV+12.3% 出现 114 次 → 落空）；浏览器 DOM 14 blocks / 28 sig chips ✅。
- **教训**：给 `live.js` 插函数时一次替换把 `function liveCard(game) {` 声明行吞掉，导致顶层裸语句 `Illegal return statement`——整个文件不执行且报错位置远离真因；`new Function(src)` 探测不出（Function 体允许 return），要用 `eval`/直接看 console。

### 10.20 2026-11-05 赛后复盘独立成板块

- **调整**：赛后内容从「赛时卡片内嵌」改为**独立 tab「赛后复盘」**（赛前看板 / 赛时 / 赛后复盘 / 收益 / 研究图表），避免用户切到赛时页却看不到（当天未完赛时容易误以为功能坏了）。
- **前端**：
  - `index.html`：新增 `#tab-post` 面板（状态栏 + `#post-stats` 汇总 + `#post-games` 卡片区 + 「跳到最近完赛日」按钮）；tabs 加 `data-tab="post"`。
  - `live.js`：`postBlock()` → `postCard()`（完整赛后卡片：队名/比分/分节/注单 chips/赛后复盘块）；新增 `loadPost()`（只渲染 state=post 的场次 + 顶部 8 个汇总指标：已结束场次、分差 MAE、总分 MAE、主胜方向、历史信号数、信号命中率、结算注单数、注单盈亏）；`jumpToLastFinished()` 改为跳到最近有完赛的日期并切到赛后 tab。
  - `research.js`：tab 切换器加入 `"post"` 面板与 `window.loadPost?.()` 钩子。
  - `styles.css`：`.post-card`/`.post-signals` 样式；统计卡用现有 `.stat`/`.stat .v.green`（无 `.pos/.neg`）。
- **后端不变**：`live.py` 的 `signal_history()` 仍随 `/api/live` 返回 `signals_history`（含完赛结算结果），赛后 tab 复用同一接口。
- **验证**：11-04 → 14 张赛后卡片 / 28 个信号 chip / 汇总「分差 MAE 9.77 · 总分 MAE 9.16 · 主胜方向 9/14 · 信号 28 条命中 14/28 (50%) · 注单 6 条盈亏 +2.95」；11-05 → 空状态提示 + 「跳到最近完赛日」可跳到 11-04。**70 passed**。
- **新增运维**：`scripts/serve-ctl.ps1`（serve 常驻控制 start/stop/status/restart）+ Startup 目录 `nbaq-serve.vbs` 开机自启。
  - **坑**：`pythonw.exe` 直接 Start-Process 且不重定向输出时，uvicorn 启动写 stdout 会因无效句柄崩溃（静默退出）；必须 `-RedirectStandardOutput/-RedirectStandardError` 到文件。
  - **坑**：用 `-RedirectStandardOutput` 管道启动的 serve 会随启动它的 shell 进程一起被杀（管道断裂 → 崩溃）。所以 serve 必须用 `serve-ctl.ps1` 的独立进程 + 文件重定向方式启动。

### 10.21 2026-11-05 视觉重构：记分台设计系统

- **设计定位**：不做"网页仪表盘"，做**NBA 记分台（scorer's table）**——冷调石墨控制台 + 纸白记分卡。主角是数字（分差/赔率/EV/MAE），视觉重量压在数字上。
- **色彩**（放弃近黑+酸绿）：
  | 角色 | 色值 |
  |---|---|
  | 记分台底 | `#101319`（冷调石墨，非纯黑） |
  | 面板 | `#191d26` |
  | 发丝界线 | `#2b313d` |
  | **记分纸** | `#e8e4d9`（暖白）+ 墨 `#171a20` |
  | 琥珀 | `#e8a33d`（进行中/观察） |
  | 记号笔绿 | `#46b95c`（赢/正值/可下注） |
  | 记录红 | `#e0574f`（输/负值/实时比分） |
  | 冷蓝 | `#4b8fd6`（引用数据：ESPN/盘口/历史信号） |
- **字体**（关键决策）：数字是这个软件的主要视觉纹理，必须有性格。
  - **数字/比分/赔率/图表刻度**：`IBM Plex Mono`（自托管 woff2，400/500/600）
  - **队名/标题**：`IBM Plex Sans Condensed`（600/700）——NBA 记分牌上球队名的排版逻辑
  - **正文中文**：系统栈（PingFang SC / 微软雅黑 / Noto Sans SC）
  - 字体文件放在 `app/web/fonts/`，`@font-face` + `font-display: swap`；已加入 `sw.js` 缓存清单（`nbaq-v21`）保证离线可用
- **布局**：
  - 卡片从「圆角胶囊 + 同款软阴影」改为**记分卡纸片**：4px 直角、发丝边、左缘 2px 状态色条（绿=信号 / 琥珀=进行中 / 纸白=已结束）
  - 统计条从「一堆独立圆角卡片」改为**控制台读数条**：单边框 + 内部发丝分隔 + 无 gap
  - 导航从「胶囊分段控件」改为**下划线分区**（active 绿下划线）
  - 表格/统计读数用 Plex Mono 等宽，成排数字自动对齐
- **记忆点（唯一）**：**纸白记分卡**——已结束比赛的最终比分渲染成暖白纸片（`#e8e4d9` 底 + 深墨字 + 细竖纹），像从记分台裁下来的一张纸。全站其他元素保持克制。
- **去掉的默认套路**：所有 `text-transform: uppercase` 眉标、全局 radial 渐变、卡片渐变底、同款圆角、软阴影、emoji 图标（🏁 改用细线分隔）。
- **图表配色**同步到新调色板（`research.js` COLORS + canvas 字体改 Plex Mono）。
- **代码修复**：`cmd_serve` 改用显式 `uvicorn.Config` + `uvicorn.Server` + `server.install_signal_handlers = lambda: None`——`uvicorn.run()` 在 pythonw（无控制台）下会等 stdin，读到 EOF 后进程自行退出，表现为「服务启动几秒后消失、无崩溃日志」。已复现并验证修复（pythonw 下 30s+ 稳定）。
- **验证**：DOM 检查通过（4px 直角、Plex Mono 数字、纸白记分卡 `rgb(232,228,217)` 底 + `rgb(23,26,32)` 字、卡片左缘纸白色条、14 张赛后卡 / 28 信号 chip 正常）；**70 passed**。
- **提交**：`ee89823`（rebase 后）。

### 10.22 2026-11-05 常驻服务的自愈机制（进程被宿主连带杀）

- **症状**：serve / watch 反复"莫名消失"。watch.log 里最后一行是正常的 `betssync`，没有崩溃栈。
- **根因（三层，逐层排查）**：
  1. **`uvicorn.run()` 在 pythonw（无控制台）下会等 stdin**，读到 EOF 后进程自行退出 → 改用显式 `uvicorn.Config` + `uvicorn.Server` + `server.install_signal_handlers = lambda: None`。
  2. **管道重定向**：用 `Start-Process -RedirectStandardOutput` 起的进程，日志管道跟着启动它的 shell 一起断 → 崩溃。必须用独立进程 + 文件重定向。
  3. **宿主 Job Object（真正的主因）**：IDE / 终端这类宿主会给子进程分配 Job Object 并设 `KILL_ON_JOB_CLOSE`——**宿主 shell 一结束，所有后代进程被连带杀掉**。表现为"我重启了一下服务，过一会儿它自己没了"。普通 `Start-Process` / `schtasks`（需管理员）/ WMI `Win32_Process.Create` 都无法避开。
- **解法**：`scripts/launch_detached.py` —— 用 ctypes 调 `CreateProcessW`，带 `CREATE_BREAKAWAY_FROM_JOB | CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS | CREATE_NO_WINDOW` 标志，真正脱离宿主 Job。
  - 注意：不能用 `STARTF_USESTDHANDLES` 传日志句柄——`bInheritHandles=True` 时 Windows 要求所有句柄可继承，Python 默认不可继承，会得到 `ERROR_INVALID_HANDLE(6)`。日志让子进程自己开文件。
  - 必须用 `python.exe`（不是 pythonw）——pythonw 无控制台时输出句柄无效会直接崩。
- **守护**：
  - `scripts/serve_watchdog.py`（60 秒一轮）：探测 serve 进程 + 8000 端口，异常就用 breakaway 重新拉起；日志 `data/serve-watchdog.log`。
  - `scripts/watch_guard.py`（120 秒一轮）：同样守护 `app.cli watch`；日志 `data/watch-guard.log`。
  - `scripts/startup.cmd` → Startup 目录 `nbaq-serve.vbs` / `nbaq-watch.vbs`：登录自启时拉起两个守护。
- **验收**：杀掉 serve → 62 秒内自动恢复（首页 200）；杀掉 watch → 120 秒内自动恢复；日志有完整记录。
- **另一条线索**：git 推送失败期间积累了一批僵尸 `git-remote-https` / `git-credential-manager` 进程（12:58 起），**锁死了凭据管理器**，导致后续所有 git 操作（包括 python 调 git）都被卡住中断。清理后 push 立即成功。→ 推送卡住时先 `Get-Process git*` 查僵尸。

### 10.23 2026-11-05 静态模式赛后复盘修复

- **症状**：手机（静态模式）在赛后复盘页点「跳到最近完赛日」报 **"静态模式不支持：/api/live?date=..."**。
- **根因**：
  1. `jumpToLastFinished()` 直接调 `api("/api/live?date=...")`，而 `static.js` 的 `staticApi()` **没有 /api/live 映射**（赛时/赛后数据在静态模式走 `espnLive()` 直连 ESPN）。
  2. 更深一层：静态导出原本**只含当前比赛日**的 `board.games`，跳到往期日期时没有赛前预测/盘口/信号历史 → 即使不报错，赛后板块也是空的。
- **修复**：
  1. `live.js::jumpToLastFinished()` 加模式分支：`APP_MODE === "static" ? espnLive(day) : api(...)`。
  2. 新增 `scripts/history_pack.py::build_history()`：导出最近 10 个比赛日的复盘包（每场含赛前预测/盘口线/信号历史+命中结果/最终比分），写进 `static.json` 的 `payload.history`（约 +43KB）。
  3. `static.js::espnLive()` 优先用 `history[date]` 的数据（预测/盘口/信号），没有该日期时才回退到当前 board 的 edges 近似。
- **验证**：静态模式注入 payload 后点跳转 → 到 2026-11-04，14 张赛后卡 / 26 个信号 chip / 汇总统计完整，无报错。`static.json` 从 132KB → 186KB（+43KB，手机可接受）。**70 passed**。
- **导出结果**：`history: 10 day(s)`（11-04 13 场、11-02 15 场、11-01 4 场…）。

### 10.24 2026-11-06 静态模式赛后复盘三处修正

1. **跳转竞态（真正导致"跳了但内容被覆盖"）**：切到「赛后复盘」tab 会先按当前日期触发一次 `loadPost`，用户立刻点「跳到最近完赛日」又触发一次——**旧请求（当前日期）后返回，把新日期的渲染覆盖掉**，表现为"跳转成功但显示的是原来那天/空白"。
   - 修法：`loadPost` / `loadLive` 加**请求令牌**（`postToken` / `liveToken`），每次加载自增，`await` 之后校验是否仍是最新一次，过期响应直接丢弃（含 catch 里的错误文案）。
2. **静态模式跳转太慢**：原来逐个日期请求 ESPN（手机上 9 秒）。改为直接用静态导出 `history` 的日期键定位（**0.6 秒**），API 模式再走逐日探测兜底。
3. **跳到没有预测的日期会看到空复盘**：DB 里 **2026-11-04 之前没有 prediction 记录**（模型从 11-04 才开始保存），那些日期只有比分没有分析。
   - `history_pack.build_history()` 只导出「至少有 1 场赛前预测」的日期（`history: 1 day`），`static.json` 从 186KB 降到 180KB。
   - 跳转优先选**真的有赛前预测**的日期；`loadPost` 遇到"有比分但无预测"的日期会明确提示原因，不再静默空白。
4. **守护进程单例判断 bug**：venv 的 `python.exe` 是 trampoline 启动器，**一个逻辑实例会派生两个命令行相同的进程**，按"进程个数 > 1"判断会永远误认为已有实例 → 守护启动即退出 → serve/watch 无人托管（正是"服务反复消失"的最后一环）。
   - 修法：改用**文件锁**（`msvcrt.locking` + `data/*.lock`），进程退出自动释放，语义准确。
- **验证**：竞态场景（点 tab 立刻点跳转）最终稳定渲染 11-04 的 14 张赛后卡 / 26 个信号 chip / 完整统计；跳转 539ms；单例锁实测第二次启动输出 `already running - exiting`。**70 passed**。

### 10.25 2026-11-06 赛中胜率模型（研究模块，不产生滚球信号）

- **定位**：只做**记录与校准研究**，不输出 edge、不进信号/可下注通道。目的有二：①把滚球页的"模型主胜"换成口径可复现的模型；②从今天起积累赛中轨迹，为将来与滚球盘口做校准对照打基础。
- **模型**（`app/models/live_wp.py`）：
  ```
  μ(t) = 分差 + w · 赛前预期 · (t/T)
  σ(t) = sqrt(σ_full² · (t/T)^(2γ) + σ_floor²)
  P(主胜) = Φ( μ(t) / σ(t) )
  ```
  - `t`：有效剩余秒（1–4 节为常规时间剩余；加时只算当前加时剩余时钟）
  - 参数 `w=1.0`（赛前预期完整带入，理论上与 live.py 投射口径一致）、`σ_full=24`、`γ=0.6`、`σ_floor=1.6`
  - `w` 固定不拟合：只有约 11% 的回合能取到赛前预测，网格会给出不稳定解（训练集选 0.0、全样本选 1.0）
- **标定**（`scripts/live_wp_fit.py`）：用 `pbp_plays` 的 60,905 个历史回合 / 120 场，按**比赛日做 70/30 时间切分**，网格搜索最小化 logloss。
  - 样本外：**logloss 0.4555 / Brier 0.1533**（恒定 50% 基线 logloss 0.6932）
  - 报告与参数写入 `data/live_wp_report.json` / `data/live_wp_params.json`（`data/*` 不入主仓，CI 每轮重算）
- **记录**：新表 `live_wp`（game_id/period/clock/比分/分差/剩余秒/赛前预期/胜率），`watch` 每轮给进行中的比赛写一行（`UNIQUE(game_id, period, clock)` 去重）。只记录，不推送。
- **API**：`/api/live-wp`（验收报告+参数）、`/api/live-wp/{game_id}`（该场轨迹）。静态模式降级为只返回报告。
- **页面**：研究图表页新增「赛中胜率模型 · 校准验收」卡片（样本内/样本外指标 + 10 档可靠性表 + 参数 + 偏差提示）；滚球卡片的「模型主胜」改用校准后的 `model_wp`。
- **诚实结论（重要）**：**逐回合数据高度相关，有效样本接近场次数（当前仅 120 场）**，分箱校准在样本外最大偏差 15.4pp，只能作方向性参考。已在报告和页面明写"需要累积 30 天以上比赛再评估"，不得用于任何决策。
- **测试**：`tests/test_live_wp.py` 7 例（开赛 50%、分差/时间单调、赛前预期衰减、加时口径、参数读写）。**79 passed**。
- **CI**：`refresh.yml` 在 backfill_pbp 之后新增 `python -m scripts.live_wp_fit || true`，保证 Pages 上的验收报告每日更新。

### 10.26 2026-11-06 滚球盘口快照（原始记录，不解释口径）

- **背景**：用户问能否解析雷速体育。评估结论：技术上可行（签名接口 + 设备指纹），但**维护成本高、违反其服务条款**，且**没有我们缺的数据** → 不做。
- **关键发现**：已集成的**好体育接口本身就带滚球盘口**，只是代码里 `inplay` 一直传 `false`。实测 `inplay=true` 返回 49 场进行中的比赛；单场 `match/simple?inplay=true` 返回完整滚球盘：
  ```
  1x2 / ah(亚盘) / ou(大小) / ah_2h / ou_2h / 1x2_2h /
  h-ou(主队得分) / a-ou(客队得分) / rptsio(得分区间) / oe(单双) / wtbo(加时)
  ```
- **实现**（`app/ingest/hao.py`）：
  - `fetch_inplay_matches()`：`inplay=true` + 过滤 NBA（cid=12, tid=7067）
  - `fetch_live_market(iid)`：`match/simple?inplay=true`
  - `store_live_odds(conn, slate)`：队名匹配（±1 天窗口，滚球可能跨东部零点）→ 原样写 `live_odds`
  - 表 `live_odds`：`game_id / book / iid / period / clock / score / market_raw(JSON) / detail_raw / captured_at`，唯一键 `(game_id, book, period, clock, score)` 去重
  - **不做语义解释**：滚球线的口径（全场 vs 从现在起、`absK` 含义）需要真实 NBA 样本验证后再解析，先存原始 JSON 保证数据不失效
- **接入**：`watch` 每轮（15 分钟）调用一次；新增 CLI `python -m app.cli live-odds` 手动抓取；`/api/live-odds/{game_id}` 返回原始快照。
- **与 `live_wp` 的配合**：两张表都带 `period/clock/比分/时间戳`，将来可精确对齐「同一时刻、同一比分下，模型说 X% vs 市场说 Y%」——这是判断滚球 edge 的唯一可靠方式。
- **测试**：`tests/test_live_odds.py` 5 例（原始字段完整保留、同钟同分去重、新时钟新增、无滚球、队名不匹配跳过）。**84 passed**。
- **现场状态**：当前没有 NBA 比赛进行中（只有 NCAA），所以 `live_nba=0`；NBA 开打时 `watch` 会自动开始记录。

### 10.27 2026-11-06 滚球盘口上赛时面板 + 发现并修复 collector.js 语法错误

- **滚球线口径已实测确认**（用进行中的 NBA 比赛样本，非推测）：
  ```
  Q1 04:58 · 19-17（主 +2）· 总分 36
  ou.k = 226.5  → 全场总分（含已得分），不是剩余分
  ah.k = -1.5 / -2.5 / -3.5，absK = -3.5 / -4.5 / -5.5
  三条均满足 absK = k - (主分 - 客分)  → k = 全场让分，absK = 从现在起的让分
  1x2 = 胜负（d 为占位，篮球无平局）
  ```
  第二场比赛再次验证：23-19（+4），k=-4.5，absK=-8.5 ✓
- **主盘选择**：多档盘口取「两侧赔付最接近平水」的一档（`_pick_main_line`）。示例：让分三档里 -2.5（1.81/1.95）最均衡；大小三档里 226.5（1.89/1.87）最均衡。
- **展示**：`app/jobs/live.py::live_market_snapshot()` 读该场最近一条 `live_odds`，`hao.parse_live_market()` 解析成 `{handicap,total,moneyline}`（港赔→欧赔），挂在 `/api/live` 的进行中比赛上；赛时卡片新增「滚球盘口」块，显示 `让分 -4.5 / 大小 225.5 / 胜负`、两侧价格、节次时钟与数据源。
- **仍不产生信号**：滚球盘口只做展示，不进入 signal/bettable 通道。
- **同时修复一个已在线上生效的严重 bug**：`app/web/collector.js` 在另一个会话的提交（`4c5f3aa`）里多了一层重复的 `if (oddsKey) {` 而少一个 `}`，**整个文件解析失败**（`Unexpected token ')'`），导致手机采集端完全不可用。已删除重复判断。
- **新增防护**：`tests/test_js_syntax.py` —— 轻量词法扫描（跳过注释/单双引号/模板字符串含 `${}` 嵌套/正则字面量），检查 `() [] {}` 配平；含正反用例（能捕获"少一个花括号"，且不误报字符串/注释/正则里的括号）。pytest 覆盖不到 JS，这类事故以后会在 CI 拦下。
- **测试**：`tests/test_live_market.py` 5 例（主盘选择、absK 关系、赔率换算、空市场）。**92 passed**。

### 10.28 2026-11-06 滚球盘口接入手机静态模式

- **问题**：`/api/live` 只有本机后端有；手机是静态模式（从坚果云/Pages 拉 `static.json`），看不到滚球盘。
- **做法**：
  1. `scripts/export_static.py`：导出时调用 `hao.store_live_odds(conn, slate)`（顺带归档），再对进行中的比赛写 `item["live_market"]`（复用 `live.live_market_snapshot()`）。
  2. `app/web/static.js::espnLive()`：把 `boardGame.live_market` 透传到 item → 赛时卡片复用同一个 `liveMarketBlock()` 渲染。
  3. `app/web/live.js`：没有赛前预测的进行中比赛也显示滚球盘（原来只显示"无法做投影"）。
- **刷新频率**：`odds-refresh.yml` 每 30 分钟跑一次 `export_static`，所以手机端最迟 30 分钟更新一次滚球盘。
- **验证**：静态模式实测渲染 `滚球盘口 · 好体育 · Q1 00:46 · 让分 -6.5（1.87/1.89）· 大小 226.5（1.85/1.91）· 胜负 1.40/3.15`；`absK = k − margin` 第三次独立验证通过（-15.5 = -6.5 − 9）。

### 10.29 2026-11-06 滚球盘口「记一笔」

- **交互**：赛时卡片的滚球盘每个方向都变成可点按钮（让分 主/客、大小 大/小、胜负 主/客），点击弹出**浮动面板**（`position: fixed`，不会被 30 秒自动刷新打断），显示：注额、可改赔率、模型概率、EV。
- **记录内容**：`market/side/line/price/stake` + `model_prob` + `ev` + 备注 `滚球 让分 主 -6.5 @1.95 · 好体育 q1 00:29`。
- **模型概率口径**（bets 表 `model_prob NOT NULL`，不能留空）：
  - 让分 → `live_cover.spread_home`（客队取 1 − 它）
  - 大小 → `live_cover.over`（小分取 1 − 它）
  - 胜负 → `model_wp`
  - 都缺失时记 0.5，并在面板上标注"模型概率缺失，按 50% 记录"
  - 面板与备注都写明「赛前模型投射，未经滚球验证」，避免把滚球注单误当成已验证信号
- **两种模式**：API 模式写 `bets` 表；静态模式走 `LB.add()` 写本机 `localStorage`（key `nbaq:bets:v1`），顺带存 `slate_date`/`matchup` 供台账分组。
- **验证**：实测点击「主 1.95」→ 面板显示 `让分 主 -6.5 · 模型 68.4% · EV +33.4%` → 确认后入库 `id=16 ... note='滚球 让分 主 -6.5 @1.95 · 好体育 q1 00:29'`（测试注单已删除）；静态模式实测写入 localStorage 成功，字段完整。**92 passed**。

### 10.30 2026-11-06 滚球「记一笔」支持自定义盘口

- **需求**：大小分（以及让分）要能改成自己实际看到的线。
- **实现**：面板新增「盘口」输入框（moneyline 不显示），默认取当前滚球线，步长 0.5。
- **关键点：改盘口会重算模型概率**（否则记录的 EV 是错的）。前端用与后端 `devig` 相同的公式：
  ```
  让分：cover = Φ((proj_margin + line) / σ_margin)
  大小：over  = 1 − Φ((line − proj_total) / σ_total)
  ```
  `proj_margin/proj_total/σ` 来自 `/api/live` 的 `live` 投射（静态模式由 `jsLiveProjection` 产出），Φ 复用 `static.js::jsNormalCdf`。面板会显示「（按盘口 220.5 重算）」。
- **实测**：同一条大小盘，盘口 226.5 → 模型 47.3% / EV −10.2%；改成 220.5 → 模型 62.3% / EV +18.3%，入库 `line=220.5, model_prob=0.6225, ev=0.1828`，备注 `滚球 大小 大 220.5 @1.90 · 好体育 q2 11:13`（测试注单已删除）。
- **兜底**：没有 `live` 投射时退回原始模型概率；模型概率缺失时按 50% 记录并在面板标注。

### 10.31 2026-11-06 注单按「赛前 / 滚球」分组统计

- **背景**：滚球注单的 CLV 口径是「相对下注时的滚球线」，与赛前 CLV（相对收盘线）不可混算，混在一起会污染赛前结论。
- **判定**：`app/jobs/settle.py::bet_kind()` —— 备注含「滚球」即算滚球注单（赛时面板下的注单备注固定以"滚球 ..."开头，见 `live.js`）。
- **后端**：
  - `summarize()` 增加 `by_kind = {"pregame": {...}, "live": {...}}`，每组含 settled/open/wins/losses/pushes/stake/profit/roi/hit_rate/CLV/分市场；顶层字段保持不变（向后兼容）。
  - `/api/bets/analysis` 的每条注单补 `kind` 字段。
  - CLI `report` 末尾输出「分场景：赛前 / 滚球」一行。
- **前端**：
  - 收益页新增「场景」对比表（已结算/未结算/盈亏/ROI/命中率/平均 CLV）；没有滚球注单时给一句提示。
  - 台账新增「场景」列：滚球用琥珀色 `滚球` 标签，赛前用灰字。
  - 静态模式（手机）在 `localbets.js` 里同步实现 `lbKind()` 与 `by_kind`，台账从备注推断（API 模式优先用 `kind` 字段）。
- **测试**：`tests/test_bet_kind.py` 3 例（分类、分组金额、与整体一致）。**95 passed**。
- **实测**：`/api/bets/summary` → 赛前 6 结算/2 未结算/盈亏 +2.95/ROI +14.0%；滚球 0 结算/1 未结算。收益页与台账显示正常。

### 10.32 2026-11-06 赛时页「刷新数据」按钮

- **问题**：勇士那场（GSW vs MIA，03:00Z 开赛）在赛时页没有滚球盘口。排查结论：**不是匹配或解析问题，是抓取时机**——watch 每 15 分钟才跑一轮，刚开赛那几分钟盘口还没入库。手动执行 `python -m app.cli live-odds` 立刻 `matched: 2, written: 2`，两场都有完整盘口。
- **新增接口** `POST /api/live/refresh?date=`：重新 `ingest_date`（比分/状态）+ `hao.store_live_odds`（滚球盘口）+ `live_wp.record_snapshot`（胜率轨迹），返回各项统计；单次约 7 秒。
- **前端**：赛时页标题栏新增「刷新数据」按钮，点击后按钮变「刷新中…」，完成后 toast 报告 `已刷新：2 场进行中，新增 N 条滚球盘口` 并重绘；失败时 toast 报错。
- **静态模式**：没有后端，只能重拉 ESPN 实时比分并把滚球盘口说明为「每 30 分钟随快照更新」；`refreshStaticPayload()` 用 try/catch 包住，避免快照通道故障时连带阻断比分刷新。
- **实测**：点击后两场都出现滚球盘（PHX Q3 07:34 让分 −12.5/大小 225.5；GSW Q1 01:07 让分 −1.5/大小 228.5），toast 正确。**95 passed**。

### 10.33 2026-11-06 滚球封盘处理

- **实测到的封盘特征**（99-75 第四节垃圾时间那条快照）：
  ```json
  ah: [{"k":"-20.5","h":"0.00","a":"0.00"}]
  ou: [{"ov":"0.00","ud":"0.00","k":"220.5"}]
  "1x2": null,  ml: {"h":"0.00","a":"0.00"}
  ```
  → **两侧价格全为 `"0.00"`、`1x2` 变 null**。同一时刻另一场仍是正常赔率，可确认是封盘而非接口故障。
- **解析判定**（`hao.parse_live_market`）：
  - 有市场结构（`ah/ou/1x2/ml` 键有值）但无任何有效价格 → `suspended: true`
  - 完全没有市场键 → `empty: true`（视为"本来没有"，不是封盘）
  - 部分市场有价、部分无价 → `partial: true`（如让分还在、大小已停）
  - 单档一侧为 0 的档位会被主盘选择跳过（`_pick_main_line` 只取两侧有效的档）
- **数据新鲜度**：`live_market_snapshot` 增加 `age_seconds` 与 `stale`（>300 秒），因为滚球价格变动极快，过期价格不能当作可成交价。
- **封盘时回退显示**：沿最近 60 条快照向上找，附 `last_valid`（上一次有价格的盘口 + 它的节次/时钟），面板显示"（上次有效）"并灰显，避免整块空白。
- **交互保护**：`suspended` 或 `stale` 时**不渲染「记一笔」按钮**，只展示数字；注释说明原因。这样不会把 0.00 当成赔率记进台账、也不会用过期价格下注。
- **分析层**：`/api/live-odds/{game_id}` 每条快照附带 `suspended` / `has_market`，后续做"模型 vs 市场"对照时可以过滤掉封盘样本。
- **实测**：真实数据里 ORL@PHX（Q4 大比分）确实处于封盘，面板显示 `封盘中` + 上次有效 `Q3 07:34 让分 -12.5`，`lm-bet` 按钮数为 0。**98 passed**。

### 10.34 2026-11-06 `live_odds.suspended` 列 + 历史注单回填

**1. 封盘标记落库**
- `live_odds` 新增 `suspended INTEGER`；`_migrate` 自动 `ALTER` 并**回填历史行**（逐行解析 `market_raw`，失败置 NULL）。
- `store_live_odds` 写入时就算好：价格全 0 / 市场消失 → `1`。
- `live_market_snapshot` 找「上次有效」改成直接 `WHERE COALESCE(suspended,0)=0`，不再逐条重新解析 JSON（原来最多回溯 60 条）。
- `/api/live-odds/{game_id}` 直接带 `suspended`，分析可 `WHERE suspended=0` 过滤。
- 迁移实测：17 条正常 + 1 条封盘，标记正确。

**2. 历史注单回填**（`scripts/backfill_bets.py`）
- 遍历有终局比分的预测，取**每个 (game, market, side, line) 首次出现的 signal=True**（模拟当时下注），用信号时刻可拿到的报价（`_entry_snapshot`），拿不到才退回信号价。
- 用 `settle_edge` 立即结算，CLV/线移动按赛前收盘价计算。
- 备注统一 `回填 赛前信号 · <book> · EV … · <日期>`，**与真实决策区分**。
- 参数：`--stake`（默认 1）、`--start/--end`、`--dry-run`；重复运行会跳过已存在的注单（幂等）。
- **首次回填结果：21 条 · 10 胜 11 负 · 盈亏 −1.86 · ROI −8.9% · 命中 47.6%**（与此前 signal_backtest 的负 ROI 结论一致）。

**3. 注单分三类统计**
- `bet_kind()` 扩展为 `pregame / live / backfill`（备注含「滚球」→ live，含「回填」→ backfill）。
- `summarize.by_kind` 三组；收益页对比表变成「赛前（跟信号）/ 滚球 / 历史回填」三行，并注明回填是回顾性数据、不能当成绩。
- 台账「来源」列三种标签：赛前（灰字）/ 滚球（琥珀）/ 回填（冷蓝）。
- 静态模式 `localbets.js` 同步。

**4. 测试**：`tests/test_backfill_bets.py` 4 例（只回填一次、用当时报价、幂等、dry-run、日期过滤）+ 封盘入库 2 例 + `bet_kind` 回填分类。**104 passed**。

### 10.35 2026-11-06 回填口径收紧 + 赛前看板手动「记一笔」

**1. 回填 21 条 → 11 条（口径修正）**
- 原口径按 `(market, side, line)` 各回填一次，导致 9 场比赛膨胀成 21 条：
  - **盘口漂移被当成不同信号**（UTAH@NO 大小 232.5 + 232.0；MIN@HOU 让分 8.5 + 9.5；CHI@NY 大小 234.5 + 233.75）
  - **同场让分 + 胜负同时下注**（高度相关 = 双倍仓位，正是 `MUTUAL_EXCLUSIVE` 闸门要防的）
- 新口径（默认 `strict`）：
  - 同一市场只取**首次出现**的信号（盘口漂移视为同一决策）
  - 同场让分/胜负二选一，保留 EV 更高的（与 `predict.MUTUAL_EXCLUSIVE` 一致）
  - 每场最多 2 条（让分或胜负 + 大小）
- 结果：**11 条 · 5 胜 6 负 · 盈亏 −1.31 · ROI −11.9%**（另有 3 条与真实注单重复被跳过）。
- 新增 `--raw`（旧口径）、`--replace`（先删旧回填再重填）；`replace` 只删备注以「回填」开头的记录。

**2. 赛前看板「记一笔」**
- 每张**未开赛**卡片底部新增「记一笔」按钮（已开赛/完赛不显示，进行中走滚球面板）。
- 面板：市场（让分/大小/胜负）+ 方向 + 盘口 + 赔率 + 注额；切换市场自动带出对应默认盘口（来自预测的 `lines`），改盘口/赔率实时重算模型概率与 EV。
- 模型概率：胜负用 `home_win_prob`；让分/大小用与后端 `devig` 相同的正态近似（`jsNormalCdf`）。无预测时按 50% 记录并提示。
- 备注 `手动 大小 大 218.5 @1.95 · 2026-11-04`，与「滚球」「回填」区分，仍归入赛前组。
- **实测**：点按钮 → 切大小分 → 改 218.5 → 模型 76.6% / EV +49.3% → 入库正确（测试注单已删除）。**106 passed**。

### 10.36 2026-11-06 注单按「真实 vs 模拟」分开统计

- **口径**（用户确认）：
  - **我的注单（真实）** = 跟信号记一笔 + 手动录入 + 滚球
  - **信号模拟** = `backfill_bets.py` 回填的回顾性注单
- **后端**：`settle.bet_source()`（回填 → `sim`，其余 → `mine`）；`summarize()` 新增 `by_source`（保留原有 `by_kind` 细分）；`/api/bets/analysis` 每条带 `source`。
- **前端**：
  - 收益页对比表改成两层：主行「我的注单（真实）」+ 缩进明细（赛前/滚球）+ 主行「信号模拟（历史回填）」；下方一句话说明两者口径不同、模拟不是成绩。
  - 台账「来源」列：`真实·赛前`（灰）/ `真实·滚球`（琥珀）/ `模拟`（冷蓝）。
  - 静态模式 `localbets.js` 用 `lbMerge()` 把赛前+滚球合成 `mine`，回填为 `sim`。
- **当前数据**：真实 6 结算/3 未结算 · 盈亏 +2.95 · ROI +14.0%；模拟 11 结算 · 盈亏 −1.31 · ROI −11.9%。**108 passed**。

### 10.37 2026-11-06 台账分区 + 自定义记一笔

- **台账分区**：注单台账拆成两块独立表格，各自带小计：
  ```
  我的注单（真实）      9 条（结算 6）· 盈亏 +2.95 · ROI +14.0%
  信号模拟（历史回填）  11 条（结算 11）· 盈亏 -1.31 · ROI -11.9%
  ```
  上方还有一句提示说明模拟不是成绩。列的字段不变（比赛日/比赛/来源/市场/方向/盘口/赔率/注/EV/结果/盈亏/CLV/线移动）。
- **自定义记一笔**：收益页工具栏新增「＋ 自定义记一笔」（两种模式都有）。
  - 面板：**比赛下拉**（当前日期的全部场次，已结束的标注）+ 市场 + 方向 + 盘口 + 赔率 + 注额。
  - 切换比赛/市场自动带出该场预测的默认盘口；改盘口/赔率实时重算模型概率与 EV（与 devig 同式）。
  - 备注 `自定义 大小 大 215.5 @1.91 · 2026-11-04`，归类为「真实 · 赛前」（不是模拟）。
  - 静态模式同样可用（写入本机 localStorage）。
- **实测**：14 场下拉、切到大小分自动带 215.5、模型 60.1%/EV +14.7%、入库正确（测试注单已删除）。**108 passed**。

### 10.38 2026-11-06 赛中自适应采样（900s → 120s）

- **问题**：watch 固定 900 秒一轮，一场 NBA 比赛只能采到 6~8 个点，滚球轨迹和盘口快照太稀疏，做不了校准。
- **做法**：`app/config.py` 新增 `LIVE_INTERVAL`（`NBAQ_WATCH_LIVE_INTERVAL`，默认 120s）。watch 每轮查 `games` 里是否有 `STATUS_IN_PROGRESS/STATUS_HALFTIME`：
  - 有比赛 → 下一轮 **120 秒**
  - 没有 → 回到常规 `WATCH_INTERVAL`
  - 状态切换时才打印日志（避免每轮刷屏）
- **效果**：单场采样点从 ~7 个提升到 ~50 个，`live_wp` 与 `live_odds` 的时间序列可用于校准。
- **顺带验证跨日**：slate 翻到 2026-11-06 后，pending-day sweep 把 11-05 的 3 条 open-but-final 注单补拉并结算，当前未结算注单为 0。

### 10.39 2026-11-06 统计卡与累计曲线按真实/模拟分开

- **顶部统计卡**：`#bets-stats` 拆成两组（`我的注单（真实）` / `信号模拟（历史回填）`），每组各自显示 已结算(胜/负/走)、盈亏、ROI、命中率、平均 CLV、CLV 为正、平均线移动、未结算。没有 `by_source` 的旧快照回落到原来的单组渲染。
- **累计收益曲线**：`/api/bets/analysis` 新增 `curves: {mine, sim}`（`curve` 保留为整体，向后兼容）。前端新增 `research.js::drawMultiLineChart()`：
  - 日期取并集、缺失日沿用上一个累计值；
  - 绿色=真实、蓝色=模拟，带图例和 0 轴虚线；
  - 点数多时自动抽稀 x 轴标签。
- **实测**：真实 10 结算（3 胜 7 负，−4.05，ROI −14.5%，命中 30%）/ 模拟 11 结算（−1.31，−11.9%）；画布已绘制（非空像素抽样 10 处），标题改为「累计收益 · 真实 vs 模拟」。**108 passed**。

### 10.40 2026-11-06 累计曲线支持「归一化 / 金额」切换

- **为什么**：真实注单注额不固定（1/2/5），直接累计金额会被仓位结构扭曲，不能公平地和模拟（固定 1 单位）比较。
- **后端**：`/api/bets/analysis` 新增 `curves_unit`，把每笔盈亏换算成「每注 1 单位」再累计（`profit / stake`），保留 4 位小数；`curves`（金额）与 `curve`（整体）不变。
- **前端**：
  - 曲线标题右侧加分段按钮 `归一化 | 金额`（`#profit-mode`），选择存 `localStorage["nbaq:profit-mode"]`，默认**归一化**。
  - `bets.js` 抽出 `renderProfitChart()`，切换时只重绘画布，不重新请求。
  - `drawMultiLineChart()` 支持 `unit` 参数（归一化时 y 轴标 `u`），并按数值跨度自动用 1/2 位小数；x 轴改用完整日期排序、显示时再截断，修掉跨年排序隐患。
  - 静态模式：`static.js::lbAllAnalysis()` 也返回 `curves` / `curves_unit`，`window.LB` 新增 `kind` / `source`；`localbets.js::lbCurve(bets, normalize)` 同步支持归一化。
- **实测**：金额口径 真实 −4.05 / 模拟 −1.31；归一化后 真实 **−3.38u** / 模拟 **−1.31u**（模拟全是 1 单位注，所以两种口径几乎相同，验证了换算正确）。动态与静态模式切换均正常、无控制台错误。**108 passed**。

### 10.41 2026-11-06 ntfy 只推送通过可下注阀门的信号

- **旧行为**：`collect_signal_items()` 只检查 `edge["signal"]`，于是软书价、共识不足、分歧闸门拦下、同场相关降级的**观察项**也会被推成"正 EV 信号"。
- **新行为**：默认 `bettable_only=True`，必须同时满足 `signal`（模型算出正 EV）与 `bettable`（价格真实可拿 + 共识够深）。
  - 推送标题改为「N 个可下注信号」；文案首行加 `✅ 可下注`，并附最优价书源 `（DraftKings）`。
  - `watch` 每轮打印 `notify: X 个信号，Y 个通过可下注阀门（其余仅观察，不推送）`，被压下的数量可见。
  - 需要统计观察项时传 `bettable_only=False`（CLI 默认仍只推可下注）。
- **实测（11-06）**：7 个 signal、**0 个 bettable** → ntfy 静默。原因全是「共识书源数 < 3」（今天只有 DraftKings + hao-tiyu 两个源）。11-04 有 271 个 bettable（多书源日），说明阀门本身可放行，不是写死不放。
- **取舍**：宁可少推不可假推。想让推送更活跃可调 `NBAQ_BETTABLE_MIN_BOOKS=2`（默认 3），但会重新引入浅共识假 edge。
- **测试**：新增 `tests/test_notify_bettable.py`（只收 bettable / 原始模式含观察项 / 文案含可下注与书源 / 去重幂等）。**112 passed**。

### 10.42 2026-11-06 僵尸状态修复 + 采样间隔只看当日

- **发现**：11-04 有一场比赛（`401909935`，116-114）跨 slate 后没人再拉，状态永远停在 `STATUS_IN_PROGRESS`。watch 的「有比赛进行中」查询没有限定日期，于是采样间隔被永久压在 120s，全天高频刷接口。
- **修复**：
  - 新增 `watch.has_live_games(conn, slate)`，只查**当天**是否进行中。
  - 新增 `watch.stale_slate(conn, slate, days=7, min_age_minutes=60)`：取 7 天内最早一个仍有未完赛比赛的日期；用该日 `games.updated_at` 做节流，1 小时内不重复补拉（常驻 watch 与 CI 的 `watch --once` 都安全）。
- **实测**：重启后立刻 `repair stale slate 2026-11-04`，该场已变为完赛；全库不再有 `IN_PROGRESS` 行，采样回到 900s（今晚开赛再自动切 120s）。
- **测试**：`test_watch_pending.py` 新增 `has_live_games` 跨日期忽略、`stale_slate` 窗口与节流三个用例。**115 passed**。

### 10.43 2026-11-07 架构切换：Actions 主跑 + 云主机只做 serve

> 来自另一台机器（`nba-quant-bot`）的 8 个提交，本机已 `git pull` 同步。

- **新架构**：
  - GitHub Actions 恢复为主数据源：`odds-refresh` 每 30 分钟 `watch --once`，`refresh` 每天 02:00/08:00 UTC 全量。
  - 云主机（`deploy/`）只常驻 `serve` + 看门狗；watch/guard 不再常驻，避免和 CI 抢数据、重复推送。
  - 静态站发布到 `gh-pages`，`site/` 不再进 main（已加入 `.gitignore`）。
  - The Odds API 额度闸门在 state 文件缺失时回退读 `odds_snapshots` 时间（CI 每次只还原 nba.db）。
- **本机处理**：停掉本地 `watch` + `watch_guard`（避免第三个数据源重复推送/抢额度）；`serve` 保留用于本机查看；`data/odds_api_state.json`、`data/hoops_state.json` 变为未跟踪的运行时文件并保留。
- **注意**：本机 `data/nba.db` 不会自动更新；要最新数据用 `cmd /c "git show origin/data:nba.db > data\nba.db"`（先备份）。`site/` 需要本地静态站时跑 `python -m scripts.export_static --out site`。
- **修复（11-07 09:4x）**：`refresh.yml` 里还留着旧步骤 `Commit static site + API state`（`git add site data/odds_api_state.json data/hoops_state.json`）。`site/` 与两个 state 文件现在都被 `.gitignore` 忽略，`git add` 直接报错 → 后续 `Persist database to data branch` 被跳过。表现：`refresh-and-deploy` 每天 02:00/08:00 UTC 失败、`data` 分支停在旧快照，但 30 分钟的 `odds-refresh` 仍成功（Pages 数据还在）。已删除该步骤，发布只走 Pages artifact。

### 10.44 2026-11-07 本机开启「静默采样」

- **目的**：CI 每 30 分钟（实际 50~80 分钟）一个滚球样本，太稀；本机只做采样，不当发布者。
- **`.env` 改法**（备份在 `data/backup/.env.bak-20261107`）：
  ```ini
  NBAQ_ODDS_API_KEY=
  HOOPS_API_KEY=
  NBAQ_NTFY_TOPIC=
  NBAQ_WEBDAV_USER=
  NBAQ_WEBDAV_PASS=
  NBAQ_WATCH_INTERVAL=900
  NBAQ_WATCH_LIVE_INTERVAL=120
  ```
- **效果**：无比赛 15 分钟一轮；检测到进行中自动切 **120s**。只写本地 `live_odds` / `live_wp`，不推送、不覆盖坚果云、不耗 Odds API / HoopsAPI。
- **实测**：启动即 `notify=off`，7 场进行中 → `live detected → interval 120s`；01:54 与 01:57 两批快照，间隔约 2.5 分钟；日志出现「未配置 NBAQ_ODDS_API_KEY，跳过」「hoops skipped: 429」。
- **代价**：本机预测的共识书源更少（没有 Odds API），Edge/EV 会与 Pages 不一致；数据不会进 `data` 分支。
- **停止**：`powershell -File scripts\watch-ctl.ps1 stop`（未启 watch_guard，不会自动复活）。

### 10.45 2026-11-07 本机看板读取 GitHub 台账（只拉不推）

- **目标**：本机也当看板，显示 CI 结算后的注单，但绝不反向污染云端。
- **`betssync.run(pull_only=True)`**：
  - 只拉 `nbaq/bets.json` + **只读合并** `nbaq/inbox/*.json`（手机导出的片段）；
  - inbox 文件**不 MOVE**（留给 CI，否则 CI 永远看不到）；
  - 跳过 `ensure_folders`、跳过回推、跳过 static 推送。
- **单调更新 `merge_rows`**：同 ref 的云端注单若已结算（won/lost/push），可补齐本地 `open` 的 result/profit/收盘线/CLV；反向（已结算 → open）拒绝。返回新增 `updated` 计数。
- **watch**：改为 `betssync.run(conn, pull_only=True)`；不再每轮跑 `export_static`（本地看板走 API，不需要 site/）。CI 的静态站/台账推送由 workflow 里独立的 `bets-sync --push-static` 负责。
- **本机 `.env`**：恢复 `NBAQ_WEBDAV_USER/PASS`（只读用），`NBAQ_NTFY_TOPIC`、`NBAQ_ODDS_API_KEY`、`HOOPS_API_KEY` 仍为空。
- **手动刷新本机台账**：`python -m app.cli bets-sync --pull-only`（绝不回推）。
- **校验**：本地 21 条 = 云端 21 条，result/profit 零不一致；`/api/bets/analysis` 显示 已结算 21 / 盈亏 −5.36（真实 10 条 −4.05，模拟 11 条 −1.31）。
- **测试**：新增 `tests/test_betssync_pull_only.py`（只拉不推/只读合并 inbox/不 MOVE/不建目录；正常模式仍会 MOVE + 推），`test_betssync.py` 增加单调更新用例。**117 passed**。

### 10.46 2026-11-07 赛时数据时效：自动跟进快照 + 如实标注快照年龄

- **问题**：`gem08166.github.io/nba-quant` 赛时页更新慢。根因不是页面，是**发布频率**：
  GitHub 对公开仓库的 `schedule` 有节流，`*/30` 实测被压到 **约 60 分钟一轮**（03:15 / 02:15 / 18:42 / 17:41…）。
  赛时页面只在打开时读一次静态快照，之后 30s 轮询只重拉 ESPN 比分 → 盘口可能一小时不动，还显示「更新于刚刚」。
- **前端（`static.js` / `live.js`）**：
  - 赛时页每 **60s** 自动跟进快照：走 Pages **条件请求**（`If-None-Match`，304 几乎零流量），不再要求手动点「刷新」；
  - `adoptPayload()` 单调采纳：坚果云 / Pages / APK 三通道版本可能不同，**绝不用更旧的快照覆盖更新的**；
  - 手动「刷新」仍坚果云优先（最新），再回落 Pages；
  - 状态栏如实显示：`比分实时（ESPN）· 盘口快照 N 分钟前`，超过 20 分钟追加「（GitHub 定时任务延迟）」；
  - 无快照时给出明确文案，不再假装实时。
  - 注意：比分/分节比分/胜率曲线本来就走 ESPN 实时接口（约 1s），慢的只有滚球盘口快照。
- **CI**：`odds-refresh.yml` 的 cron 从 `*/30` 改 `*/10`（每次 60-80s，公开仓库不占额度；Odds API 仍有 `NBAQ_ODDSAPI_MIN_HOURS=20h` 闸门，节奏加快不会多耗）。
  GitHub 仍可能压到 20-60 分钟；要做到 5-10 分钟必须用**外部定时器**调 `workflow_dispatch`：
  ```bash
  curl -X POST -H "Authorization: Bearer <PAT>" \
    -H "Accept: application/vnd.github+json" \
    https://api.github.com/repos/gem08166/nba-quant/actions/workflows/odds-refresh.yml/dispatches \
    -d '{"ref":"main"}'
  ```
  PAT 只需 `actions:write`，放到 cron-job.org / UptimeRobot 之类的免费定时器里即可（10 分钟一次）。
- **静态快照年龄来源**：`static.json.generated_at`（UTC），前端按本地时间算差值。

### 10.47 2026-11-07 滚球盘口的真实瓶颈：CI 被好体育 403

- **实测**：GitHub Actions 的 `watch --once` 日志：
  `live_odds skipped: all hao mirrors failed: 403 Forbidden`；`data` 分支快照里 `live_odds` 表 **0 行**。
  即**赛时盘口从来不是「更新慢」，而是 CI 根本抓不到**（本机 IP 可以，Actions 的 IP/ASN 被拦）。
- **修复思路**：本机是唯一能抓滚球盘口的地方 → 本机采、两路分发：
  1. **手机快速通道**：本机每轮（赛中 120s）把 `nbaq/live.json`（只含 `markets{game_id: live_market}`，1-2KB）推到坚果云；
     前端 `static.js::refreshLiveOverlay()` 每 60s 拉取，按 `game_id` 覆盖盘口；
     只覆盖「captured_at 不更旧」的盘口，并按 `captured_at` 在客户端重算 `age_seconds/stale`（本机停推后 5 分钟自动变「已过期」，不会假装新鲜）。
  2. **Pages 通道**：本机 watch 在赛时每 `NBAQ_CI_TRIGGER_MINUTES`（默认 10）分钟用 `workflow_dispatch`
     触发一轮 CI（不受 schedule 限流）；`scripts/export_static.py` 导出前从坚果云拉 `nbaq/live.json`
     合并进 `board.games[].live_market`（>15 分钟视为过期、丢弃）。CI 的 static.json 再推 Pages + 坚果云。
- **令牌**：`NBAQ_GH_TOKEN`（classic `repo` 或 fine-grained `actions:write`），只存在本机 `.env`；
  `scripts/trigger_refresh.py` 是独立 CLI（`python -m scripts.trigger_refresh --dry-run`），watch 复用它的 `trigger_workflow()`。
  失败只打印、不中断采样；`workflow_dispatch` 的用户是仓库所有者，CI 内该环境变量为空 → 不会自我触发。
- **掉线语义**：本机关机/断网 → 15 分钟后 Pages 的盘口被导出逻辑丢弃，手机端 5 分钟后标记过期；
  比分仍由 ESPN 实时提供，页面不会显示"假新鲜"。
- **验证**：本机日志 `live overlay -> webdav: 2 game(s)`、`ci trigger: 已触发 odds-refresh.yml`；
  `nbaq/live.json` 的 `generated_at` 与本机采样同步；`export_static` 打印 `live overlay merged: 2 game(s)`。
- **顺带修复**：分离进程（`scripts/launch_detached.py`）启动 `serve/watch` 时 `sys.stdout=None` 导致秒退——
  `app/cli.py::_ensure_std_streams()` 兜底到 devnull，`tests/test_cli_streams.py` 回归。

### 10.48 2026-11-07 注单导出/导入：同一注单只落一次

- **目标**：手机导出的 JSON、电脑导出的 JSON、台账 JSON 互相导入时，重复注单绝不产生第二条。
- **身份判定（两级）**：
  1. `ref`（数字 id 归一成 `srv-<id>`，与 `bets_payload` 一致；手机本地注单补 `ref=id`）；
  2. 自然键 `natural_key()` = `game_id | market | side | line(3位小数) | placed_at(UTC秒)`。
     换了 ref、毫秒 vs 时区写法、`-2.5` 字符串 vs 浮点，都认得出是同一条。
- **合并规则（单调，绝不降级）**：
  - open ← 已结算：覆盖 result/profit 并补收盘线/CLV；
  - 已结算 ← 已结算（结果相同）：只补空缺的 closing/clv/profit；
  - 已结算 ← open：跳过；
  - 同一批文件里的重复行、无效行：分别计入 `duplicates`/`invalid`。
- **入口**：
  - API：`GET /api/bets/export`（`{schema:"nbaq.bets/1", exported_at, count, bets}`）、
    `POST /api/bets/import`（接受裸数组 / `{bets:[…]}` / `{rows:[…]}`）；
  - CLI：`bets-export --out PATH`、`bets-import --file PATH [--dry-run]`；
  - 前端：收益页「导出台账 / 导入台账」在**两种模式都可用**（API 模式走后端，
    静态模式走 localStorage `LB.importRows`），导入后 toast 明确显示
    「新增 X · 合并 Y · 跳过重复 Z」。
- **导出包容错**：`bets_payload` 的 games/teams JOIN 改 LEFT JOIN——服务端还没 ingest
  那场比赛时注单也导得出（matchup 回退为 game_id），不再整批丢失。
- **测试**：`tests/test_betssync_dedupe.py` 9 个用例（同文件幂等/自然键跨 ref/单调升级/
  已结算补 CLV/批内去重/无效行/包装对象/round-trip/未 ingest 比赛），
  `test_betssync.py` 断言更新；pyproject 显式 ignore 坚果云「冲突」副本。
  **140 passed**。
- **冒烟**：`bets-export`（30 条）→ `bets-import` × 2 全部 `added=0, duplicates=30`；
  `POST /api/bets/import` 同样幂等。

### 10.49 2026-11-07 台账「— / 裸 game_id」修复：缺失 slate 补 ingest

- **现象**：台账里 5 条注单显示「比赛日 — · 401909937」。
- **根因**：这些比赛（401909936 PHX@ORL、401909937 GS@MIA）属于 **2026-11-05 slate**，
  而 11-05 那天 CI 的 data 分支持久化正好坏掉（09:39 才修好），整个 slate 从未入库。
  注单还在（导出/导入链路没丢），但 `bets LEFT JOIN games` 全是 NULL → 日期/对阵都显示不出来。
- **即时修复**：按注单 `placed_at` 推断缺失日期，`ingest_date('2026-11-05')` 补拉（2 场，皆 FINAL）。
  注单与比赛重新接上；`bets-sync --pull-only` 后云端 `ledger_updated=5` 同步。
- **长效兜底（`watch.py`）**：新增 `_missing_slate_days()` / `_repair_missing_slates()`——
  每轮检查「有注单但 games 缺行」的比赛日并补 ingest。现有 pending-day 扫描只看已入库
  比赛（JOIN games），盖不住这种缺行情况。CI 的 `--once` 也会走这一兜底。
- **测试**：`tests/test_watch_missing_slate.py`；**142 passed**。

### 10.50 2026-11-07 台账按比赛日分组 + 注单编辑

- **台账分组**：`renderLedger` → `ledgerByDate()`——真实/模拟两大节内按比赛日分组
  （日期倒序，组内按记录时间倒序），组头显示日期 + `结算数/条数 · 盈亏小计`；
  没有日期的归「未知日期」。表格去掉重复的比赛日列。
- **注单编辑**：每行末尾「编辑」按钮 → 浮动面板（与记一笔同款交互）：
  - 未结算：可改 市场/方向/盘口/赔率/注额/备注/结果（market-side 联动校验）；
  - 已结算：只允许 结果/盈亏/注额/备注（盘口/赔率锁定，保护结算口径）；
  - 手动标记结果没给盈亏时按 注额×赔率 自动算；改注额按比例重算已结算盈亏；
  - 改回「未结算」清掉 closing/CLV；删除仅限未结算；
  - 身份：API 行用主键 `id`（`ref` 的 `srv-<n>` 只是别名——手机合并来的注单
    ref 数字 ≠ 行 id，不能当主键）；静态模式本地注单直接改 localStorage，
    服务端注单静态只读（等快照覆盖）。
- **API**：`PATCH /api/bets/{id}`（`BetPatch`，服务端字段级校验 + 单调保护）；
  `DELETE` 已有（仅 open）。
- **修复**：编辑面板在「已结算服务端注单」上崩掉（be-delete 按钮不渲染时
  `addEventListener` 直接 TypeError，save/cancel 也没挂上）→ `?.addEventListener`。
- **测试**：`tests/test_bet_edit_api.py` 9 用例（临时库 + `dependency_overrides`，
  不碰真实 DB）。**151 passed**。
- **端到端**：本地 serve 验证 分组渲染 / 面板打开 / stake 2.0→3.0（profit 2.85 自动
  重算）→ 保存 → DB 落库 → 再改回。

### 10.51 2026-11-07 注单删除：未结算 confirm、已结算输入确认文本

- **后端**：`DELETE /api/bets/{id}` 加 `?force=true`——未结算直接删；
  已结算需要 force（破坏历史样本要显式确认），返回 `deleted_ref` 便于审计。
- **前端**：编辑面板的「删除」按钮现在**所有可定位的注单都显示**（红色 danger 样式）：
  - 未结算 → 普通 `confirm()`；
  - 已结算 → `prompt()` 要求输入「删除」两字才执行（防误触，注明影响统计）；
  - 无身份的旧导出注单仍不可删。
- **静态模式**：本地注单直接删 localStorage；服务端注单只读（删除也被拦，
  等下一轮快照自然恢复——静态快照是权威）。
- **验证**：`test_delete_open_only` 更新（400 → force 200）；本地实测删除
  已结算 #20：prompt 文案正确、30→29 条、DB 确认消失。**151 passed**。

### 10.52 2026-11-07 编辑面板盈亏实时计算

- **问题**：编辑注单时改注额/赔率/结果，盈亏框不会跟着算，容易存出口径不一致的数据。
- **修复**（`openBetEditPanel`）：
  - 盈亏框下方加实时提示：`按公式应为 +2.85 · 与你填的一致`；手填了不一致的值会显示
    `你填的差 +4.00`（防止误存）；
  - 盈亏**留空时**改注额/赔率/结果 → 自动回填计算值（所见即所得）；
  - 保存时盈亏留空 → 前端直接带上公式值（`stake×(price−1)` / `−stake` / `0`），
    与后端口径一致，不再依赖后端兜底。
- **验证**：面板实测改注额 3.0 → 自动 +2.85；结果改 lost → 自动 −3.00；
  手填 1.00 提示差值 +4.00。**151 passed**（纯前端改动，API 无变化）。

### 10.53 2026-11-07 复盘页信号标注：可下注 vs 阀门拦下的观察项

- **核实结论**（11-04 至今 39 组聚合信号，按 `merge_signal_versions` 口径）：
  | 口径 | 组数 |
  |---|---|
  | `bettable_ever=True`（任一版本通过阀门） | **5** |
  | 阀门拦下（版本里 bettable=False 且有原因） | **26** |
  | 无 bettable 字段（11-04 闸门上线前的旧 schema） | **8** |
  边级别（未聚合）总计 1130 条 signal 边：bettable=True 260 条；
  拦下原因分布 = 软书最优价 772（smarkets 275 / hao-tiyu 233 / betway 93 / 1xbet 73 / unibet 11 /
  其余混合）+ 共识书源不足 261（0家130 / 2家101 / 1家30）。
  **复盘页大多数信号并不是可下注信号**——之前 `bettable_ever ? "可下注" : gated ? "观察" : ""`
  把旧 schema 的 8 组显示成没有标注（看似可下注），且"观察"不区分原因。
- **改动**（`live.py::merge_signal_versions`）：
  - 聚合组新增 `reasons`（bettable_note 计数）、`n_bettable`（通过阀门的版本数）、
    `schema_old`（存在无字段版本）；
  - 新增 `_bettable_label()`：`可下注` / `旧数据(无闸门)` / `观察·软书<书名>` /
    `观察·仅N家书源` / `观察·分歧` / `观察`，输出到 `bettable_label` 字段；
  - 前端 `postCard`：`可下注` 绿色加粗，其余灰色；hover 提示含
    `其中 N 个版本通过阀门`。
- **测试**：`tests/test_signal_label.py` 6 用例。**157 passed**。
- **效果**：复盘页现在如实区分"当时真能下的"（5/39）和"只是观察"（34/39），
  统计信号 ROI 时不会再把观察项误当可下注信号。

### 10.54 2026-11-07 信号模拟按可下注口径重新回填

- **背景**：旧回填（11 条模拟注单）用的是"signal=True 全量"口径——其中大部分当时
  阀门不会放行（软书价/书源不足）。复盘页核实后（10.53），信号模拟应该回答
  "跟单可下注信号值不值"，所以按阀门口径重填。
- **`backfill_bets.py --bettable-only`**：
  - `_select_signals()` 增加 bettable 过滤：只取 `bettable=True` 的边；
    同一信号取**首个通过阀门的版本**（模拟"阀门放行才下注"）；
  - 11-04 闸门上线前的旧 schema 信号（无 bettable 字段）**排除而非假设**——
    无法判定就不假装能判定（8 组旧信号不参与）；
  - 备注以「回填 可下注」开头（区分于旧的「回填 赛前信号」）；
  - `--replace` 先删 `note LIKE '回填%'` 再重填。
- **口径对比（1u/注）**：
  | 口径 | 注数 | 胜/负 | 盈亏 | ROI |
  |---|---|---|---|---|
  | 旧：signal 全量（含观察项） | 11 | 5/6 | −1.31 | −11.9% |
  | 新：仅 bettable（重放阀门） | 5 | 4/1 | +4.07 | **+81.5%** |
  其中 4 条与真实注单同键（当时确实跟了），回填去重跳过；实际入库 1 条
  （401909930 total/over 218.5 @1.91 → 胜 +0.91）。
  ⚠️ 样本极小（5 条），+81.5% 无统计意义，只说明阀门方向的样本质量更好。
- **云端同步**：本地台账已推坚果云（pushed=true），CI/手机下一轮拉取。
- **测试**：`tests/test_backfill_bettable.py` 3 用例（无字段/False 排除、
  首个通过版本入选、bettable_only=False 保持旧口径）。**160 passed**。

### 10.55 2026-11-07 台账清空功能（双重确认 + 自动备份）

- **API**：`POST /api/bets/clear`（`{scope, confirm}`）：
  - `scope="all"` + confirm="CLEAR"：删除全部注单（额外前端 confirm 二次确认）；
  - `scope="backfill"` + confirm="回填"：只删 `note LIKE '回填%'` 的模拟注单
    （重新回填前清样本用）；
  - **清空前自动备份**到 `data/backup/bets-clear-<ts>.json`（`nbaq.bets/1` 完整形状，
    可直接 `bets-import` 找回）；
  - 确认文本不符 → 400。
- **前端**：收益页工具栏新增「清空…」（红色 danger）→ 浮动面板选范围 + 输确认文本；
  静态模式只清本机 localStorage（服务端注单等快照），提示先导出。
- **CLI**：`bets-clear [--backfill-only] [--yes]`，同口径备份。
- **顺带修复**：`normalize_refs` 在 ref 唯一索引下可能撞 UNIQUE（清空重填后
  ref='srv-<id>' 已存在）导致整轮同步崩溃 → 改为 `NOT EXISTS` 防御，跳过占用行。
- **验证**：`tests/test_bets_clear_api.py` 4 用例（确认文本/仅回填/全部/备份落盘）；
  端到端实测清空回填组（11 条备份落盘、统计卡归零）→ 重新 `--bettable-only` 回填
  1 条 → 台账推云。**164 passed**。

### 10.56 2026-11-09 代码维护检查（修 6 个问题）

- **健康快照**：serve/watch 正常；slate 11-02…11-09 全部入库（11-09 8 场）；31 条注单
  全部结算；`data` 分支快照 09:00Z、Pages 09:00Z；DB 29MB、日志 0.1MB、备份 7×24MB。
- **① 缺 slate 兜底从未真正生效**：`_repair_missing_slates` 调 `ingest(conn, day)`，
  但 `service.ingest_date(slate_date)` 只吃日期字符串 → 每次都抛异常并被 except 吞掉。
  改为 `ingest(day)`，测试补上签名断言。
- **② 缺 slate 日期推断偏一天**：原来 `substr(placed_at,1,10)`（UTC），凌晨 00:00–05:00Z
  的注单会指向后一天。改用 `date(placed_at,'-5 hours')` 近似 ET。
- **③ 本机盘口覆盖层每轮白打 ESPN**：`live_overlay` 走 `live_board`（每场 summary + sleep）。
  改为只查 `games` + `live_market_snapshot`，零网络请求。
- **④ ref 冲突会让同步崩**：`bets.id` 是普通 rowid，删除后复用，历史 `srv-53` 可能已属于
  id=37；`normalize_refs` 撞 UNIQUE 直接抛错。改为两遍：正常补 `srv-<id>`，冲突行退
  `srv-<id>-x`；补测试。回填脚本插入后也补 ref（之前留 NULL）。
- **⑤ 日志无轮转 + Tee 脆弱**：`watch.log` 只增不减（README 声称会滚动但代码没有）；
  Tee 在文件打不开时直接崩（曾因坚果云锁定 read-only 导致 watch 起不来）。
  新增 `_rotate_log`（5MB → .1/.2/.3），Tee 打不开时降级为只写 stdout。
- **⑥ 清理**：删除 56 个坚果云「冲突」副本（`app/web` 里的会被 export 带进发布目录）；
  `export_static` 加 `ignore_patterns("*冲突*")`；pytest 用 `conftest.collect_ignore_glob`
  替代非法的 `ignore` 配置项（警告消失）；删除 17 处未使用 import；`predict.py` 去掉 BOM；
  把死配置 `BETTABLE_PRICE_OUTLIER` 接入 `_robust_pair_stats(tol=...)`（默认值不变）。
- **结果**：**165 passed**（1 个仅 starlette 弃用警告），compileall 通过。

### 10.57 2026-11-09 删除墓碑：清空/删除必须跨设备生效

- **问题（维护时实测）**：本机清空回填注单后，`bets-sync` 的 pull 阶段又把云端台账里的
  旧注单**合并回来**（日志 `ledger_merged: 10`）。即「清空」只对本地生效，CI/其他设备
  一同步就复活；CI 的 data 分支 DB 也还会把它们导出到 Pages。
- **方案：删除墓碑 `nbaq/deleted.json`**（`{schema, updated_at, refs[]}`，上限 1000）：
  - `betssync.record_deletions(refs)`：并集写入（API 清空/单条删除、CLI 清空都调用）；
  - `betssync.apply_deletions(conn, refs)`：**合并之后**统一删除（inbox/台账先合并，
    墓碑最后生效，手机重新导出的已删注单也不会复活）；
  - 本机 `pull_only` 与 CI 的 `watch --once` 都会应用墓碑 → CI DB 同步删除、
    静态导出/数据分支不再带回。
- **验证**：清空 12 条回填 → 墓碑 12 条 → 重新回填 1 条可下注 → 本地/云端 20 条（1 条模拟）；
  再触发 CI 后 Pages 也是 20 条、旧「回填 赛前信号」全部消失。
- **CI 补齐**：`refresh.yml`（每日两次）原本完全不跑 betssync → 它的导出会带旧注单。
  在恢复 DB 后加 `bets-sync --pull-only`（合并云端台账 + 应用墓碑，不回推）。
- **手机端补齐**：`LB.davSync()` 现在也会拉 `nbaq/deleted.json`，把本机已被删的注单
  一并移除，否则手机一推又复活（toast 显示「按云端墓碑删除 N 条」）。
- **服务端兜底**：`merge_rows(..., tombstones=…)` 在合并阶段直接跳过墓碑 ref
  （返回 `blocked` 计数）——旧版手机把已删注单重新推到云端也复活不了。
- **测试**：`tests/test_betssync_tombstones.py` 4 例（按 ref 删除幂等 / 合并阶段拦截 /
  run 先合并后删 / 墓碑并集与持久化）。

### 10.58 2026-11-09 模拟注单自动化：赛前先填 + 赛后兜底

- **需求**：每场比赛结束后都要有模拟单；更好的做法是赛前先填（不做事后回填，
  避免后视偏差）。
- **`app/jobs/simulate.py`**：
  - `ensure_sim_bets(conn, slate)`：**赛前先填**——`collect_signal_items(bettable_only=True)`
    里每条可下注信号立刻记 1u 模拟注单（当时报价、`result=open`），比赛结束后由
    `settle` 正常结算；ref = `sim-<game|market|side|line 的 md5>`，CI 与本机各自先填
    也只会落一条；墓碑里的 ref 不再生成（用户清空后不会自动长回来）。
  - `backfill_finished(conn, days=3)`：**赛后兜底**——最近 3 天已完赛但漏记的可下注
    信号补成已结算模拟单（覆盖 CI 停摆/本机关机）。
  - 备注统一以「模拟」开头；`settle.bet_kind` 与前端 `lbKind` 都把它归到模拟组。
- **回填口径修正**：`backfill(sim_only=True)` 只把「回填/模拟」注单当作已存在——
  真实注单不再挡住模拟样本（否则跟着信号下过的比赛会从模拟统计里消失）。
- **watch**：predict 后先填、settle 后兜底（兜底 30 分钟一次）。
- **墓碑一致**：兜底回填也用 `sim-<hash>` 作为 ref，并跳过墓碑——用户清空模拟单后
  不会被下一轮兜底自动长回来。
- **实测**：本地先填今日 0 条（今天 0 个可下注信号）；7 天兜底补 4 条
  （3 胜 1 负，+2.66u），台账 20 → 24 条（真实 19 + 模拟 5）；重复执行 `inserted=0`。
- **测试**：`tests/test_simulate.py` 6 例（先填幂等/墓碑保护/ref 稳定/分类/
  兜底稳定 ref/兜底墓碑）。**175 passed**。

### 10.59 2026-11-09 默认注额统一为 2

- 前端：自定义记一笔（`cb-stake`）、滚球记一笔（`lm-stake`）、信号「记一笔」
  （`mb-stake`）与信号行内注额输入（`data-stake`）默认值 `1 → 2`。
- 后端：`simulate.ensure_sim_bets(stake=2.0)`、`simulate.backfill_finished(stake=2.0)`、
  `scripts/backfill_bets.backfill(stake=2.0)` 与 CLI `--stake` 默认值 `1 → 2`。
- 已存在的模拟注单保持原注额（不改写历史）；新产生的模拟/真实注单默认 2u。

### 10.60 2026-11-09 时间统一北京时间

- **前端**：`fmtTime` / `fmtDayTime` / `fmtSignalTime`（app.js）、`hm()` 与状态栏「更新于」
  （live.js）全部显式 `timeZone: "Asia/Shanghai"`——不再跟随设备时区；
  「数据已是最新」提示也改成北京时间。
- **推送**：`notify._fmt_beijing()`（固定 UTC+8，避免 Windows 缺 tzdata），
  `format_signal` 的开赛时间改为 `11-10 11:30（北京时间）`，不再是原始 `...T03:30:00Z`。
- **保持不变**：比赛日（`slate_date`）仍是 NBA 的 ET 赛程日，作为筛选/分组键不改；
  页面上所有**具体时刻**（开赛、预测、信号、更新时间）均为北京时间。
- **测试**：`tests/test_notify_time.py` 3 例（UTC→BJT/空值/推送文案）。**178 passed**。

### 10.61 2026-11-09 真实注单重复清理 + 防重复

- **现象**：GitHub 台账 44 条（真实 19 + 模拟 25），用户反馈有重复。
- **成因**：
  1. 同一笔真实下注被手机和 PC 各记一次（ref 不同、`placed_at` 差几分钟），
     自然键按精确时间匹配不到 → 真实组出现两条；
  2. 模拟单与真实单指向同一信号 → 两个分组各一条（设计内重叠，保留）。
- **清理**：新增 `scripts/dedupe_bets.py`（默认预览，`--apply` 执行）：
  同场/同市场/同方向/同线 + 赔率差 ≤0.02 + 下注时间差 ≤48h 视为同一笔，
  保留注额最大的，删除其余（先备份 `bets-dedupe-<ts>.json`，并写墓碑）。
  实测删除 2 条（401909925 @1.88 的 1u、401909293 @1.95 的 2u），
  台账 44 → 42（真实 17 + 模拟 25）；401909937（1.98 vs 1.87）视为两笔保留。
- **防复发**：`betssync._find_similar_real()`——真实注单导入时按「同盘口 +
  赔率差 ≤0.02 + 时间差 ≤12h」识别为同一笔，直接跳过；模拟/回填不参与此匹配。
- **测试**：`tests/test_betssync_real_dedupe.py` 4 例（跨设备重复/不同赔率不合并/
  时间差过大不合并/模拟与真实不互相吞并）。**182 passed**。

### 10.62 2026-11-10 模拟单只在收益页显示 + 同场同市场只记一次

- **展示范围**：模拟/回填注单只出现在「收益」页（真实/模拟两个分组）；
  赛前看板卡片、赛时卡片、赛后复盘的注单 chip 与统计一律过滤掉模拟单
  （`app.js::isSimBet`、`live.js::gameBetsOf`），避免和真实下注混淆。
- **只记一次**：模拟单身份从 `sim-<game|market|side|line>` 改为 **`sim-<game|market>`**——
  盘口漂移（214.5→215.5、218.5/218.0/219.0）不再重复记一条。
  `ensure_sim_bets` 与 `backfill_finished` 都先用 `(game_id, market)` 检查是否已有模拟单，
  旧 ref 的历史记录也能挡住新记录。
- **清理**：`scripts/dedupe_bets.py --sim --apply` 按 `(game, market)` 保留最早一条，
  删除 3 条盘口漂移产生的重复并写墓碑（含新式 `sim_ref`，防自动补回）。
  模拟组 33 → **30**（全部按 game+market 唯一）。
- **清空联动**：API/CLI 清空模拟单时，除删除行的 ref 外还墓碑 `sim_ref(game, market)`，
  清空后不会被自动重新补单。
- **测试**：`tests/test_simulate.py` 增至 7 例（ref 市场级/旧 ref 也能挡住重复）。
  **183 passed**。

### 10.63 2026-11-10 从 333体育导入近 7 天真实注单

- **来源**：内置浏览器登录 333体育 → `/history/order` 的 API 响应（`settlement.data`），
  导出 `data/333-bets.json`（27 单，0 串关）。
- **`scripts/import_333_bets.py`**：
  - ah→spread / ou→total / ml→moneyline；h→home / a→away / ov→over / ud→under；
  - 欧赔直接入库、注额=ante、盈亏=netWinAmount、结果按盈亏正负；
  - 球队中文全名 → 缩写按**后缀**匹配（修掉「菲尼克斯太阳」被「尼克斯」抢走）；
  - kick（北京时间）→ ET 比赛日 → 按 slate + 对阵找 `game_id`；
  - ref=`hao-<orderId>`，重复导入幂等；`--replace-manual` 删除之前手动记的同一笔
    （盘口差 ≤0.5 / 赔率差 ≤0.15 / 时间差 ≤24h），先备份 + 写墓碑。
- **导入侧旁路**：`merge_rows` 对 `hao-` 前缀的 ref 跳过「12h 同笔」启发式，
  因为平台订单号就是唯一事实（避免把同场同盘口的两张真实订单误合并）。
- **结果**：真实 17 → **27**（删除 17 条手动重复 + 导入 27 条平台订单），
  模拟 30 不变；台账 **57**。真实组投入 63u、盈亏 **−6.50u**、ROI −10.3%，
  与平台 `totalNetWin -6.5` 完全一致；精确重复 0 组。
- **测试**：**183 passed**。

### 10.64 2026-11-10 修复：墓碑必须先删再合并

- **现象**：333 导入后本地/云端 57 条，但 Pages/data 分支只有 56 条，缺
  `hao-261104124044-vtK34T`（森林狼 @ 火箭 胜负客 @3.05）。
- **根因**：`betssync.run()` 先合并台账、后应用墓碑。被删除的手动注单
  `srv-7` 与平台订单**自然键完全相同**（同一秒下注、同盘口同价），合并阶段
  把平台订单当成重复跳过；随后墓碑才删掉手动单 → 两条都没了。
- **修复**：墓碑改到合并**之前**执行（合并后再兜底删一次，计数累加）。
  平台订单因此能正常落库。
- **测试**：新增回归用例（墓碑行与平台订单同自然键 → 平台订单必须保留）。
  **184 passed**。

### 10.65 2026-11-10 333 订单导入器支持原始 API 响应 + 未结算单

- `scripts/import_333_bets.py` 的 `normalize_payload()` 自动识别三种输入：
  1. **原始 API 响应** `{data:{settlement:{data}, unSettlement:{data}}}`（今后浏览器里
     保存整个响应体即可直接导入；`unSettlement` 以 `result=open` 入库，赛后自动结算）；
  2. 原始订单数组（带 `gameContent.detail`）；
  3. 之前导出的紧凑数组。
- `to_bet()` 支持 open 单（profit=None），`merge_rows` 的单调更新会等赛后结算补结果。
- 球队匹配改为**后缀优先**（`菲尼克斯太阳` 不再被 `尼克斯` 抢走）。
- 测试：`tests/test_import_333.py` 5 例。**189 passed**。

### 10.66 2026-11-10 333 体育成为真实注单唯一事实源

- **策略**：`import_333_bets.py` 默认 `--authoritative`：
  1. 替换与平台订单重复的手动转记；
  2. 删除「本次快照窗口内、但不在快照里」的**已结算**真实注单（备份 + 墓碑）；
  3. 未结算真实注单不删（快照可能不含未结算区）；模拟/回填不参与。
  只增不删时用 `--no-authoritative`。
- **窗口**：本次快照 betTime 的 min/max ±12h；若原始响应还有 `paging.nextCursor`
  （未取完），不删 `hao-` 订单，避免分页截断误删。
- **实测**：以 27 条订单为准，清理 0 条额外记录（当前真实注单已经全部来自 333）。
- **测试**：`find_prunable()` 用例（窗口内额外单删除 / 窗口外保留 / open 保留 /
  模拟保留）。**190 passed**。

### 10.67 2026-11-10 重建台账 + 网页端「清缓存」

- **一次性重建**：`scripts/reset_bets.py`（默认预览，`--apply` 执行）：
  - 删除全部注单（真实 + 模拟），先备份 `bets-reset-<ts>.json`；
  - 重写墓碑：保留模拟单 ref + `sim_ref(game, market)`（旧模拟不复活），
    **移除所有 `hao-` 墓碑**（允许重新导入 333）。
- **执行**：清空 59 条（真实 27 + 模拟 32）→ 导入 333 的 27 条 →
  台账只剩 **27 条真实**（0 模拟），盈亏 −6.50u，已推云端。
- **网页端「清缓存」**：顶栏新增按钮——注销 Service Worker、删除 CacheStorage、
  清 sessionStorage 后硬刷新；保留 localStorage（本机注单、主题、坚果云配置）。
  实测点击后缓存清空、页面重载正常。

### 10.68 2026-11-10 台账日期改北京口径 + 清缓存覆盖 HTTP 缓存

- **问题**：收益页台账按 `slate_date`（ET 比赛日）分组，北京 11-09 下的 6 场比赛
  被归到「11-08」，看起来「9 号只有 1 条」。
- **修复**：`bets.js::ledgerDayLabel()` 用 `bjSlateLabel()` 把 ET 比赛日 +1 天显示为
  `11/09 周一（北京时间）`；累计收益曲线横轴同样做 +1 换算。
  实测分组：11/10 1 条、**11/09 6 条**、11/08 3 条、11/07 7 条、11/06 4 条、11/05 6 条。
- **静态脚本缓存**：serve 端中间件对 `/static/*.js|css` 也加 `Cache-Control: no-cache`
  （之前只有 HTML/SW）；「清缓存」按钮额外用 `fetch(src, {cache:"reload"})` 重抓
  脚本/样式，解决浏览器 HTTP 缓存里残留旧 JS 的问题。
- **缓存版本**：SW v36。

### 10.69 2026-11-10 「清缓存」升级为清理面板（可选清本机注单）

- 顶栏「清缓存」不再直接 confirm，而是打开面板，两项独立勾选：
  1. **浏览器缓存**（默认勾选）：Service Worker、CacheStorage、sessionStorage，
     并用 `cache:"reload"` 重抓脚本/样式，解决 HTTP 缓存旧 JS；
  2. **本机注单（N 条）**：删除 localStorage `nbaq:bets:v1`——只影响当前浏览器，
     **不动云端台账、data 分支 DB、333 导入记录**；没同步的注单会永久丢失，
     执行前二次确认。本机 0 条时复选框禁用。
- 实测：面板正确显示 2 条测试注单 → 执行后 localStorage 清零、缓存清空、页面重载。
- **缓存版本**：SW v37。

### 10.70 2026-11-10 二次拉取 333（新增 4 条）+ 平台结果优先

- 重新拉取：已结 31 笔 + 未结 1 笔（共 32，其中 1 笔串关跳过）。
- 导入：新增 4 条（3 已结算 + 1 未结算），其余 27 条按订单号跳过；
  台账 **31 条真实**（30 结算 + 1 open），投入 69u、盈亏 −1.28u。
- `merge_rows`：`hao-` 订单在两边都已结算但结果/盈亏不一致时，以 333 平台结果为准
  （本地自行结算可能早于平台更新，平台是权威）。补回归用例。
- `data` 分支 `bets.json` / Pages 同步更新为 31 条。**191 passed**。

### 10.71 2026-11-10 时间口径统一（DST + 北京日期）

- **新增 `app/timeutil.py`**：唯一时间源
  - `EASTERN = ZoneInfo("America/New_York")`（真实夏令时）、`BEIJING = Asia/Shanghai`；
  - `eastern_date()` / `current_slate_date()` / `beijing_slate_date()` / `today_beijing()` /
    `fmt_beijing()`；`tzdata` 加入依赖（Windows 必需）。
- **修掉的混乱点**：
  1. `app/dates.py` 原来固定 UTC−5 → DST（3–11 月）比赛日会错一天；改用真实 ET。
  2. `hao.py`、`theodds.py`、`compare_books.py` 里 `- 5*3600` 的 ET 换算同样改为真实 ET。
  3. `simulate.backfill_finished` 用 `date.today()`（服务器时区）→ 改为 ET 比赛日窗口。
  4. `bets-export` 默认文件名用 `date.today()` → 北京日期。
  5. 前端 `isoToday()` 跟设备时区 → 固定北京今天；`bjToSlate()` 改为 Intl 真实 ET 换算
     （不再手写 −1 天）。
  6. **前端日期漂移 bug**：`/api/games` 返回 ET 比赛日，前端却直接赋给北京口径的
     `state.date`，下一次请求又减一天（越刷新越往前）。现在统一 `slateToBjDate()` 回转；
     注单跳转、赛后复盘「跳到最近完赛日」、自动跳日期也都用同一换算。
  7. 新增注单时 `slate_date` 不再直接写北京日期，统一写 ET 比赛日。
- **口径文档**：存储用带时区 ISO；`slate_date` = ET 比赛日；展示时刻=北京时间；
  收益/复盘的「比赛日」= ET + 1 天（北京）。
- **测试**：`tests/test_timeutil.py` 6 例（DST 边界/北京换算/当前比赛日）。**197 passed**。
- **环境坑**：`.venv` 在坚果云同步目录里，`tzdata` 被同步成 `.nssyncsc` 残缺文件 →
  `ZoneInfo` 找不到时区；已强制重装 `tzdata==2026.6`。

### 10.72 2026-11-10 按信号下真实注单 5 笔（333）

- 目标：`site/data/static.json` 里 slate 2026-11-10 的 5 条 `bettable` 信号，各 2u、接受赔率变化。
- 实际成交（333 平台，单注，欧洲盘/早盘）：
  | 比赛 | 市场 | 333 成交 | 信号原值 | 单号 |
  |---|---|---|---|---|
  | 凯尔特人 @ 76人 | 让分 客 | -1.5 @1.98 | -1.5 @1.99 | `261110052527-S8Rh99` |
  | 热火 @ 爵士 | 胜负 主 | 爵士 @4.00 | @4.50 | `261110052605-1vrJec` |
  | 热火 @ 爵士 | 大小 大 | 228.5 @1.93 | 228.5 @1.95 | `261110052620-GRSbeE` |
  | 魔术 @ 国王 | 大小 大 | 221.5 @1.90 | 222.0 @1.93 | `261110052630-fLM1bu` |
  | 雷霆 @ 开拓者 | 胜负 客 | 雷霆 @1.69 | @1.82 | `261110052637-vUaQhh` |
- 5 笔全为 `result=open`，未结总额 10u；余额 86.99 → 76.99 CNY。
- **模拟单去重规则（新增）**：`simulate.ensure_sim_bets` 增加 `_has_real()` —— 同场同市场
  已有真实注单就不再生成模拟单；同时一次性删掉已与真实注单重复的 5 条模拟单并写墓碑
  （保留 1 条没有真实对应单的 `sim-e7aedc3d41a1`）。
- **踩坑**：333 的赔率按钮不响应 `dispatchEvent(click)`（框架把 handler 挂在
  `el.$$click` 上，只认真实指针事件）→ 直接调用 `el.$$click(new MouseEvent("click"))`
  才能加注；投注单底部是自定义数字键盘，点完「投注」直接成交。
- 抓单：hook `XMLHttpRequest`/`fetch` 的 `/orders/sport`，点「已结 / 未结」两次，
  合并成 `{data:{settlement:{data:[]},unSettlement:{data:[]}}}`；页面 POST 到本机
  8010 接收器落 `data/333-bets.json`，再跑 `import_333_bets --apply`（权威模式）。

### 10.73 2026-11-11 推送去重口径修正（同场/同市场/同方向只推一次）

- **症状**：手机上一串看起来一模一样的推送，只有赔率不同。`notifications` 表可复现：
  `401909925 spread away -3.5` @1.94 → @1.93 → @1.885 三次；
  `401909930 moneyline away` @3.55 → @3.41 → @3.40 → @3.35 四次。
- **根因**：`send_new_signals` 的去重键是 `(game, market, side, line, price)` 精确匹配，
  赔率每 10 分钟一轮的刷新抖一下就当成新信号；盘口小幅漂移（233.5→233.75）同理。
- **修正**：身份改为 **`(game_id, market, side)`**，赔率/盘口不再参与去重；同一批
  `items` 内的重复也一并折掉。不同方向（over/under、主/客）仍是不同注单，各推一次。
  `notifications` 仍记录首次推送的 line/price 作为审计。
- **测试**：`tests/test_notify_dedupe.py` 5 例（价格抖动、盘口漂移、反向、换市场、批内重复）。
  **202 passed**。
- 注：CI 的 `odds-refresh-light` cron 实为 `*/10`（注释写 30），去重修好后高频轮询
  不再产生重复推送，仅让首次合格信号更快送达。

### 10.74 2026-11-11 赛后复盘两个前端 bug（跳转 +1 天 / 「主胜方向」误导文案）

- **背景**：用户问「模型预测主胜了为什么推送客胜信号」。排查结论：
  ① 模型对 热火@爵士 预测的是**客胜**（pred_margin=-7.6 是主队口径，home_win_prob=30.9%），
  实际热火赢 6 分，方向确实命中；② 推送的信号是**主队爵士** ML @4.2→4.5（推送 4 次是
  10.73 修掉的去重 bug），用户 333 注单 `betOn=h`（爵士 @4.00）与信号同方向；
  ③ 「模型看好热火却推爵士」是价值逻辑：模型给爵士 29% 胜率 > 市场 4.2-4.5 隐含的 ~23%，
  信号赌的是定价错误，不是胜负预测。④ 用户页面显示「客 @4.00」无法用任何已提交的
  代码+数据组合复现（全链路 side=home；当前线上渲染「爵士 @4.00」/「主 @5.25」），
  判定为浏览器缓存旧版 JS/数据，清缓存即可。
- **bug 1（已修）**：`live.js jumpToLastFinished` 静态分支把 history 键换算成北京日期后，
  又将北京日期喂给 `slateToBjDate()`（它期望 ET 日期）→ 多 +1 天，跳到完赛日的下一天
  （空页面）。board 翻到 ET 11-11 后必现。修复：比较与赋值都直接用北京日期，
  toast 标签用 `bjSlateLabel(bjToSlate(target))` 回推。node 模拟验证三种初始日期均命中完赛日。
- **bug 2（已修）**：赛后复盘 meta 的「主胜方向 ✓ 对」会被读成「模型预测主胜」。
  改为「模型方向 客胜 ✓ 对」并补充「模型主胜 31%」，直接写明方向与概率。
- **测试**：pytest 202 passed（含 test_js_syntax）；前端跳转逻辑用 node 模拟验证。

### 10.75 2026-11-12 权威导入误删窗口外注单（修剪口径改用结算时间）

- **症状**：11-12 抓单后导入器删除 `hao-261104223747-xxAE3y`（11-05 10:37 下的滚球
  大小分 224.5 @2.01）并写墓碑，但平台并没有取消这笔单。
- **根因**：`find_prunable` 的修剪窗口用快照内**下注时间** ±12h 推算。而 333「近 7 日
  已结」按**结算时间**过滤：这笔单 11-05 就结算了，11-12 抓单窗口从 11-06 起，
  快照里自然没有它 → 被误判为「平台已删除」。每天抓单都会误删更早的合法注单。
- **修复**：`_compact_order` 透传 `payoutTime`；`to_bet` 记录 `_payout_time`；
  `find_prunable` 窗口下界改用 `min(payoutTime) - 12h`（缺失时退回旧口径）。
  新增测试 `test_prune_window_uses_payout_time_not_bet_time`。
- **恢复**：被误删单从 `data/backup/bets-333-pruned-*.json` 插回，云端墓碑已移除；
  本地/云端台账 50 条（真实 46 = 40 已结 + 6 未结，模拟 4）一致。
- **测试**：203 passed。

### 10.76 2026-11-12 全量体检（依赖 / 导入 / 数据 / 网络重试）

- **模块导入扫描**：app+scripts 共 57 个模块，唯一失败 `scripts/backfill_closing`
  （`sbrscrape` 空壳）。根因是 `.venv/Lib/site-packages` 被坚果云同步改名成
  `*.nssyncsc`（2679 个 0 字节残留、2671 个原文件丢失）。已 `pip install
  --ignore-installed sbrscrape==0.0.12` 修复并清理残留；`.venv` 应排除在坚果云同步外。
- **依赖声明**：`sbrscrape` 之前只出现在脚本 import 里、未在 pyproject 声明；
  新增可选依赖组 `sbr = ["sbrscrape>=0.0.12"]`，脚本缺依赖时给出可执行的安装提示。
- **网络重试**：watch 日志出现 `betssync failed: The read operation timed out`
  （坚果云瞬时超时导致该轮台账同步丢失）。`webdav.get_text/list_files/put_text`
  统一加 `_retry()`（3 次、0.8s 线性退避，只重试超时/传输错误，状态码错误不重试）。
- **数据体检**：SQLite integrity/foreign_key 均 ok；注单无孤儿、无重复 ref；
  墓碑与台账无冲突；已结算单 profit 齐全；时区口径抽查一致。
- **测试**：新增 `tests/test_webdav_retry.py` 3 例，**206 passed**。

### 10.77 2026-11-12 本机补齐数据源 key + HoopsAPI 间隔闸门

- **本机 `.env`**：从 `data/backup/.env.bak-keys-20261107-1157` 恢复
  `NBAQ_ODDS_API_KEY`（32 位，实测有效：8 本书、剩余 245/已用 255）与
  `HOOPS_API_KEY`（28 位，有效但当时 429，16.8h 后重置）。备份首行带 UTF-8 BOM，
  合并脚本用 `utf-8-sig` 读取；合并前已备份当前 `.env` 到
  `data/backup/.env.bak-before-keys-merge`。`NBAQ_NTFY_TOPIC` 保持为空 →
  本机不推送，避免与 CI 重复推同一信号。
- **效果**：本机 `refresh --date 2026-11-12` 后共识达 4–10 本书，能算出
  `bettable` 信号（独行侠@森林狼 主 -5.5 @1.91 EV+10.3%、黄蜂@太阳 客 @3.06 EV+20.2%），
  不再只能看 CI 的 Pages。
- **省额度配置**（本机与 CI 共用同一份 key，自动抓取调保守；需要新鲜价用
  `nbaq odds-api --force` 手动刷）：
  `NBAQ_ODDSAPI_MIN_HOURS=8`、`NBAQ_HOOPS_MIN_INTERVAL_MIN=1440`。
- **新 bug 修复（对 CI 同样重要）**：`hoops.sync_games` 之前每个 watch tick 都发请求，
  10 次/24h 预算会在约 100 分钟内被打光，之后整天拿不到 Pinnacle 收盘价。
  加 `MIN_INTERVAL_S`（默认 150 分钟 ≈ 每天 9–10 次）闸门，间隔内直接返回
  `skipped`，`archive_closing` 仍可继续用剩余预算。
- **测试**：新增 `tests/test_hoops_interval.py` 2 例，**208 passed**。

### 10.78 2026-11-12 hoops 间隔闸门的 CI 兜底（state 文件不落库）

- **问题**：`hoops_state.json` 不在 data 分支里（CI 只推 `nba.db` + `bets.json`），
  CI 每轮都是新容器 → 只看 state 的话间隔闸门每轮失效，等于没修。
- **修复**：`_last_sync_ts(conn, state)`：state 缺失时从库里推断——
  `MAX(COALESCE(last_seen_at, captured_at)) WHERE source='hoops'`。
  必须用 `last_seen_at`：报价没变化时 `insert_odds` 只推进 `last_seen_at`，
  `captured_at` 不变，只读 `captured_at` 会让闸门形同虚设。
- **实测**：CI（data 分支）hoops 数据正常在进（8292 行、pinnacle 1623 行、
  今天 02:26Z 仍有更新），预算是服务端自限的；闸门的作用是省掉无效请求与噪声日志。
- **本机现状**：`.env` 已含两个 key；本机 hoops 最新数据停在 11-05（key 之前为空），
  本地 429 退避缓存约 16.6 小时后到期，届时自动开始补齐。
- **测试**：`tests/test_hoops_interval.py` 扩到 4 例，**210 passed**。


### 10.79 2026-11-13 收盘捕获加固 + 开盘→收盘检验（linemove / CLV）

- **背景**：复盘"67 场历史快照对模型有无帮助"时，用本地 origin/data 旧引用做统计，
  误判"13 场缺收盘快照"。实际拉最新 data 分支（06:13Z 快照）后：**11-08 之后完赛的
  35 场收盘覆盖 100%**；唯一缺口是 11-06 晚的 7 场（tips 11-07 00:00–01:00Z），
  最后一次快照停在 20:37Z（约开球前 3.4h），当晚 light cron 出现整段空窗。
- **修正口径**：insert_odds 报价不变时只更新 last_seen_at，captured_at 是
  "最后变化时间"。判断收盘覆盖必须用 COALESCE(last_seen_at, captured_at)。
- **CI 加固**（odds-refresh.yml + config.py）：
  1. 收盘窗口 120 → **180 分钟**：GitHub cron 实测约 1 小时一跳，3 次捕捉机会；
     settle 取"开球前最后一笔"快照，放宽窗口只增加机会，不会用到更旧的价。
  2. light tick 在 watch --once 之后新增显式 closing 兜底步骤（只读 ESPN、
     不耗 Odds API 额度、幂等）。
- **测试**：新增 	ests/test_closing_window.py 2 例（窗口选择 + 默认 ≥180），
  **212 passed**。
- **检验结论（最新 CI 库，76 场）**：
  - **linemove**：1464 个信号里 887 个有可比线移动，顺边率 46.8%（z=-1.91）；
    让分 38.3%（z=-4.5，显著逆向）、大小分 52.8%（z=1.27）。→ 信号不预测线移动方向。
  - **CLV**（model_clv_history，177 场 / 498 注）：模型平均 edge +6.07%（t=29.0），
    但按收盘价实算 ROI **-10.94%**、命中 43.4%；分市场 moneyline -15.3%、
    spread -5.9%、total -11.6%。→ 模型的 edge 系统性高估，未跑赢收盘线。

- **blend 扫描（同日 06:56Z 重跑，43 场有 SBR 收盘 / 86 注）**：
  blend=0 +2.9% · 0.15 -11.1% · 0.30 -11.2% · 0.45 -11.2% · **0.55 -9.1%（现用）**
  · 0.70 -13.6% · 1.0 -15.8%；平均 edge 随 blend 单调升（+0.5%→+10.0%），
  最高四分位 ROI 恒为 -21.9%~-30.7%。→ 往市场侧调 0.45 不会更好；
  抬 EV 门槛只会更差（越自信越亏）。唯一正收益是 blend=0（纯市场基线，n=86 噪声区间）。
- **决策（2026-11-13）**：**不改策略，继续观察**。MARKET_BLEND 维持 0.55、
  EV 门槛不动；等收盘价检验样本累计到 **≥300 注**（当前 498 注已含早期口径，
  以 model_clv_history 的 n 为准重新计数）再定是否切纯市场锚或改用价格偏离闸门。
  期间真实下注继续按现信号执行，但需知悉：现有证据指向模型 edge 系统性高估。

### 10.80 2026-11-13 信号日志 signal_log（A/B 回测的数据底座）

- **背景**：CLV 检验证明模型 edge 系统性高估后，确定两条改进路线——A（概率校准 +
  不确定性）、B（价格闸门：只在拿到价优于公允价时下注）。两条路都需要「决策时刻的
  四概率 + 三价格」，而旧库只在 ets 上记了 model_prob/ev，信号层面完全没有留痕。
- **新表 signal_log**（pp/db.py）：game/market/side/line + p_model / p_calibrated
  （校准层待建，先 NULL）/ p_fair / p_implied + price_best / price_consensus /
  price_closing + ev/edge/bettable/book/gated + result/profit（1u 研究口径）。
  唯一键 (game_id, market, side, bettable)：信号态与可下注态各记首次出现。
- **写入**：predict.log_signals() 在每轮 predict 落库后调用；只记 signal=True 的边。
- **结算**：settle.settle_signal_log() 在 settle() 内自动执行，回填开赛前最后一笔
  收盘价与胜负（与真实注单 CLV 同口径），幂等。
- **历史回填**：scripts/backfill_signal_log.py 按 predictions.created_at 升序重放
  （首见即记），本机回填 93 行 / 已结算 74 行；CI 在 
efresh.yml 每天跑两次（幂等）。
- **顺手修掉的真 bug**：_mode() 平票时返回 (6.5+6.75)/2=6.625 这种市场不存在的
  线 → t_line 过滤为空 → 公允概率退化成 0 → 产出 +56% 的假 edge（本机实测
  218.75/244.75 两例）。改为平票取真实存在的中位线；_make_edge() 增加公允概率
  合法性校验（0<fair<1），非法时不产信号。
- **测试**：	ests/test_signal_log.py 3 例（四概率三价格、幂等、赛后结算）+
  	est_consensus.py 平票回归 1 例，**216 passed**。

### 10.81 2026-11-13 A/B 两条改进路线落地 + 时间外样本验收

- **A 路（概率校准）已落地**：pp/pricing/calibrate.py（Platt scaling：sigmoid(a·logit(p)+b)，
  梯度下降拟合，MIN_SAMPLES=80）+ calibrators 表（按市场存 a/b/n）+ pp.cli calibrate
  命令 + CI refresh 每天拟合。本地拟合（n≈90，向恒等收缩 w=n/(n+300) 后）：
  moneyline a=1.16（模型偏保守）、spread a=0.855、total a=0.76（都过度自信）。
- **A 路的关键验收（时间外样本）**：model_clv_history --calibrated 按 60/40 日期切分
  （train 297 / test 199，2026-02-11 起），测试集：基线 n=199 ROI −14.5%；**校准闸门
  （edge≥5%）n=76 ROI −36.4%**——校准概率闸门只会挑出最极端的模型分歧，而那正是
  历史亏最多的部分（与"最高 edge 分位 ROI −27.7%"一致）。**结论：校准概率不进信号闸门。**
- **生产默认（保持决策 D）**：NBAQ_CALIBRATION=1（校准概率始终计算并写入
  signal_log.p_calibrated，供离线回测）+ NBAQ_CAL_SIGNALS=0（闸门仍用原始概率，
  看板行为与改造前完全一致——实测 2026-11-13 bettable 集不变）。要切换只需 env。
- **B 路（价格闸门）已落地为"标志+可开关"**：_bettable_reason 始终计算
  price_ev = fair × price_consensus − 1（纯价格视角 EV，不含模型观点）写入 edge；
  硬拦单需 NBAQ_PRICE_GATE=1（默认关）。实测 70 条已结算信号：price_ev 中位数
  **−3.78%（就是水位）**，≥0 仅 6.1%，≥+2% 仅 2%——**历史全部 edge 都来自模型与
  市场分歧，没有一条来自价格优势**；硬开闸门等于停牌。
- **离线验收脚本**：scripts/ab_backtest.py（signal_log 70 条，1u/共识价口径）：
  基线 ROI −12.0% CLV +1.3%；仅 B n=1；仅 A（样本内）n=43 ROI +3.5% CLV +2.9%；
  A+B n=1。样本太小只看方向。**A 样本内正收益但不能外推（时间外已证伪闸门用法）。**
- **汇总结论**：498 注全量 + 时间外切分 + 价格 EV 分布三组证据一致指向——
  **模型对收盘线没有正 edge；正 EV 的唯一现实来源是把"拿到价比公允价好"变成
  下注前置条件（333 侧比价）**。下一步观察点不变（CLV 样本 ≥300 复检），新增观察项：
  signal_log.p_calibrated 积累后看校准参数是否稳定（a→1 即模型无系统性偏差）。
- **测试**：test_calibrate.py 4 例（拟合/收缩/应用）+ test_price_gate.py 5 例
  （标志恒记/开关行为/软书仍拦），**225 passed**。

### 10.82 2026-11-13 公允锚体检 + shin 去水升级 + anchor_audit 固化

- **锚审计三条口径固化为 \scripts/anchor_audit.py\**（只读）：①条件审计
  （signal_log 信号选中侧）②无条件审计（开赛前最后一版预测的全部 priced 边；
  聚合数把双边都算会被机械拉平，看分桶与单侧 home/over）③\--devig-compare\
  （同一批快照重算两种去水法对比）。
- **条件审计结论**：锚 p_fair 平均 0.489 vs 实际 0.511（差 −2.2pp，CI ±14.6pp），
  Brier 0.2410 优于恒猜 0.2499——锚校准；模型 p_model 差 +12.3pp（±11.6pp，边缘
  显著）、Brier 0.2582 **劣于**恒猜——**责任划分成立：病灶在模型概率，锚健康**。
- **无条件审计结论**（单侧 home/over，n=113）：锚差 −1.7pp（±9.2pp），无系统 bias。
  分桶暴露尾部 favorite-longshot bias：冷门桶(0.35-0.45)实际 0.263 vs fair 0.399
  （+13.6pp），热门桶镜像（−13.6pp）；ML 冷门侧聚合 +10.2pp。但 n=18-19/桶（CI
  ±20pp），属"方向一致的证据"而非定论。
- **9866 条快照的大样本复核**（predict 外独立重算）：尾部偏差真实但小得多——
  冷门桶 +3.2pp、0.80+ 桶 −6.6pp、ML 冷门侧 +1.3pp（乘法）。之前 +13.6pp 是小样本
  噪声。
- **shin 去水上线**（P1b，默认 \NBAQ_DEVIG=shin\）：\devig.shin_two_way()\
  （Shin 1993 知情下注模型，z 二分求解，z=0 退化为乘法）+ \air_pair()\ 分发器；
  predict 的 \_devig_pair\ 与三处 fallback 全部走配置。9866 条对比：冷门桶
  +2.7pp、0.80+ 桶 −3.8pp（vs 乘法 −6.6pp）、ML 冷门侧 +0.5pp（vs +1.3pp）、
  Brier 0.2298 vs 0.2300——方向全面一致的小幅改善。切回旧行为设
  \NBAQ_DEVIG=multiplicative\。上线后今日 ML 冷门 fair 0.148→0.132，bettable 集不变。
- **口径说明**：signal_log 是决策时刻的诚实记录——历史行保留乘法 fair（回填自
  details），2026-11-13 之后的新行用 shin；\model_clv_history\ 的收盘基准仍用
  乘法（保持与历史报告可比）。
- **测试**：test_devig_shin.py 6 例（无水位退化/和为 1/热门方向/极端价/非法输入/
  分发），**231 passed**。

### 10.83 2026-11-13 比赛日 CL 捕捉会话 + 本地存活监控

- **背景**：收盘线（CL）是模型验收的唯一基准，但 watch 是 24/7 的 5 分钟万能循环，
  比赛日凌晨才开始抓会让最后几小时的价格变粗；同时没人盯机器，挂了不通知。
- **CL 会话**（\scripts/cl_session.py\）：按当日赛程算窗口（首场前 2h → 末场后
  30min），先分段等待（每 5 分钟复核延期/取消），窗口内每 3 分钟一轮：ESPN 盘口
  \capture_closing\ → The Odds API → 好体育滚球 → ESPN 比分/状态 → 注单结算；
  全部 STATUS_FINAL 后做最后一轮收盘 + 结算再退出。安全阀：末场后 +60min 强制退出。
- **额度核心改动**：Odds API 从"每轮都调"改为**每场只调一次**——仅在该场开赛前
  25~35 分钟窗口内触发，用 \cl_captured(game_id)\ 去重。单日 10 场约 10~15 额度，
  月消耗 ~300-450（预算 3 key × 500 = 1500）；高频轮次全用免费的 ESPN / 好体育。
- **Windows 计划任务** \NBA-CL-Session\：每天 06:00 触发（\scripts/deploy_cl_task.ps1\），
  脚本自己判断等待与退出，无比赛直接返回。执行时间上限 16h，失败重试 3 次。
- **中文路径坑**：项目在 \F:\量化\...\，计划任务的 Execute 路径含中文时 PowerShell
  5.1 解析错乱，故建 junction \F:\nba-quant\ → 项目根，任务统一用 ASCII 路径
  （Python 侧 \Path(__file__).resolve()\ 仍解析回真实路径，DATA_DIR 不受影响）。
- **\GET /health\ 路由**：浏览器扩展/监控在轮询 \/health\ 而非 \/api/health\，之前
  持续 404 刷屏；在 \app/main.py\ 加根级别名，返回与 \/api/health\ 相同结构。
- **本地存活监控**（\scripts/alive_monitor.py\ + \NBA-Alive-Monitor\ 任务，每 5 分钟）：
  三项检查——serve（\GET /api/health\ 200 且 ok）、watch（进程命令行含 \app.cli watch\）、
  cl_session（仅在"首场前 2h → 末场后 1h"窗口内要求进程存在，窗口外/无比赛自动放行）。
  异常推 ntfy（Title 走 UTF-8 字节，与 notify 一致），**同一项 30 分钟节流**；恢复时推
  一条"已恢复"并清空状态，避免反复刷屏；\--heartbeat\ 每天最多一条"全部存活"（兼作
  监控自身的存活证明）。进程探测优先 PowerShell CIM（\Get-CimInstance Win32_Process\），
  **Win11 24H2 起 wmic 已被移除**，wmic 仅作 fallback，两条路都失败时退化为
  \tasklist\ 只判存在，再失败则保守视为存活（不误报）。
- **运维命令**：\powershell -File scripts/deploy_cl_task.ps1 [-Remove]\、
  \scripts/deploy_alive_task.ps1 [-Remove]\；日志 \data/alive_monitor.log\、
  \data/alive_monitor_state.json\（告警时间戳 + 心跳日期）。
- **测试**：test_alive_monitor.py 12 例（UTF-8 标题、告警入库、30 分钟节流、节流过期
  重推、恢复清状态、心跳每日一次/默认关、无比赛放行、窗口内未运行判定、窗口内运行、
  进程列表不可用视为存活、HTTP 500 判定），**243 passed**。
- **开机自启链**（\scripts/boot_start.py\ + 任务 \NBA-AutoStart\，登录后 45s 触发）：
  幂等拉起两个看门狗——\scripts.serve_watchdog\（60s 轮询，serve 进程或 8000 端口
  任一缺失就重启）与 \scripts.watch_guard\（120s 轮询，watch 消失就重启），两者都有
  文件锁保证单实例。实测 kill serve → **22s 自动恢复**；kill watch → **40s 自动恢复**。
  开机后不再需要手动 \serve-ctl start\ / \watch-ctl start\。
- **守护脚本 pythonw 秒退 bug（重要）**：两个守护模块级的
  \sys.stdout.reconfigure(...)\ 在 pythonw 下 \sys.stdout is None\ 直接抛 AttributeError，
  进程一启动就死——这才是"看门狗装了却从不工作"的根因。现改为仅当流存在时
  reconfigure（test_procutil 里有 pythonw 导入回归测试）。
- **进程探测统一 \scripts/procutil.py\**：CIM → wmic → tasklist 三级降级，
  探测不可用返回 None（保守视为存活，不误报不误杀）；alive_monitor /
  serve_watchdog / watch_guard 全部接入。
- **唤醒与登录态**：CL 任务已开 \WakeToRun\（睡眠可唤醒，合盖深度休眠仍可能不唤醒）。
- **改为「开机即跑、不用登录」（S4U）**：三个任务统一 \LogonType=S4U\（不存密码、
  不建交互会话，在 session 0 后台跑）。\NBA-AutoStart\ 触发改为 **AtStartup +2min**
  与 **AtLogon +45s** 双触发（启动即拉起看门狗，登录时再补一次，幂等无重复）。
  登录界面/锁屏状态下也会跑。实测：手动触发 S4U 的 AutoStart 后，serve/watch/
  看门狗全部落在 SessionId=0，\GET /api/health\ 200，boot 日志正常写入。
- **S4U 的边界**：S4U 令牌没有网络凭据委派能力——**访问 SMB/网络共享会失败**，
  但普通出网 HTTPS 正常（实测 S4U 下 watch 拉到好体育盘口、ntfy 推送成功、
  坚果云 WebDAV 走 HTTP Basic 亦不受影响）。若哪天要读写局域网共享，需改回
  \LogonType=Password\（存密码）或 Interactive。
- **Python 窗口隐藏**：三个计划任务全部改用 \pythonw.exe\（无控制台）；且 S4U 在
  session 0 运行，屏幕上完全不会闪任何窗口。\cl_session\ 的 \_log\ 改为
  **写 \data/cl_logs/cl_session_YYYYMMDD.log**（pythonw 没有 stdout，
  \print\ 会抛 AttributeError）并加了 try/except；alive_monitor / boot_start 的
  \print\ 同样兜住。看日志要带 \Get-Content -Encoding UTF8\。
- **手工排查注意**：S4U 实例是常驻的，手动再跑 \serve-ctl start\ 会检测到已有进程
  而跳过；要临时前台调试就先 \serve-ctl stop\（否则端口被占）。
- **测试追加**：test_procutil.py 12 例（探测降级、空白归一、pythonw 导入、
  boot_start 幂等判定、guards 检查），**256 passed**。

### 10.84 2026-11-14 日志复查：两处真故障 + 修复

- **S4U 自启实战验证通过**：08:33 用户重启，08:34 开机、08:35:36 NBA-AutoStart
  自动跑起来（无需登录），serve/watch/两个看门狗全部恢复，`GET /api/health` 200。
- **故障 1：重启后 CL 会话不会回来**。06:00 起的 CL 会话跑到 08:32:52，被 08:33 的
  重启打断；boot_start 只拉看门狗，不拉 CL，于是窗口内（末场 11:30）一直空档，
  08:37 监控才推了 `cl_session DOWN`，且**没有自动恢复**。
  - 修复：新增 `scripts/cl_window.py` 统一窗口判定（no_games/all_final/before/
    active/after，末场 +90min 与 cl_session 强制退出对齐；**10.85 已改为 +3h30m**）；`boot_start` 在
    startup/logon 时若窗口 active 且无 CL 进程则拉起；`alive_monitor` 窗口内发现
    CL 掉了会**自动拉起**并推一条"CL 会话已自动重启"（10 分钟冷却，避免崩溃循环）。
  - 防重复：`cl_session` 增加 `data/cl_session.lock` 单实例锁（计划任务/自启/监控
    三处都可能拉起它）。实测 08:45 监控自动拉起并恢复抓取，进程只有一份。
- **故障 2：WMI 错误文本被当成"没有进程"**。07:41–08:20 期间频繁出现
  `serve down (proc=False listening=True)` 与 `watch down`，看门狗据此重复拉起
  → 多开 watch 会重复抓数、重复烧额度；同时伴随 `CreateProcessW err=1455`
  （分页文件资源不足）。根因是 PowerShell/WMI 偶发拒绝访问时往 stdout 吐错误文本，
  旧逻辑把非空输出当作"命令行里没有匹配项"。
  - 修复：`procutil` 严格校验（`$ErrorActionPreference='Stop'`、检查 returncode 与
    stderr、识别错误标记），任何可疑输出一律返回 `None`（未知），调用方保守处理；
    PowerShell 失败自动重试一次（睡眠恢复后首次常失败）。
- **HoopsAPI 仍在 429 退避**（84231s ≈ 23h），watch 已按预算跳过归档，只影响
  Hoops 派生数据，不影响 CL/收盘。
- **Odds API 当日收盘**：08:26 用 1 次额度抓了 3 场临近开赛的收盘，当前 key 剩 176
  （多 key 轮换中，合计仍充裕）。
- **测试**：新增 test_cl_window.py 8 例、test_cl_supervision.py 6 例
  （自动拉起/冷却/拉起失败仍告警/单实例锁/boot_start 窗口判断），procutil 补
  4 例错误输出判定，**277 passed**。

### 10.85 2026-11-14 全日复查：窗口早退 / 写库冲突 / 守卫跑旧代码

**当日运行**：CL 会话 06:00:02 起，78 轮；watch 全程 5 分钟一轮、无异常；9 场全部
FINAL；当日快照 2223 条 / 18 个来源；`live_odds` 618 条（9 场都覆盖到终场）；
注单累计 79 笔已结算、模拟盈亏 -23.86（明日 5 笔 open）。alive 仅 08:37 报过一次
CL DOWN，08:45 自动拉起成功；心跳 00:02 已发。

- **故障 1：窗口关得太早，最后 3 场没走"完赛→最终收盘+结算"路径**。旧口径硬线 =
  末场开赛 +90min：今日末场 11:30，13:00:51 被强制退出，实际 13:50 才打完。
  - 根因：用"开赛时间"而不是"比赛结束时间"当窗口终点；一场比赛含暂停/加时约
    2h15–2h45，+90min 在多数比赛日都不够。
  - 修复：`cl_window.window_bounds()` 统一出 (开启=首场-2h, 软线=末场+3h,
    硬线=+3h30m)；`cl_session` 直接用同一函数，硬线仍未完赛时**先补一次
    capture_closing + settle 再退出**（`_final_closing`），不再空手走。
- **故障 2：`database is locked`（6 次：09:23 / 09:40×2 / 09:57 / 10:14 / 11:50）**。
  - 根因：`cl_session` 自己 `sqlite3.connect()` 用默认 5s 超时；而它整轮只在末尾
    `conn.commit()` 一次，中间夹着 ESPN/Odds/hao 的 HTTP（每轮约 30s），写事务长跨
    网络 I/O，和 watch 的写入互相踩。
  - 修复：`cl_session._connect()` 改为 `timeout=30` + `PRAGMA busy_timeout=30000`
    + WAL；每个抓取阶段后立即 `_commit()`，写事务不再跨网络请求。
- **问题 3：两个看门狗一直在跑 08:35 启动的旧代码**。`procutil` 的修复 08:45 才提交，
  守卫进程不会热加载，等于"修了但没生效"（WMI 再抽风仍会误重启）。
  - 处理：23:00 停掉旧守卫（不动 serve/watch）→ `python -m scripts.boot_start`
    幂等拉起新守卫（pid 39576 / 17552），健康检查 200。以后改 `procutil` 必须重启守卫。
- **`NBA-CL-Session` 的 LastTaskResult=267014（0x41306）**：08:33 那次重启把 06:00
  的任务实例杀了；之后全天写日志的是 alive 拉起的那份进程（pid 14664），所以日志
  尾部仍是正常退出。属预期，无害。
- **测试**：新增 4 例（开赛后 2h 仍在打 → 窗口必须 active；4h 后 → after；
  `window_bounds` 数值；`_connect` 带 30s busy_timeout；安全阀退出仍补收盘/结算），
  **281 passed**。

### 10.86 2026-11-14 安装 333 下注 skill（交接包 → 本机）

交接包 `nba-quant-handoff` 是 11-13 的旧副本（CONTEXT 只到 10.82、README 还是 Telegram
口径、`.env` 是单 Odds key），唯一需要落地的是 `333-place-bets` skill。

- 安装位置：`C:\Users\Administrator\.config\opencode\skills\333-place-bets\`
  （SKILL.md + `ls_store.py` / `receiver.py` / `drop_sim_dups.py`）。
- **路径改写**：`C:\Users\11066\...` → `C:\Users\Administrator\...`；
  `D:\nba-quant-20261103` → `F:\量化\nba-quant-20261103`（含两个脚本的默认 `--out` / `--project`）。
- **未复制** `scripts/.333-localstorage.json`（含 333 明文账号密码的登录态快照）：
  首次使用按 Step 0 正常登录，确认登录后立刻保存快照；该文件只留在本机 skill 目录，
  不进 git、不同步坚果云。
- 验证：三脚本 `py_compile` 通过；`drop_sim_dups.py` 只读模式跑通
  （`sim=15 real=64 to_delete=0`，当前无重复）。
- 数据侧依赖本机已有：`scripts/import_333_bets.py`（默认权威模式）、
  `scripts/export_static.py`、`app.cli bets-sync`。


### 10.87 2026-11-15 按信号下 333 真实注单 + 修 CI 跨平台测试失败

**下注**（用户授权：注额 2、走优惠金、接受 5.40 漂移）

- 信号：`401909980` DEN @ NO，`moneyline|home`（鹈鹕独赢），模型价 6.00，edge +5.11%，EV +15.2%
- 333 实盘 **5.40**（较信号 −10%），按模型概率折算 EV ≈ +3.7%；用户明确确认接受后下单
- **查重**：本地台账 `401909980` 只有模拟单 `sim-25a314b52c0e`；333 未结 3 笔 + 已结 42 笔
  里没有任何「新奥尔良鹈鹕 vs 丹佛掘金」（历史命中 5 笔都是 11-09～11-12 的其它对手）→ 无重复
- 成交：`261114121552-4kPgrV`，@5.40，2 CNY，可赢 8.8，未结
- **优惠金没生效**：投注单里点过「折扣 → 优惠金 1张（双十一 −0.4 / 折抵上限 0.4）」，
  但平台记 `anteBetCredit=0` / `anteCoupon=0`，余额 70.03 → 68.03 全额扣 2.0。
  下次判据：**提交前 `本金` 必须变成 1.6**（历史成功单为 `anteBetCredit=0.4`），否则没用上。
- 台账：`import_333_bets --apply` 新增 1 条（id 187 `hao-261114121552-4kPgrV`，note「333体育 胜负 主 @5.40」），
  `drop_sim_dups --apply` 删掉同场同市场同边的模拟单 1 条（墓碑 129）
- 登录态：交接包的 `.333-localstorage.json` 已放到 skill 目录（3341B，21 键，含 `credentials`），
  token 过期后靠它自动登录；本次登录被平台判为「新装置」弹了一次提示，点确定即可，**未要短信码**
  登录后已重新保存快照（3400B / 21 键）。333 不把 token 放 localStorage，所以跨会话必须靠账号密码自动登录。

**CI**（`refresh-and-deploy` 自 11-14 起连续 5 次失败 → Pages 一天没更新）

- 根因：`tests/test_cl_supervision.py::test_cl_session_single_instance_lock` 在 ubuntu runner 上
  报 `ModuleNotFoundError: No module named 'msvcrt'` —— `cl_session.acquire_single_instance_lock()`
  只有 Windows 实现（93eb894 引入）
- 修复（`39d77b5`）：`os.name == nt` 走 `msvcrt.locking`，否则 `fcntl.flock(LOCK_EX|LOCK_NB)`；
  拿不到锁时先 `fh.close()` 再返回 None（避免句柄泄漏）
- 验证：本地 **281 passed**；CI run #151 **success**；`data/bets.json` 与 Pages `static.json`
  均已含 `4kPgrV`，模拟单已清除

### 10.88 2026-11-15 伤停管线补全（自动采纳 A/B 验收未过 → 只保留闸门+快照）

背景：当日唯一 bettable 信号（鹈鹕 ML @6.0）按授权下注后复查伤停，发现鹈鹕缺 5 人
（Missi/Trey Murphy/Dejounte Murray 等）——模型不含伤停输入是已知盲区，且伤停管线
其实已建 80%：ESPN 抓取自动跑（injuries 表 11-03 起积累 679 行）、predict_game 留了
impact 入参、rapm.suggest_impacts 有建议逻辑，唯一缺的是 impact 全是 0（只有网页
「一键采用」按钮会写）。

实现（docs/superpowers/plans/2026-11-15-injury-auto-impact.md，5 任务全过）：

- **迁移**：injuries +3 列（impact_source 'auto'|'manual'、applied_status、applied_at）；
  signal_log +1 列 injuries（JSON 快照）。SCHEMA 同步。
- **新模块 app/jobs/injury.py**：latest_by_player（唯一键含 status → 同球员状态变化会
  插新行旧行残留，**消费方必须去重取最新 captured_at 行**，生产库已验证 8 组
  day-to-day+out 并存）、game_injuries、_suggestions（monkeypatch 点）、apply_impacts
  （自动采纳，manual 永不覆盖，复活归零）、apply_injury_gate（下注侧缺人合计 >=3.0 分
  → bettable 降级 + 注明缺谁）、snapshot、side_of。
- **predict 编排**：predict_date 预测前批量采纳（AUTO_APPLY 开时）→ predict_game
  edges 就绪后过闸门 → log_signals 写伤停快照。
- **接口错位两处（实现期发现）**：①RAPM 建议要的是 rapm_model，predict 手里的
  team_model 传进去返回空 —— model 参数语义改为 RAPM 模型/None 自动；②
  rapm.suggest_impacts 不去重，Mobley 双行出双建议 —— injury 层按去重行取。
- **A/B 验收**（scripts/injury_ab_test.py，11-03→11-13，76 场/53 场有伤停，只读不写）：
  - MAE margin：baseline 11.129 vs auto **11.354（略差）**
  - beta(close)：0.108±0.213 vs 0.103±0.214（n=66，**均不显著，持平**）
  - 修正方向：53 场 26/53 更准，偏差 +0.10→-0.29（中性）
  - 噪音源：44/53 场是 [0,3) 的 dtd/questionable 碎片修正；OKC 缺 6 主力仍赢
    CLE 8 分的案例说明 0.8 系数高估缺阵损失（板凳深度消化）
- **判定**：无证据支持改预测 → NBAQ_INJURY_AUTO_APPLY 曾默认 0（代码保留，随时可开）；
  2026-11-18 起**默认改为 1**：新 slate 伤停 impact 不采纳时全是 0，闸门（只读 impact）
  等于睁眼瞎（GS@DAL 缺 Curry 合计 13.2 分却放行），自动采纳是闸门生效的前提；
  **闸门保留**（默认开，只拦不修，与价格闸门同一哲学）；快照保留（signal_log.injuries
  积累后回看校准 0.8/0.4）。
- **333 skill**：前置条件后新增 **Step 1.5 查伤停**（强制）：bettable_note 带「伤停闸门」
  或下注侧 out/doubtful impact 合计 >=3.0 → 停止授权流程报告用户；role player/无新消息
  可继续但须列伤停名单。
- 测试 **295 passed**（新增 14 例：去重/采纳/manual/归零/迁移/闸门 5 态/快照/幂等）。

### 10.89 2026-11-15 伤停管线最终审查修复（4 Important + 2 Minor）

最终审查（fresh-context reviewer）在 10.88 交付上发现 4 个 Important，全部修复
（TDD：tests/test_injury_fixpass.py 8 例先 RED 后 GREEN，全量 303 passed）：

- **F1 幽灵伤停（最重要）**：predict_game 求和读全表不去重，与 apply_impacts
  （只更新去重行）组合 → AUTO_APPLY 开启时旧行 impact 永久残留，复活球员被
  永久扣分。修：求和走 injury.game_injuries() 去重。测试精确复现 3.2 幽灵值。
- **F2 建议-行错配**：rapm.suggest_impacts 对多状态行返回同键多建议，dict 压缩
  是 rowid 序碰运气（upsert 不改 rowid，out→dtd→out 时旧行持有最新 captured_at）。
  修：新增 _align_suggestion()，闸门/采纳/快照都按**去重行 status** 对齐建议。
- **F3 manual 否决权不可达**：api 两条手写路径（POST /injuries/{id}/impact 与
  /apply-suggestion）不写 impact_source='manual' → 自动逻辑会覆盖手设值。
  修：两路径都落 manual 标记；闸门取值优先级改为 manual > 行内 impact > 建议。
- **F4 闸门收窄**：原来 questionable/day-to-day 碎片也累计（与规格和 333 skill
  的「out/doubtful 才拦」矛盾）；A/B 显示 dtd 碎片是主要噪音。修：_GATE_STATUSES
  只认 out/doubtful；闸门取值对齐去重行建议。
- **F5 快照记录决策口径**：AUTO_APPLY 关时库内 impact 恒 0，快照原样照抄 →
  校准永远拿不到数据。修：snapshot() 记 manual 手设值或对齐建议值（库内不动）。
- M1：闸门 note 用队名缩写（原 "home 队" + 死变量）；M3：快照调用加异常隔离；
  M5：迁移测试无本地 db 时 skip。M2（A/B ROI 判据未跑）记入 10.88 的口径说明：
  判定基于 MAE+β 两条，ROI 因收盘价样本不足未算——维持 OFF 的结论不受影响
  （OFF 本身是保守决策）。M4/M6 缓办不追。

### 10.90 2026-11-17 带券输单盈亏被同步通道改回 −2.00（merge_rows 权威源缺失）

复盘今日（11-17 早场 3 单）时发现：台账里 6 笔带券输单的 profit 从平台真实的
−1.60 被改回 −2.00（含 11-14 的 RjD6kg、周末 1 笔、今日 4 笔），真实台账从
−7.84 变成 −10.24。

根因：`betssync.merge_rows` 的「已结算同结果 + profit 不同 → 覆盖」规则本来
只为 **333 权威导入**（`import_333_bets`，更正守护进程/手机的保守 −2.00 记账），
但一函数多通道共用——手机 inbox 推送、云端台账拉取都走同一条规则，保守值反过来
覆盖平台权威值。且 `bets-sync`（push 模式）内部先拉云端台账再推，导入刚写下的
修正会在同一轮被云端旧值覆盖，随后又把覆盖后的值推回云端（自我固化）。

修（a529d68，rebase 到 dfd29e2 后 c0ed64e，309 passed）：

- `merge_rows(..., authoritative: bool = False)`：只有 profit 覆盖这一条受控——
  结果翻转（won/lost）保持任何源可覆盖（原有 `test_hao_platform_result_overrides_local_settlement`
  语义不变）；`authoritative=False` 时落入「只补空字段」分支，已结算 profit 不动。
- `scripts/import_333_bets.py` 传 `authoritative=True`（唯一权威源）。
- 新增 2 例回归测试：非权威合并不覆盖已结算 profit / 权威导入可以覆盖。

收敛：WebDAV 台账已推送修正（−1.60 ✓）；本地库 −7.84u ✓；云端 data 分支的
nba.db 是 CI 自己的副本（CI 从 data 分支恢复 + 只拉台账 + 结果翻转才覆盖），
所以 CI 不会自己修 profit——用修正后的本地库按 CI 同款步骤覆盖 data 分支即可
（`sqlite backup` → git init data → push --force，见 refresh.yml 的 Persist 步骤）。

教训：多通道共用一个合并函数时，必须把「谁是权威源」显式参数化；否则保守兜底
值会顺着另一条通道反噬权威值，且失败是静默的（只在复盘对账时才发现）。

**10.90 续（2026-11-18）**：`--authoritative-remote`。CI 的库从 data 分支恢复，
自带自己 settle 的保守 −2.00；`merge_rows` 收紧后它再也无法自愈。给
`betssync.run()` 加 `authoritative_remote`（CLI `bets-sync --authoritative-remote`），
refresh.yml 与 odds-refresh.yml 的台账拉取都启用——台账是 333 导入后的共享真值，
CI 从它收敛；PC 守护的 `pull_only=True` 保持非权威，不会回吐刚导入的修正。

当日还暴露一个回路：odds-refresh 的 `bets-sync --push-static` 会把 CI 库的状态
**推回台账**，所以一旦台账被 CI 的 −2.00 污染，权威拉取就会把这个错值当权威传播。
处置：本地 `bets-sync --force` 把台账刷回 −1.60，再 seed 一次 data 分支，之后
CI 保持收敛（2026-11-18 实测 Pages 回到 −12.78）。后续若再出现，先看台账值再动作。

### 10.91 2026-11-19 推送规则补充：同场同市场已有在台单不推送

- **用户规则**：同场 + 同市场只要还有 **open 注单**（真实或模拟），该市场的信号
  一律不推送——重复推送会诱导加仓，等于双倍仓位。
- **实现**：`notify._has_open_bet(conn, game_id, market)`，在 `send_new_signals`
  的去重链里位于 `_already_sent` 之后；方向/盘口/赔率不参与判定（先买大、模型后
  改看小，仍算该市场已有单）。已结算单不占位（新盘口该推还推）。
- **测试**：`tests/test_notify_dedupe.py` 新增 2 例（open 单拦推送、won 单不拦），
  共 11 passed。
- 注意：这只是「不推送」，看板 edges 仍会展示该信号（bettable 状态不变）；
  下注前的「同场同市场只下一单」约束仍由人工/skill 流程保证。

### 10.92 2026-11-19 大冷门 ML 闸门（赔率 ≥4.0 一律观察）

- **触发**：11-19 推送 MIL @ MIA 胜负「雄鹿 @6.05 · +34.1% EV」。核查：模型 22.7%
  vs 市场公允 15.1%，分歧全在尾部（让分 edge 仅 +0.8%）——模型 sigma=15.26 的
  厚尾系统性高估大冷门；且 12 家书一致 1.12-1.13 主胜，说明市场知道库里没有的消息
  （轮休/缺阵），伤停闸门因 impact=0 拦不住（鹈鹕盲区同型）。
- **历史证据**：moneyline 按赔率分段 ROI——1.0-2.0: +9.8%（n=10）；2.0-4.0: −59.4%
  （n=8）；≥4.0: **−36.3%（n=7，仅 1 胜）**。
- **实现**：`config.ML_UNDERDOG_MAX_PRICE`（env `NBAQ_ML_UNDERDOG_MAX`，默认 4.0）+
  `_bettable_reason` 新增闸门：moneyline 且最优价 ≥ 阈值 → bettable=False，
  注「大冷门 ML（@x ≥ 4.0，历史 ROI −36%）仅观察」。只作用于 moneyline，
  让分/大小不受影响；推送只发 bettable，因此同步不再推送。
- **测试**：`tests/test_bettable.py` 新增 3 例（冷门 ML 拦、热门 ML 放、让分不受影响）。
- 注意：2.0-4.0 区间（−59.4%，n=8）同样难看，暂未拦——样本小，先观察。

### 10.93 2026-11-19 CL 晚间静默窗口（北京 19:00~24:00 不跑 CL）

- **用户规则**：晚上七点至十二点前不再 CL——晚间不启动、不捕捉、不推送。
- **实现**（三层守卫 + 调度钳制）：
  - `config.CL_QUIET_START_H/CL_QUIET_END_H`（env `NBAQ_CL_QUIET_START/END`，默认 19/24，
    支持小数与跨午夜窗口）；判定函数 `app/dates.cl_quiet_active(now_bj)`。
  - `cl_session`：main() 入口静默即退出（`--force` 手动豁免；`--dry-run` 豁免）；
    等待循环与捕捉循环内静默期一律分段睡（≤30min 一段）不开捕捉。
  - `cl_schedule._clamp_quiet`：目标触发时刻（首场 tip−2h 或 ASAP）落在窗口内 →
    直接排到窗口结束（00:00），任务不空跑。20:07 实测：正常触发被拦退出，
    dry-run 正常显示计划。
- **测试**：`tests/test_cl_quiet.py` 5 例（窗口内/外、边界半开、钳制移动/保留）。
- 注意：静默期跨到明早的注单结算顺延到 00:00 后的 CL 会话补做（settle 幂等）。

### 10.94 2026-11-20 333 抓价两个隐性故障（骨架屏卡死 + 港式赔率）- **现象**：11-20 07:46/08:27 两轮「2026-11-20 no cards」，同日 08:31 只入库
  独赢（`2 parsed (moneyline)`），让分/大小全丢。
- **根因 1（加载竞态）**：headless 游客打开同一 URL 偶发卡骨架屏——页面
  根本没发出 `/product/business/...` 盘口请求，45s 内 `simple-handicap-layout`
  一直是空壳。普通浏览器/重跑正常，属随机。**不是**「当日盘换页面」（此前猜测错误）。
- **根因 2（赔率格式）**：临近开赛 333 把让分/大小切成**港式赔率**（0.91 = 欧式
  1.91、1.00 = 2.00），独赢仍是欧式；旧 `_parse_price` 把 <1.0 当非法值直接丢，
  于是只剩独赢。08:26 还是 1.91、08:32 变 0.91，同一场同一页。
- **修法**（`scripts/fetch333_odds.py`）：
  - `READY_JS` 就绪判定：卡片存在 + 双方队名 + 每卡 6 个 `oddsBtn`（让分/大小/独赢）；
    `_collect_cards` 最多 3 次尝试，未就绪先抽一次（保部分数据），仍 0 卡片就
    `reload()` 重试；失败写诊断（URL/卡片数/skeleton 数/正文片段）。
  - `_pair_decimal`：按「两边 1/p 之和」判定欧式（1.00~1.35）还是港式，
    港式 +1 归一；单边缺失或 ≤1.0 按港式补 1。让分/大小/独赢三对分别判定，
    所以同一张卡混格式也能吃。
  - 日志加市场构成（`6 parsed (moneyline/spread/total)`），日志加 `--date` 参数。
  - env：`NBAQ_333_PAGE_ATTEMPTS`（3）/`NBAQ_333_PAGE_TIMEOUT_MS`（45000）/
    `NBAQ_333_CARD_WAIT_MS`（40000）。
- **验证**：08:38 实跑 4 场各 `6 parsed (moneyline/spread/total)`，16 行新数据；
  入库价全为欧式（1.91/1.97/1.92/1.94）；库里无 ≤1.05 的 333 脏价。
  测试 `tests/test_fetch333_odds.py` 7 例（新增港式识别 2 例），全量 328 passed。
- 注意：开赛后早盘页会正常移走比赛，仍会「no cards」，日志已注明
  `games started / not published / page stuck` 三种可能。

### 10.95 2026-11-20 前端全站重做：Liquid Glass（玻璃拟态 2.0）

- **用户流程**：五版 mockup 对比（A2-1 报表卡 / A2-2 时刻表 / A2-3 光谱轨 /
  A2-4 液态玻璃 / A2-5 Calm）→ 用户拍板 **A2-4 Liquid Glass**。
- **实现**（`app/web/styles.css` 整体重写 1500 行，选择器全保留，JS 零改动）：
  - 五层玻璃配方：tint(白.055/.46) + blur(16px) saturate(160%) + 不对称 specular rim
    （顶边最亮）+ 135° sheen(::after) + body 上 4 组彩色光斑（blur 的折射内容）。
  - 玻璃只做 chrome（topbar/tabs/stats/card/chart-card/modal/bp-list/table-wrap/lm-panel），
    数字/表格行实底；蓝渐变 = 可下注专用；绿=赢、红=输、琥珀=赛时。
  - 双主题同语言：深色石墨玻璃（默认）+ 浅色暖白玻璃（day），rim/tint/语义色全套令牌翻转；
    `prefers-reduced-transparency` 全组件实底回退；sw 缓存 v38→v39；theme-color 同步。
  - DESIGN.md 建档（55 令牌 + 组件规范 + 5 条硬约束）；PRODUCT.md 建档（产品事实）。
- **验证**（playwright 实测，1440×900 + 390×844 双视口、双主题、5 个 tab）：
  赛前看板（3 可下注卡蓝边+横幅）、赛时、赛后复盘（纸白记分卡 98:126）、
  收益（16 统计卡+SVG 曲线）、研究图表（9 chart-card，canvas 色取 CSS 变量正常）。
  修一处：`.edge-badge .ev .edge-time` 加 margin-left 8px（EV 与生成时间挤在一起）。
- **顶栏二轮优化**（用户反馈「这部分再优化一下」）：
  - 通栏贴边条 → **悬浮玻璃横梁**：全圆角 22px、margin 14px、阴影加重一档
    （0 14px 40px），与内容卡片分离成"梁上面板"层次。
  - 控件对齐：日期输入/按钮统一 height 40px（原 41/39 混杂）、btn 改 inline-flex
    居中、主题切换按钮定宽 40px 图标钮。
  - 主次分明：刷新 = 蓝渐变 primary（min-width 76px + 更重光晕），抓快照/清缓存 =
    玻璃次级钮；按钮 hover 提升阴影。
  - 副标题 muted → text-dim（浅色玻璃上对比度提高）；logo 44px、三层阴影（外浮 +
    内顶光 + 内底深）更像"发光的玻璃块"。
  - 手机 390px：按钮 white-space nowrap + flex none，修复「抓快照/清缓存」竖排断行。
- 注意：mockup 临时文件（site/_mock_*、app/web/_mock_*）已清理；
  .impeccable/mocks/ 保留五版 mockup 源文件。

### 10.96 2026-11-21 odds-api key 失效 → 换新 key 恢复书源

- **现象**：`.env` 唯一 key `...269229ef`（11-19 换上的）返回 **401 INVALID_KEY**——
  不是额度用尽（used 才 57），是 key 在站点后台被注销/重置。
- **处理**（用户提供新 key）：
  - 实测新 key：remaining=443 / used=57（旧 key 的用量延续到新 key，regenerate 不清额度）。
  - `.env` 首行 `NBAQ_ODDS_API_KEY` 替换为新值。
  - **重启 watch**（kill 8268，guard 120s 拉起新进程读新 .env；不重启不生效）。
  - 手动 `fetch_nba_odds(force=True)` + `store_odds_api(force=True)`：9 场 × 9 书源
    全量回来，入库 104 行；9 家 book 最后抓取时间全部 17:35Z（恢复时刻）。
- **当前额度**：remaining=431 / used=69（本轮验证耗 ~3-5 credit：fetch×3 + store×1）。
  按 2h 闸门 36/天 ≈ 还剩 12 天。下次额度紧张时优先查 401 的 error_code：
  `INVALID_KEY`（key 无效，找用户换）≠ `OUT_OF_USAGE_CREDITS`（额度用尽，等下月）。

### 10.97 2026-11-21 VPS 夜间哨兵上线（干净源，睡觉时段采集不断）

- **背景**：用户新购腾讯云轻量 VPS（硅谷二区，Debian 13.2，2C2G/40G，IP
  43.162.117.228，实例 lhins-qvopge1r，到期 2026-12-20），本机夜间关机导致
  采集与信号推送中断。该机同时跑着用户的 VPN（nginx 8443 / 30000 端口）。
- **安全边界（关键决策）**：333 / hao-tiyu 是博彩域名，**不上 VPS**——
  虽然硅谷区不受国内云合规审计管辖，但 333 对境外机房 IP 的风控更严，
  且 VPS 上只跑 ESPN + The Odds API（合计 10 书源，共识闸门 ≥3 完全满足）。
  333 凭据 / 下单动作 / CL 收盘会话全部留在本机。
- **部署**（SSH 密钥 `~/.ssh/nbaq_vps`，经控制台 TAT 执行命令安装公钥）：
  - 代码 tar 上传 `/opt/nba-quant`（**排除 .env**——config 的 load_dotenv
    override=True 会让代码目录 .env 覆盖 EnvironmentFile，等于泄密）。
  - 凭据 `/etc/nbaq/sentinel.env`（600）：odds key / ntfy / 坚果云。
  - venv（Python 3.13.5 + numpy 2.5.5）+ `python -m app.cli init` 建空库。
  - systemd `nbaq-sentinel.service`（Restart=always，MemoryMax=700M），
    循环 5min：ESPN ingest → odds-api（2h 闸门）→ betssync 只读 → predict
    → ntfy 推送 → 每小时导出 `nbaq/sentinel/<slate>.json`（~450KB）。
  - fail2ban 已装（22 端口对全网开放，防爆破）。
- **本机侧**：watch 启动自动 `pull_recent()`（最近 3 天，幂等合并）；
  手动 `python -m app.cli sentinel-pull --days 3`。合并规则：
  games 按 updated_at 新者胜；odds/injuries 按键比对（SQLite UNIQUE 对
  moneyline 的 NULL line 不去重，必须逐键判断——首个实现踩过，599 行重复）。
- **验证**：VPS 单轮 9 场/64 伤停/导出 uploaded=True；本机 sentinel-pull
  拉回 1 文件、合并 532 行新赔率、1 场状态更新。内存 37MB。
- **分工口诀**：VPS 管"夜里知道"，本机管"醒来下注"。

### 10.98 2026-11-21 哨兵首夜静默 0 推送（空库无历史 → 模型训练失败）

- **现象**：VPS 哨兵整夜每 5 分钟跑完，日志只有 `round slate=...`，
  `signals_bettable`/`pushed` 全是 0；导出包正常（9 场/64 伤停/1000+ 赔率），
  但**一条信号都没推**。本机 watch 侧一切正常（CL/收盘/结算/推送）。
- **根因**：VPS 是空库，只有当日 9 场；`predict_date()` 训练评级模型时
  `ratings.fit` 要求 ≥30 场已完赛，直接抛
  `ValueError: not enough completed games to fit: 0`。而 `scripts/sentinel.py`
  的 round 日志只打 `ingest_error`，`predict_error` 被静默吞掉——所以看起来
  "每轮都成功"。
- **修复**：
  1. `scripts/make_seed.py` 导出 teams + 全部 games（275KB）→
     `deploy/seed_games.sql`；VPS 导入后 1528 场完赛，`preflight ok`。
  2. `scripts/sentinel.py` 新增 `_preflight()`：启动时检查完赛数 <30 直接告警；
     round 日志改为打印 `signals_total` + 全部 `*_error`（ingest/odds_api/
     betsync/predict/export），同类静默失败不再可能。
  3. `deploy/vps_setup.sh` 增加 seed 导入步骤（幂等），`deploy/README.md`
     写明"不做这步哨兵等于白跑"。
  4. `app/jobs/watch.py`：哨兵数据从"只在启动拉一次"改为**每 30 分钟拉一次**
     （`SENTINEL_PULL_INTERVAL`）——本机常驻不重启也能持续合并 VPS 的
     5 分钟粒度快照。
- **验证**：VPS `preflight ok: 1528 completed games`；单轮
  `signals_total=3 signals_bettable=3 pushed=2`；本机 331 tests passed。
- **教训**：常驻脚本的"成功日志"必须覆盖每个阶段的结果，否则"没报错"
  会被误读成"没问题"。

### 10.99 2026-11-21 登录流程定版：333 一律人工登录 + 注单同步通道修正

- **用户决定**：333 登录永远人工手动完成（自动登录/自动重试/快照回灌登录全部停用），
  已写进 skill Step 0。原因：新版前端 token 与设备强绑定，实测 Edge→Chrome 搬
  localStorage 两次都被服务端拒绝并清空 token；且自动重试有风控风险。
- **注单同步通道（GitHub）**：本地库 123MB 超 GitHub 100MB 文件红线，
  force-push data 分支被 pre-receive 拒绝。根因是 predictions 表 13932 行
  （每轮插一行 × details JSON ~5KB）占 68.5MB。处置：每场只留最近 3 条
  （13932→384 行），VACUUM 后库 123MB→61MB；data 分支已用本地权威库
  重新 seed（含今日三单结算）。备份 data/nba.db.bak-20261121。
- **CI 侧隐患**：CI 自己的 data 分支库已 97.1MB，同样在逼近 100MB 红线；
  下次 CI 跑完 restore 61MB 快照即解除。
- 台账注单已推送坚果云（bets-sync --force pushed=true），CI 下轮运行会合并。

### 10.100 2026-11-22 盲区闸门：impact=0 的未评分缺阵不再全盲

- **背景**：LAC@DAL 推出 ML @2.80（edge +8.4%）的幻影信号。排查：Beal /
  Ingram / Miller 三人 out 但影响分全是 0（RAPM 无建议），既有闸门
  `if impact <= 0: continue` 对这类「打分失败的缺阵」完全失明，模型按
  满员计算。与 11-15 鹈鹕事故同型——人工 Step 1.5 核查能拦，管线拦不住。
- **实现**（commit `215b52f`，10 tests）：`apply_injury_gate` 增加盲区档：
  - 打分失败（players 表有出场痕迹但 RAPM 无建议）≥1 个 → 拦下注侧信号；
  - 名字无法核实（players 表无行）≥2 个 → 拦（1 个可能是纯板凳不误伤）；
  - manual 手设 0 分 = 人工确认无影响，不进盲区；
  - 大小分两侧任一触发即拦（缺核心得分手时总分方向不可知，保守双杀）。
  - 阈值 env 可调：`NBAQ_INJURY_GATE_UNSCORED_PLAYED`（默认 1）/
    `NBAQ_INJURY_GATE_UNRESOLVED`（默认 2）。
- **实测**：LAC@DAL ML 被拦（注明 Ingram/Miller），MEM@MIN 小分与
  BOS@SAC 让分正常通过；341 tests 全绿；VPS 哨兵同步更新。
- **遗留**：打分失败的根因（ESPN 名 ↔ PBP 名变体、赛季未出场）未修，
  闸门是兜底而非根治；后续可做名字归一化让 RAPM 直接吃进这些球员。

### 10.101 2026-11-22 额度告急 → VPS 哨兵 odds-api 降频 2h→4h

- **现象**：一夜消耗 ~75 credit（remaining 500→341），三方（本机 / VPS / CI）
  各有独立 2h 闸门、互不通气，实测 ~5.8 credit/小时，按此速度约 2.5 天见底。
- **处置**：`NBAQ_ODDSAPI_MIN_HOURS` 本来就是 env 可调项（config 第 149 行），
  无需改代码——VPS `/etc/nbaq/sentinel.env` 追加 `NBAQ_ODDSAPI_MIN_HOURS=4`
  并重启哨兵（preflight ok 验证）。本机与 CI 维持 2h。
- **注意**：收盘窗口（开赛前 2h）仍按 `ODDS_CLOSE_FETCH_MIN_HOURS=2` 豁免，
  即临近开赛仍会有 2h 节奏的抓取——收盘线不能省。
- **预期**：总消耗降到 ~30/天，341 额度可撑 ~11 天；12 月初额度重置前若仍紧张，
  再把 CI 的 odds-api 抓取去掉（CI 只留 ESPN + 收盘快照）。

**10.101 续（同日决定：方案 B）**：三方 4h 仍只能撑 ~6 天（54 credit/天），
撑不到 12-01 重置。按用户拍板执行 **B：CI 不再消费 The Odds API**——
两条 workflow 的 env 删掉 `NBAQ_ODDS_API_KEY`（`theodds.store_odds_api`
无 key 直接返回「未配置，跳过」），CI 只留 ESPN 刷新 Pages 看板。
`odds_api_state.json` 不在 data 分支，无历史包袱。
剩余消耗 = 本机 18 + VPS 18 = **36/天**，338 额度 → **约 9.4 天**（到 12-01 重置）。
代价：Pages 看板盘口只剩 ESPN 单书源（9 家共识仍由本机/VPS 各自维护；
本机 export_static 也会把多书快照带给手机端）。
**10.102（2026-11-23）抓单两个新坑：系统代理 403 + 修剪误删跳过盘口**

1. **登录一直转圈 = 系统代理没关**。Clash Verge 的 `verge-mihomo` 仍在跑，
   `HKCU\...\Internet Settings\ProxyEnable=1`（127.0.0.1:7897），Edge 走代理
   出口被判受限地区：前端 `gle-tiger-fluid.*` 的 `index-*.js` / `html-bootstrap.js`
   全 403 → 页面白屏/按钮转圈。用 `curl --noproxy "*"` 对照 200 即可定位。
   处置：临时 `ProxyEnable=0`（备份原值）→ 重开浏览器；同步完再恢复。
   站点当天又换了 CDN 域名（`ypfes11fi.com` / `csporm03.com`），与本次故障无关。

2. **修剪逻辑把"跳过导入"当成"平台已删除"，误删 4 笔真实单**。
   `find_prunable` 只拿到 `imported_refs`（成功入库的 ref），而
   `h-ou` / `a-ou`（单队总分）、`ou_q1`（第一节总分）在 MARKET 里没有映射，
   被 `to_bet` 跳过 → 它们的 `hao-*` 既不在快照集合里、又落在 7 日窗口内 →
   被当成"平台已删除"，删除并写云端墓碑（净 +3.02u 从台账消失，跨设备传播）。
   修复：
   - `parse_market()` 支持 `market` 带 `/ov` 后缀与 `h-`/`a-` 前缀，
     新增 `ou_q1→total_1st`、`h-ou|a-ou→total_team`（单队让分仍拒绝，避免记错）；
   - `find_prunable(..., snapshot_refs=)`：**快照里出现过的 ref 一律不删**，
     不管它有没有成功导入；
   - 手工把 4 条误写墓碑从云端 `deleted.json` 移除，再重跑导入恢复（新 id）。

3. 本次同步结果：46 笔近 7 日已结单全部入库，逐条 `netWinAmount` 对齐
   （快照合计 −1.98u，快照内 0 缺、0 差异），真实台账
   **120 单全结（56W/63L/1P，249u，−8.56u，ROI −3.4%）**，0 未结；
   窗口外 74 笔历史单保留；清理撞车模拟单 1 笔；新增 3 个回归测试（319 passed）。

**10.103（2026-11-24）−2.00 污染复燃：结果不一致的分支绕过了 authoritative**

- **现象**：333 权威导入后本地 `won/+1.96`（`hao-261123082248-ajNfgT`），
  跑一次普通 `bets-sync`（非权威合并云端台账）就被改回 `lost/−2.00`；
  `--force` 再把它推回云端 → 污染回路复燃，四处核对从 −22.16 变 −26.12。
- **根因**：`merge_rows` 的覆盖条件写成
  `cur_result != incoming or (authoritative and profit 不同)`——
  「结果不一致」这一支**与 authoritative 无关**，云端 CI 自结算的保守值可以翻转平台结果。
  10.90 那次只堵了「同结果、profit 不同」，漏了「结果不同」。
- **修复**：改为
  `cur_result == "open" or (ref 是 hao- and authoritative and (结果或 profit 不同))`，
  即**只有 333 权威导入能改已结算单的结果/盈亏**；非权威合并只补空字段。
  原 `test_hao_platform_result_overrides_local_settlement` 改成显式 `authoritative=True`，
  新增 `test_non_authoritative_merge_never_flips_settled_result`（345 passed）。
- **本次同步**：50 笔近 7 日已结单全部入库（10 新增 / 1 更新 / 0 跳过 / 0 修剪），
  逐条 `netWinAmount` 对齐（快照合计 −4.32u）；真实台账
  **132 单全结（60W/71L/1P，281u，−22.16u，ROI −7.9%）**，0 未结；
  清理撞车模拟单 5 笔；333 余额 82.16 → 78.56（与近两日 −3.60u 一致）。
- **操作提示**：权威导入后若怀疑云端还有旧值，直接 `bets-sync --force`
  现在安全（非权威拉取不会再翻转结果）；急用时也可只推不拉（跳过云端合并）。

**10.104（2026-12-04）WebDAV 从坚果云迁到自有 VPS（自签证书 + nginx dav-ext）**

- **起因**：坚果云免费流量额度耗尽，`TrafficRateExhausted — The free rate is 25
  while you want to consume 112569`；上传/PROPFIND 正常，**任何 GET 都 403**，
  导致本机 `bets-sync` 与 CI 同步步骤全红。
- **服务端**：VPS `43.162.117.228` 装 `libnginx-mod-http-dav-ext`，在
  `/etc/nginx/snippets/nbaq-dav.conf` 暴露 `location /nbaq-dav/`
  （`alias /var/www/nbaq-dav/`，`auth_basic` + htpasswd `nbaq`，PUT/GET/DELETE/
  MKCOL/COPY/MOVE/PROPFIND），挂在面板的 8443 与 9443 两个 server 上。
  - 坑：`sui-https` 有 server 级 IP 白名单，`/nbaq-dav/` 必须在 location 内
    写 `allow all;` 才能覆盖继承，否则一律 403。
  - 访问路径：`https://43.162.117.228:9443/nbaq-dav/`（`/nbaq` 目录布局不变：
    `bets.json`、`static.json`、`deleted.json`、`inbox/`、`sentinel/`）。
- **客户端**：`app/config.py` 新增 `NBAQ_WEBDAV_CA`/`NBAQ_WEBDAV_VERIFY`，
  `webdav._client()` 优先用 CA 文件做信任锚；自签证书已入库
  `scripts/nbaq-webdav-ca.crt`（CN/SAN = 43.162.117.228）。顺手修了
  `list_files` 把目录 href 当文件的 bug（PROPFIND 的 collection 以 `/` 结尾）。
- **VPS 哨兵**：`/etc/nbaq/sentinel.env` 指向 `http://127.0.0.1:8443/nbaq-dav/`
  （本机回环，不走公网 TLS），重启后一轮 `uploaded=True`。
- **CI**：两条 workflow 增加 `NBAQ_WEBDAV_URL`/`NBAQ_WEBDAV_CA`，并在
  `odds-refresh` 里给同步步骤加 `continue-on-error: true`——同步挂了不再阻断
  Pages 部署与 data 分支持久化。
- **验证**：本机 PUT/GET/LIST/MOVE/DELETE 全通；`sentinel-pull --days 3`、
  `bets-sync --force`、`bets-sync --push-static` 均成功；GitHub secrets 已用
  API 更新为 `nbaq` + 新密码。

**10.105（2026-12-04）好体育镜像恢复：API 主机换代 + checksum 改为运行时发现**

- **起因**：旧镜像的 API 主机 `0062zyayk-...dovpkzr.com`、`gle-nwapi.irkcx.com`
  DNS 已失效，`gle-nwapi.oszxcb.com` 证书域名不匹配，`live_odds` 长期为空。
  用户给出新盘口地址 `39484.app`。
- **新机制**：新版白标把 API 地址和 checksum 放进页面 `window._env_` /
  `/api/v1/env`（`__c` 字段用 nonce 做流密码加密）。实测可用组合：
  - `333fzwno98.app` → `https://gle-nwapi.esponfcl30200.app`
  - `39484.app` → `https://war-nwapi.fbbaehey30202.app`
  checksum **每次页面加载轮换**（写在 `/client.js?n=...` 的
  `window._env_["x-checksum"]`），不能静态写死。
- **改动**：`app/ingest/hao.py` 的 `MIRRORS` 换成上面两套；新增
  `_ensure_checksum`（TTL 600s，失败即清空重取），`_discover_checksum`
  支持从 `client.js` 解析；旧的 39374 保留作最后兜底。
- **验证**：`fetch_nba_matches()` 返回 4 场（PHI@ATL、SA@DAL、BOS@DET、MEM@POR），
  `parse_market` 正常解析 ml/ah/ou；`store_nba_odds` 对 12-04、12-05 各写入
  12 条 `book='hao-tiyu'`；`pytest` 345 passed。
- **注意**：`x-checksum` 里的域名必须用**网页镜像域名**（如 39484.app），
  不是 API 主机；用 API 主机签名会 403。

**10.106（2026-12-04）本机 watch 改为「只在明确指令下开启」**

- **用户规则**：本机 `watch` 不再随开机/守护自动启动，必须由用户说「开 watch」
  才启动；未授权时保持停止。
- **实现**：新增停机标志 `data/watch.off`（本机状态，不入库）：
  - `watch_guard` 见到标志就只记录 `paused`，不再自动拉起 watch；
  - `alive_monitor` 把这种情况判为正常（`paused by data/watch.off`），不发告警；
  - `scripts\watch-ctl.ps1 stop` 写标志、`start` 清标志并立即启动。
- **当前状态**：watch 已停，`watch_guard` 在跑但处于 paused；serve(8000) 与
  CL 计划任务不受影响。要恢复自动化时：`watch-ctl.ps1 start` 或明确指令。

**10.107（2026-12-09）全量迁移到 VPS：本机停跑，watch/serve 常驻服务器**

- **用户决策**：本机不再跑任何常驻任务，watch + serve 全部迁到 VPS
  `43.162.117.228`（Debian 13 / Python 3.13.5 / 2G 内存），本机只保留代码仓库
  与历史库备份。
- **安全边界（沿用 10.97）**：VPS **不访问 333 / hao**——实测 `gle-nwapi.*`
  从机房 IP 请求 API 一律 403（ESA / Cloudflare），且属既定的合规边界。
  因此 VPS 侧设 `NBAQ_SENTINEL_CLEAN=1`，只跑 ESPN + The Odds API + Hoops。
  之前 `store_live_odds`（滚球快照）没受该开关约束，已补 gate（commit `915a715`）。
- **部署方式**：`/opt/nba-quant` 用 `git clone` 最新 main + `rsync` 覆盖，
  排除 `.venv` / `data` / `site` / `.env`；凭据只放 `/etc/nbaq/watch.env`（600），
  代码目录**不放 .env**（config 的 `load_dotenv(override=True)` 会让它覆盖
  EnvironmentFile，等于泄密）。
- **服务**：`nba-quant-watch.service`（Restart=always，MemoryMax=900M）、
  `nba-quant-serve.service`（127.0.0.1:8000，MemoryMax=600M）；
  原 `nbaq-sentinel.service` 已 stop + disable（watch 覆盖了它的职责）。
- **面板外网访问**：云防火墙只放行 9443/8443，8000 不通。在既有 `sui-https`
  （9443）加 `location /nbaq-panel/` 反代到 127.0.0.1:8000，并单独加
  `auth_basic`（复用 `/etc/nginx/.htpasswd-nbaq`，即 WebDAV 的 `nbaq` 账号）——
  server 级 IP 白名单对移动网络（IPv6）不友好，用 basic auth 覆盖。
  访问：`https://43.162.117.228:9443/nbaq-panel/`。
- **数据**：本机库（与 data 分支一致，132 单 / −22.16u）上传覆盖 VPS 旧库
  （旧库是哨兵自己 settle 的 −23.36，偏差 1.20u）。`bets-sync` 走
  `http://127.0.0.1:8443/nbaq-dav/` 回环，验证 pull 正常。
- **本机清理**：`data/watch.off` 已写；`startup` 里的 `nbaq-serve.vbs` /
  `nbaq-watch.vbs` 移到 `data/startup-disabled-*.txt`；两个守护进程已杀；
  8000 已关闭。恢复方法见 `scripts/watch-ctl.ps1 start` / `serve-ctl.ps1 start`。
- **备份策略**：VPS 库备份保留 4 份（`NBAQ_BACKUP_KEEP=4`），单份 120MB，
  目录约 480MB；磁盘 39G 用 14%。
- **未解决**：本机 GitHub 直连不稳（`github.com:443` 连接重置，`api.github.com`
  正常），本次两个 commit 用 token URL 推送成功；VPS 侧 git 正常。

**10.108（2026-12-09）本机开机自启全清 + 取消 18:30 自动关机**

迁移 VPS 后的收尾。本机不再承担任何采集/服务职责，所以自启和定时关机一并撤除：

- **AutoShutdown1830**：计划任务由 `Ready` 改为 `Disabled`（不是删除，便于恢复）。
  复核：系统内已无任何 `shutdown` 动作的计划任务处于启用状态。
- **Startup 文件夹**：`nbaq-serve.vbs` / `nbaq-watch.vbs`（早先迁移时已移走）外，
  本次把剩余的 `Breeze TTS 2.lnk` 也移出。Startup 现在为空。
  被移走的文件统一放在 `data/startup-disabled-*.bak`，需要恢复时移回
  `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup` 即可。
- **注册表 Run**：无任何 nbaq/nba/quant 项；剩下的 OneDrive / 阿里云盘 /
  KlingAI / 豆包 / Edge 自启为用户日常软件，未动。
- **Windows 服务 / 计划任务**：无 nbaq 相关残留。
- **电源设置保持不变**：AC 30 分钟、DC 15 分钟自动睡眠。本机已无常驻任务，
  睡眠不影响任何数据链路；如需本机长期在线（远程查看历史库），再单独调整。

**10.109（2026-12-09）本机第三方自启也全部关闭**

用户要求把日常软件的登录自启一并停掉（本机已不承担任何常驻任务，减少开机负载）。

- **HKCU\...\Run 全清**（6 项）：`OneDrive`、`com.alicloud.smartdrive`（阿里云盘）、
  `Microsoft.Lists`（OneDrive 同步服务）、`com.klingai.local.app`、`doubao`、
  `MicrosoftEdgeAutoLaunch_*`。
  备份：`data/startup-disabled-HKCU-Run-20261209.reg`（`reg import` 可整体恢复）。
- **OneDrive 登录启动计划任务**：`OneDrive Startup Task-S-1-5-...` 置 Disabled
  （只禁这一个；`OneDrive Reporting Task` / `Standalone Update Task` 是更新检查，
  不产生登录自启，保留）。
- **复核**：HKCU/HKLM 的 Run / RunOnce / Wow6432Node Run 均无残留；
  `StartupApproved` 无条目；Startup 文件夹为空；HKLM Run 仅剩系统
  `SecurityHealth`（未动）。
- **未动**：电源计划（AC 30min / DC 15min 睡眠）、系统服务。
- **注意**：本次只停「自启」，不杀已在运行的实例。OneDrive / 豆包 / KlingAI /
  Edge 当前仍在本会话运行；下次登录不会再自动起来。

**10.110（2026-12-09）GitHub「Select an account」弹窗根治**

- **现象**：每次 git 拉取/推送都弹 GitHub 账号选择框，选项里除了 `gem08166`
  还多出一个 `x-access-token`。
- **根因**：12-09 下午 GitHub 直连不稳（`github.com:443` 连接重置），我改用
  `https://x-access-token:<token>@github.com/...` 形式重试推送十余次；GCM
  （Git Credential Manager）把 URL 里的用户名 `x-access-token` 当成第二个账号
  写进 Windows 凭据管理器：
  `LegacyGeneric:target=git:https://x-access-token@github.com`。
  之后任何 git 操作 GCM 都认为"有两个账号可选"，于是弹框。
- **修复**：
  1. `cmdkey /delete:"LegacyGeneric:target=git:https://x-access-token@github.com"`；
  2. `git credential approve` 把 token 以 `username=gem08166` 正确写入
     `LegacyGeneric:target=git:https://github.com`；
  3. 关闭交互弹窗三重保险：
     `git config --global credential.interactive false`、
     `credential.guiPrompt false`、
     用户环境变量 `GCM_INTERACTIVE=never` + `GIT_TERMINAL_PROMPT=0`。
- **验证**：`git push origin main`（普通 remote，不带 token）rc=0，
  `adf4edd..0979725` 推送成功，全程无 GCM 进程、无弹窗；
  凭据列表只剩 `gem08166` 一条，remote URL 不含 token。
- **教训**：以后 GitHub 抽风只重试普通 `git push`，**不要**把 token 拼进
  remote URL——GCM 会把它当账号存下来，且不会自动清理。

**10.111（2026-12-09）「请检查 ESPN 接口」是误报：NBA 全联盟休赛日**

- **告警原文**：`ALERT: 赛程 2026-12-09 连续 6 轮拉到 0 场比赛，请检查 ESPN 接口`（ntfy）。
- **核查**：ESPN 接口完全正常——原始响应的 `leagues` 是 `NBA`、
  `events` 是空数组；前后日期都有比赛（12-07 四场、12-08 两场、
  **12-10 十三场**、12-11 一场）。2026-12-09 是联盟排定的休赛日。
- **根因**：watch 的空赛程健康检查只看「连续 N 轮 0 场」，
  把「当天没比赛」和「接口坏了」混为一谈。
- **修复**（`app/jobs/watch.py`）：达到阈值时先跑 `_espn_neighbors_have_games()`，
  查前后各一天：
  - 任一侧有赛程 → 判定休赛日，打日志、不告警，且本 slate 记录在
    `rest_day_slate` 里不再重复探测；
  - 两侧都空 → 保留原告警（真故障仍可发现）；
  - 探针抛异常 → 返回 False（宁可告警，不吞真故障）。
- **测试**：新增 `tests/test_watch_empty_slate.py` 3 例（休赛日、真故障、
  探针异常），pytest **348 passed**。
- **部署**：SFTP 直传 `/opt/nba-quant/app/jobs/watch.py` + 重启服务；
  VPS 实跑 `_espn_neighbors_have_games("2026-12-09") == True`，确认按休赛日处理。
  重启前的日志已备份为 `data/watch.log.pre-restart-*`。

**10.112（2026-12-11）僵尸状态补拉阈值 60 → 15 分钟**

- **触发**：复盘 2026-12-10 HOU@LAC 时发现，ESPN 早已给出终场 127-113，
  本地库却停在「Q4 7:11、103-91」，直到手动补拉才更新。
- **根因**：跨 slate 的晚场（这场 03:30Z 开球，ET 早已跨日）结束后，
  只有 `stale_slate()` 会去补拉，而它的节流阈值是 `min_age_minutes=60`——
  最后一条实时记录 05:41，要等到 06:41 才修。终场比分与结算因此最多延迟
  一小时。
- **判据**：赛中采样间隔是 2 分钟（`LIVE_INTERVAL`），15 分钟没有任何
  更新基本可断定比赛已结束；CI 的 `watch --once` 是 30 分钟一轮，
  15 分钟阈值不会让同一 slate 被连续拉两次。
- **改动**：`stale_slate(..., min_age_minutes=15)`；同步更新原测试；
  新增 1 例（16 分钟前更新→补拉、10 分钟前更新→不补拉）。
  pytest **349 passed**。
- **部署**：SFTP 直传 VPS + 重启，实测默认值 15、`stale_slate` 当前返回 None
  （无僵尸 slate）。
- **附**：当日手动补拉 2026-12-10 后，13 场全部 FINAL，
  `settle.settle()` 返回空（该 slate 无真实注单待结算）。

**10.113（2026-12-24）VPS 独立回测（备份库隔离跑，不碰生产库）**

- **隔离方式**：`config.py` 支持 `NBAQ_DB` / `NBAQ_DATA_DIR` 两个环境变量；
  且 `/opt/nba-quant` 下**没有 `.env`**（`load_dotenv` 不会覆盖环境变量），
  所以把备份库拷到 `/tmp/qa-backtest/nba.db`、报告输出指到
  `/tmp/qa-backtest/data/`，即可完全不触碰生产库与 `data/` 下的既有报告。
  注意：**Debian 13 的 `/tmp` 是 tmpfs（987M，占内存）**，315MB 的库拷贝直接吃
  内存——跑完立即删，used 从 1529MB 回落到 1222MB。
- **回测库**：`nba-20261224-050149.db`（315MB，integrity ok；
  1757 场 / 1750 已完赛 / 75424 盘口 / 51089 预测 / 278 注单，
  slate 2025-10-21 ~ 2026-12-23）。
- **walk-forward 回测**（`backtest --test-start 2026-01-01`，**1182 场**）：
  - 分差 MAE **11.81**（RMSE 15.11，bias +0.25）
  - 总分 MAE **15.13**（RMSE 18.89，bias +1.04）
  - 主胜 Brier **0.2100**，方向命中率 **67.6%**
  - 让分命中率 **45.9%**（n=423）· 大小分 **46.4%**（n=427）——都低于 50%，
    与 10.110 的结论一致：让分/大小分方向没有可用的超额信息。
  - 按月最差：2026-10 margin MAE 13.26（赛季初样本收缩期）；最好 2026-11 的 11.14。
- **冻结 holdout**（split 0.7：训练 1178 场 2025-10-21~2026-04-06，
  测试 **501 场** 2026-04-07~2026-12-23）：
  - 分差 MAE **12.857** vs 常数基线 12.941 —— 优势仅 **0.08 分**，几乎打平；
  - 总分 MAE **16.345** vs 基线 15.941 —— **输给常数基线 0.40 分**；
  - Brier **0.2414**（基线 0.25）、方向 60.7%、ECE 0.1125；
  - **总分 bias +7.97**：模型在测试期系统性高估总分近 8 分，这是
    12 月多个大分爆冷的共同来源，也是比让分更值得先修的点。
- **清理**：`/tmp/qa-backtest`（302MB，tmpfs）已删；旧备份 2 份
  （`nba-20261221-050102.db` 267MB、`nba-before-migrate-20261209-135704.db` 140MB）
  已删，backup 目录剩最新 3 份共 850MB；磁盘 11G → 10G；
  生产库 md5 前后一致（`fe465e48…`、mtime 未变），watch/serve 全程 active。
