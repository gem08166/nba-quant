from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from dotenv import load_dotenv  # noqa: E402

# 支持 .env 文件（gitignore 内，存放 API key 等敏感配置）。
# override=True：.env 是密钥的唯一权威。否则常驻进程（watch_guard 拉起）会
# 继承启动时的旧环境变量，改了 .env 也不生效（2026-11-18 换 odds key 踩过）。
load_dotenv(ROOT / ".env", override=True)
DATA_DIR = Path(os.getenv("NBAQ_DATA_DIR", ROOT / "data"))
DB_PATH = Path(os.getenv("NBAQ_DB", DATA_DIR / "nba.db"))
RAW_DIR = DATA_DIR / "raw"
WEB_DIR = Path(__file__).resolve().parent / "web"

# Decision thresholds
EDGE_THRESHOLD = float(os.getenv("NBAQ_EDGE", "0.05"))
MIN_EV = float(os.getenv("NBAQ_MIN_EV", "0.01"))
KELLY_FRACTION = float(os.getenv("NBAQ_KELLY", "0.25"))
MAX_STAKE_PCT = float(os.getenv("NBAQ_MAX_STAKE", "0.03"))

# 共识新鲜度：某市场新鲜书源少于该数量时，回退到全量书源并标记 stale。
# 只用 1-2 家新鲜书源会让共识退化成单书，比"略旧的 12 家共识"更差。
MIN_FRESH_BOOKS = int(os.getenv("NBAQ_MIN_FRESH_BOOKS", "3"))
# 大冷门 ML 闸门（2026-11-19）：赔率 ≥ 该值的胜负信号一律降级观察。
# 数据依据：ML 赔率 ≥4.0 的已结算单 7 单仅 1 胜、ROI −36%（厚尾模型系统性高估冷门）。
ML_UNDERDOG_MAX_PRICE = float(os.getenv("NBAQ_ML_UNDERDOG_MAX", "4.0"))
# CL 会话静默窗口（北京时间小时，含头不含尾；2026-11-19 用户规则：
# 晚上七点至十二点前不再跑 CL——晚间不启动、不捕捉、不推送）。
CL_QUIET_START_H = float(os.getenv("NBAQ_CL_QUIET_START", "19"))
CL_QUIET_END_H = float(os.getenv("NBAQ_CL_QUIET_END", "24"))

# 夜间哨兵（2026-11-21）：VPS 只跑干净源（ESPN + The Odds API），跳过博彩站源。
# 原因：333/hao-tiyu 是博彩域名，国内云 VPS 访问会被服务商合规审计（TLS SNI 明文）。
# 开启后 watch 跳过 hao/hoops/settle/betssync/simulate，只做采集+预测+推送+导出。
SENTINEL_CLEAN = os.getenv("NBAQ_SENTINEL_CLEAN", "0") == "1"

# 信号有效期：超过该小时数未更新（或比赛已开赛/结束）即标记过期，
# 不再计入「信号/可下注」统计，也不出现在可下注面板。
SIGNAL_MAX_AGE_HOURS = float(os.getenv("NBAQ_SIGNAL_MAX_AGE_HOURS", "12"))

# Sharp 锚定共识（散户真实 edge 来源的转变：模型 vs 全体共识 → 软书 vs sharp 书）。
# 开启后：若共识里有 sharp 书源（如 Pinnacle），fair 概率取 sharp 书去水值，
# 软书价格只用来回答"哪里能拿到价"；signals 额外输出 sharp_ev（按 sharp 公允
# 概率对最优软书价的纯价差 EV，不依赖模型）。无 sharp 书源时自动回退全体共识。
SHARP_ANCHOR = os.getenv("NBAQ_SHARP_ANCHOR", "0") == "1"

# 同场互斥：让分与胜负高度相关（大让分 ≈ 高胜率），同场两者同时触发信号时
# 只保留 EV 最高的一条为可下注，另一条降级为观察（防止相关性叠加仓位）。
MUTUAL_EXCLUSIVE = os.getenv("NBAQ_MUTUAL_EXCLUSIVE", "1") == "1"

# 信号可下注（bettable）标注的共识深度要求：低于此书源数的信号只算观察。
BETTABLE_MIN_BOOKS = int(os.getenv("NBAQ_BETTABLE_MIN_BOOKS", "3"))
# 最优价相对共识中位价的离群容忍（超过视为"拿不到的价"，只观察不下注）。
BETTABLE_PRICE_OUTLIER = float(os.getenv("NBAQ_BETTABLE_PRICE_OUTLIER", "0.08"))

# B 路（价格闸门）：可下注要求「能拿到的价」本身优于公允概率至少这么多。
# fair × price_consensus − 1 是不含模型观点的纯市场 EV；0 表示只要不亏水就放行。
# 实测（2026-11-13，70 条已结算信号）：该值中位数 −3.78%（就是水位），
# 仅 2% 的信号 ≥ +2%——硬开这个闸门等于停牌。故默认只记标志不拦单，
# 需要"只在价格真有优势时下注"时设 NBAQ_PRICE_GATE=1。
MIN_MARKET_EV = float(os.getenv("NBAQ_MIN_MARKET_EV", "0.02"))
PRICE_GATE = os.getenv("NBAQ_PRICE_GATE", "0") == "1"

# A 路（校准）：开关。开启时 predict 读取 calibrators 表，Platt 校准后的概率
# **始终计算并写入 signal_log.p_calibrated**（供 A 路积累数据与离线回测）；
# 但信号/可下注闸门是否使用校准概率由 CAL_SIGNALS 单独控制——
# 时间外样本实测（2026-11-13，498 样本，切分 2026-02-11）：校准闸门选出的
# 子集 ROI −36.4%，比全量基线 −14.5% 更差（校准只会挑出最极端的模型分歧，
# 而那是历史亏得最多的部分）。默认保持决策 D：闸门用原始概率，继续观察。
CALIBRATION = os.getenv("NBAQ_CALIBRATION", "1") == "1"
CAL_SIGNALS = os.getenv("NBAQ_CAL_SIGNALS", "0") == "1"

# How much weight to give the model vs the market line when pricing.
# 0.55 is deliberately conservative: single-book free lines are noisy, and
# early-season team ratings are stale. Set NBAQ_MARKET_BLEND=1.0 for pure model.
MARKET_BLEND = float(os.getenv("NBAQ_MARKET_BLEND", "0.55"))

# Uncertainty floors (points). Calibrate these with backtest data.
SIGMA_MARGIN_FLOOR = float(os.getenv("NBAQ_SIGMA_MARGIN", "10.5"))
SIGMA_TOTAL_FLOOR = float(os.getenv("NBAQ_SIGMA_TOTAL", "13.5"))

# 去水方法（2026-11-13 锚审计 + 9866 条快照对比后选 shin）：乘法去水保留市场
# 自身的 favorite-longshot bias（冷门高估 ~3pp、大热门低估 ~6pp），shin 在
# 尾部一致改善且 Brier 略优；z=0 时退化为乘法，spread/total 几乎无差别。
# "multiplicative" 可切回旧行为。
DEVIG_METHOD = os.getenv("NBAQ_DEVIG", "shin")
# σ 样本外缩放：样本内残差系统性低估样本外误差（实测 margin 14.51 vs RMSE 15.21），
# 用 walk-forward RMSE 比值放大，消除定价过度自信（第三方审查 P1-4）。
SIGMA_OOS_SCALE_MARGIN = float(os.getenv("NBAQ_SIGMA_SCALE_MARGIN", "1.048"))
SIGMA_OOS_SCALE_TOTAL = float(os.getenv("NBAQ_SIGMA_SCALE_TOTAL", "1.014"))

# Optional bearer token for the API. Empty = disabled (personal LAN use).
API_TOKEN = os.getenv("NBAQ_TOKEN", "")

# 伤停自动采纳与闸门（0.87）：ESPN 伤停 → RAPM 建议自动写入 injuries.impact，
# bettable 信号按下注侧缺人合计分值降级观察。impact 单位 = 净胜分点。
# A/B 验收（2026-11-15，76 场）：auto 采纳 MAE margin 略差（11.13→11.35）、β 持平
# （0.108→0.103，n=66 不显著），RAPM×0.8/0.4 粗粒度修正无净改善 → 默认关，
# 只保留闸门（只拦不修）+ signal_log 快照积累；等快照多了校准系数后再评估开启。
INJURY_AUTO_APPLY = os.getenv("NBAQ_INJURY_AUTO_APPLY", "1") == "1"
INJURY_GATE_ENABLE = os.getenv("NBAQ_INJURY_GATE_ENABLE", "1") == "1"
INJURY_GATE_POINTS = float(os.getenv("NBAQ_INJURY_GATE_POINTS", "3.0"))
# 盲区闸门（0.99）：impact=0 且非 manual 的 out/doubtful 是「未评分缺阵」——
# 既有闸门对它们全盲（2026-11-21 LAC@DAL：Beal/Ingram/Miller 三人 out 全是
# 0 分，模型以为满员，推出幻影 edge）。分两档拦截：
# - 打分失败（本赛季有出场痕迹但 RAPM 无建议）≥1 个即拦；
# - 名字无法解析（players 表无行，无法核实是否角色球员）≥2 个才拦。
INJURY_GATE_UNSCORED_PLAYED = int(os.getenv("NBAQ_INJURY_GATE_UNSCORED_PLAYED", "1"))
INJURY_GATE_UNRESOLVED = int(os.getenv("NBAQ_INJURY_GATE_UNRESOLVED", "2"))

# ESPN 旧域名 site.api.espn.com 自 2026-12-04 起对本机与 VPS 同时返回 403
# （Akamai Access Denied，换 UA/Referer 均无效）；站点前端实际走
# site.web.api.espn.com，接口路径与返回完全一致，故默认切到新域名。
# 保留 NBAQ_ESPN_BASE 环境变量，便于日后再次切换而不改代码。
ESPN_BASE = os.getenv(
    "NBAQ_ESPN_BASE",
    "https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba",
)
USER_AGENT = "nba-quant-personal/0.1 (research)"
REQUEST_TIMEOUT = float(os.getenv("NBAQ_TIMEOUT", "25"))
REQUEST_SLEEP = float(os.getenv("NBAQ_SLEEP", "0.25"))

# Closing-line capture: refresh odds for games starting within this window.
# 180 分钟：GitHub cron 实测约 1 小时一跳（调度抖动），120 分钟只有 2 次机会，
# 放宽到 180 给 3 次兜底。settle 取「开赛前最后一笔」快照，放宽窗口只会增加
# 捕捉机会，不会让 CLV 用到更旧的价。
CLOSING_WINDOW_MIN = float(os.getenv("NBAQ_CLOSING_WINDOW", "180"))

# Push notifications. Any provider left empty is disabled.
NTFY_SERVER = os.getenv("NBAQ_NTFY_SERVER", "https://ntfy.sh")
NTFY_TOPIC = os.getenv("NBAQ_NTFY_TOPIC", "")
TELEGRAM_BOT_TOKEN = os.getenv("NBAQ_TG_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("NBAQ_TG_CHAT_ID", "")

# Background watch loop
WATCH_INTERVAL = float(os.getenv("NBAQ_WATCH_INTERVAL", "300"))
# 有比赛进行中时的采样间隔：赛中价格/胜率变化快，15 分钟一个点不够做校准
LIVE_INTERVAL = float(os.getenv("NBAQ_WATCH_LIVE_INTERVAL", "120"))
# 本机把「滚球盘口」小文件推到坚果云（手机快速通道，不碰台账/静态站）
LOCAL_PUBLISH_LIVE = os.getenv("NBAQ_LOCAL_PUBLISH_LIVE", "0") == "1"
# 赛时每隔多少分钟主动 workflow_dispatch 一轮 CI（0=关闭）。
# GitHub 对 schedule 限流到约 1 小时，dispatch 不受限；只在本机开着时生效。
CI_TRIGGER_MINUTES = float(os.getenv("NBAQ_CI_TRIGGER_MINUTES", "0"))

# The Odds API（多书源共识）。支持多 key 轮换：逗号分隔，按序消耗，
# 某个 key 429/额度尽自动切下一个（fetch_nba_odds 内处理）。
_raw_keys = os.getenv("NBAQ_ODDS_API_KEY", "")
THE_ODDS_API_KEYS = [k.strip() for k in _raw_keys.split(",") if k.strip()]
THE_ODDS_API_KEY = THE_ODDS_API_KEYS[0] if THE_ODDS_API_KEYS else ""
# 两次拉取的最小间隔（小时）：默认 4h（多 key 轮换后额度充足，
# 3 markets × 1 region = 3 credits/次；4h = 6 次/天/key ≈ 每月 540/Key）
THE_ODDS_API_MIN_HOURS = float(os.getenv("NBAQ_ODDSAPI_MIN_HOURS", "2"))
# 收盘捕捉窗口：未来 N 小时内有开赛 → 豁免 Odds API 间隔闸门（精确捕捉收盘前赔率）
ODDS_CLOSE_WINDOW_HOURS = float(os.getenv("NBAQ_ODDS_CLOSE_WINDOW_HOURS", "2"))
# 收盘窗口内的最小拉取间隔：15 分钟一轮（窗口 2h ≈ 8 个收盘时点，额度可控）
ODDS_CLOSE_FETCH_MIN_HOURS = float(os.getenv("NBAQ_ODDS_CLOSE_FETCH_MIN_HOURS", "2"))

# HoopsAPI（多书盘口 + 完赛收盘归档，含 Pinnacle）
HOOPS_API_KEY = os.getenv("HOOPS_API_KEY", "")

# WebDAV 台账同步（PC 端服务端直连，无 CORS 问题）。
# 2026-12-04 起改用自有 VPS（坚果云免费额度下载流量耗尽，TrafficRateExhausted）。
# NBAQ_WEBDAV_URL 例：https://43.162.117.228:9443/nbaq-dav/
# NBAQ_WEBDAV_CA 可选：自签证书路径（不填则按系统 CA 校验；填了用它做信任锚）。
# NBAQ_WEBDAV_VERIFY=0 可完全跳过证书校验（仅供临时排障，不建议长期用）。
WEBDAV_URL = os.getenv("NBAQ_WEBDAV_URL", "https://dav.jianguoyun.com/dav/")
WEBDAV_USER = os.getenv("NBAQ_WEBDAV_USER", "")
WEBDAV_PASS = os.getenv("NBAQ_WEBDAV_PASS", "")
WEBDAV_CA = os.getenv("NBAQ_WEBDAV_CA", "")
WEBDAV_VERIFY = os.getenv("NBAQ_WEBDAV_VERIFY", "1").lower() not in ("0", "false", "no")
