"""数据库瘦身：把 CI data 分支快照压回 GitHub 100MB 限制之内。

背景（2026-12-09 运维）：`nba.db` 涨到 175MB，CI 的
「Persist database to data branch」步骤连续 11 次失败：
`File nba.db is 101.30 MB; this exceeds GitHub's file size limit of 100.00 MB`，
Pages 部署被连带跳过（deploy job 需要 tick 成功）。

数据量分布（本机 175MB 库）：
  predictions   75.9MB  （details JSON，含 edges/consensus/pricing 全量快照）
  live_odds     53.5MB  （detail_raw / market_raw 原始 JSON）
  pbp_plays      6.7MB
  odds_snapshots 4.3MB

裁剪原则（只删「重复快照」，不删「唯一事实」）：
- predictions：同一 (game_id, created_at) 的多版本只留最后一条；
  再按时间窗保留最近 N 天的全部版本（校准/信号回测需要历史）；
  超窗的只保留「含 signal 的」版本（信号台账要留），其余删。
- live_odds：只留最近 N 天（原始滚球盘口 JSON，只用于当日/近期分析）。
- pbp_plays：只留最近 N 天（逐回合喂 RAPM 与 live_wp 拟合）。
- games / bets / injuries / starters / signal_log / teams / players：
  **全保留**（这是唯一事实）。

用法：
    python -m scripts.db_slim --dry-run          # 只报告，不改
    python -m scripts.db_slim --apply             # 执行裁剪 + VACUUM
    python -m scripts.db_slim --apply --keep-days 30
"""
from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import db  # noqa: E402

# 每张表保留多少天（None = 不按时间裁剪）
DEFAULT_KEEP_DAYS = {
    "predictions": 21,
    "live_odds": 14,
    "pbp_plays": 90,
}

# `details` 是 json.dumps 默认输出（ensure_ascii=True，逗号后带空格）：
# 信号行形如 `"signal": true`，非信号行是 `"signal": false`。
# 注意：**不能**用 `%\"signal\"%` 匹配——它同时命中 true 和 false。
SIGNAL_TRUE = '%"signal": true%'
SIGNAL_ANY = '%"signal"%'


def _db_size_mb(path: Path) -> float:
    return path.stat().st_size / 1048576


def _cutoff(days: int | None) -> str | None:
    if days is None:
        return None
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")


def plan(conn: sqlite3.Connection, keep_days: dict[str, int | None]) -> dict[str, int]:
    """计算每张表将删除多少行（不执行）。"""
    plan: dict[str, int] = {}

    # 1) predictions：同一 (game_id, created_at) 只留 id 最大的一条
    dup = conn.execute(
        """
        SELECT COUNT(*) FROM predictions p
        WHERE EXISTS (
            SELECT 1 FROM predictions q
            WHERE q.game_id = p.game_id AND q.created_at = p.created_at AND q.id > p.id
        )
        """
    ).fetchone()[0]
    plan["predictions_dup_versions"] = dup

    # 2) predictions：超窗且不含 signal 的行
    cut = _cutoff(keep_days.get("predictions"))
    if cut:
        stale = conn.execute(
            f"SELECT COUNT(*) FROM predictions WHERE created_at < ? AND details NOT LIKE '{SIGNAL_TRUE}'",
            (cut,),
        ).fetchone()[0]
    else:
        stale = 0
    plan["predictions_stale_nonsignal"] = stale

    # 2b) predictions：超窗的 signal 行（占大头，需单独看）
    if cut:
        stale_sig = conn.execute(
            f"SELECT COUNT(*) FROM predictions WHERE created_at < ? AND details LIKE '{SIGNAL_TRUE}'",
            (cut,),
        ).fetchone()[0]
    else:
        stale_sig = 0
    plan["predictions_stale_signal"] = stale_sig

    # 3) live_odds / pbp_plays：超窗
    for table, col in (("live_odds", "captured_at"), ("pbp_plays", None)):
        cut = _cutoff(keep_days.get(table))
        if not cut:
            continue
        if table == "pbp_plays":
            rows = conn.execute(
                """
                SELECT COUNT(*) FROM pbp_plays p JOIN games g ON g.id = p.game_id
                WHERE g.slate_date < ?
                """,
                (cut[:10],),
            ).fetchone()[0]
        else:
            rows = conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE {col} < ?", (cut,)
            ).fetchone()[0]
        plan[f"{table}_stale"] = rows

    return plan


def apply(
    conn: sqlite3.Connection,
    keep_days: dict[str, int | None],
    drop_stale_signals: bool = False,
) -> dict[str, int]:
    done: dict[str, int] = {}

    # 1) predictions 同版本去重（保留 id 最大的）
    cur = conn.execute(
        """
        DELETE FROM predictions WHERE id IN (
            SELECT id FROM (
                SELECT id, ROW_NUMBER() OVER (
                    PARTITION BY game_id, created_at ORDER BY id DESC
                ) AS rn FROM predictions
            ) WHERE rn > 1
        )
        """
    )
    done["predictions_dup_versions"] = cur.rowcount

    # 2) predictions 超窗且非信号行
    cut = _cutoff(keep_days.get("predictions"))
    if cut:
        cur = conn.execute(
            f"DELETE FROM predictions WHERE created_at < ? AND details NOT LIKE '{SIGNAL_TRUE}'",
            (cut,),
        )
        done["predictions_stale_nonsignal"] = cur.rowcount

        if drop_stale_signals:
            cur = conn.execute(
                f"DELETE FROM predictions WHERE created_at < ? AND details LIKE '{SIGNAL_TRUE}'",
                (cut,),
            )
            done["predictions_stale_signal"] = cur.rowcount

    # 3) live_odds 超窗
    cut = _cutoff(keep_days.get("live_odds"))
    if cut:
        cur = conn.execute("DELETE FROM live_odds WHERE captured_at < ?", (cut,))
        done["live_odds_stale"] = cur.rowcount

    # 4) pbp_plays 超窗
    cut = _cutoff(keep_days.get("pbp_plays"))
    if cut:
        cur = conn.execute(
            """
            DELETE FROM pbp_plays WHERE game_id IN (
                SELECT id FROM games WHERE slate_date < ?
            )
            """,
            (cut[:10],),
        )
        done["pbp_plays_stale"] = cur.rowcount

    conn.commit()
    return done


def main() -> None:
    ap = argparse.ArgumentParser(description="裁剪 nba.db 让 CI data 分支快照回到 100MB 以内")
    ap.add_argument("--apply", action="store_true", help="真正执行（默认只报告）")
    ap.add_argument("--keep-days", type=int, default=21, help="predictions 保留天数")
    ap.add_argument("--live-keep-days", type=int, default=14, help="live_odds 保留天数")
    ap.add_argument("--pbp-keep-days", type=int, default=90, help="pbp_plays 保留天数")
    ap.add_argument("--drop-stale-signals", action="store_true",
                    help="连超窗的 signal 行一起删（体积优先，会丢历史信号样本）")
    ap.add_argument("--db", default=None, help="数据库路径（默认 data/nba.db）")
    args = ap.parse_args()

    db_path = Path(args.db) if args.db else Path(db.DB_PATH)
    keep_days = {
        "predictions": args.keep_days,
        "live_odds": args.live_keep_days,
        "pbp_plays": args.pbp_keep_days,
    }

    before = _db_size_mb(db_path)
    print(f"db: {db_path}")
    print(f"size before: {before:.2f} MB (GitHub limit 100.00 MB)")

    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        p = plan(conn, keep_days)
        print("plan:", p)
        if not args.apply:
            print("\n(dry-run) 加 --apply 执行")
            return

        backup = db_path.with_suffix(".db.pre-slim")
        shutil.copy2(db_path, backup)
        print(f"backup -> {backup.name}")

        done = apply(conn, keep_days, drop_stale_signals=args.drop_stale_signals)
        print("deleted:", done)

        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.execute("VACUUM")
        conn.commit()
    finally:
        conn.close()

    after = _db_size_mb(db_path)
    print(f"size after: {after:.2f} MB (freed {before - after:.2f} MB)")


if __name__ == "__main__":
    main()
