"""把本机 nba.db 对齐到 data 分支快照（data 分支更权威：CI 每 10 分钟 ingest）。

背景（2026-12-09 运维）：本机 watch 因 ESPN 403 与 hao DNS 失效连续 6 天
ingest 失败，本地库停在 12-02；CI 用新代码一直正常，data 分支已到 12-08。
本机只需拉一次快照即可追上（真实注单两边一致：132 笔 / −22.16u）。

注意：先备份本地库；data 分支的库不含本机独有注单（已核对 only-in-local 为空）。
"""
from __future__ import annotations

import gzip
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO = Path(r"D:\nba-quant-20261103")
DB = REPO / "data" / "nba.db"
BACKUP_DIR = REPO / "data" / "backup"


def main() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup = BACKUP_DIR / "nba-before-resync-20261209.db"
    shutil.copy2(DB, backup)
    print("backup ->", backup.name)

    raw = subprocess.run(["git", "show", "origin/data:nba.db.gz"], cwd=REPO,
                         capture_output=True, check=True).stdout
    tmp_gz = REPO / "data" / ".resync.db.gz"
    tmp_db = REPO / "data" / ".resync.db"
    tmp_gz.write_bytes(raw)
    with gzip.open(tmp_gz, "rb") as f, tmp_db.open("wb") as o:
        shutil.copyfileobj(f, o, length=4 * 1024 * 1024)

    conn = sqlite3.connect(str(tmp_db))
    ok = conn.execute("pragma integrity_check").fetchone()[0]
    n = conn.execute("select count(*) from bets").fetchone()[0]
    slate = conn.execute("select max(slate_date) from games").fetchone()[0]
    conn.close()
    print("remote check:", ok, "bets", n, "max slate", slate)
    if ok != "ok":
        raise SystemExit("remote db integrity failed")

    tmp_db.replace(DB)
    tmp_gz.unlink(missing_ok=True)
    print("local db replaced, size MB:", round(DB.stat().st_size / 1048576, 2))


if __name__ == "__main__":
    sys.exit(main())
