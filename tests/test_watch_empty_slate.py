"""watch 的空赛程健康检查：休赛日不能被误判成 ESPN 故障。"""
from __future__ import annotations

import app.jobs.watch as watch


class _FakeESPN:
    def __init__(self, by_date: dict[str, int]):
        self.by_date = by_date

    def fetch_scoreboard(self, slate_date: str | None = None):
        n = self.by_date.get(slate_date or "", 0)
        return {"events": [{}] * n}


def test_neighbors_have_games_detects_rest_day(monkeypatch):
    """2026-12-09 全联盟无赛，但 12-10 有 13 场 → 应判为休赛日，不告警。"""
    fake = _FakeESPN({"2026-12-08": 2, "2026-12-09": 0, "2026-12-10": 13})
    monkeypatch.setattr(watch, "espn", fake)
    assert watch._espn_neighbors_have_games("2026-12-09") is True


def test_neighbors_empty_means_real_outage(monkeypatch):
    """前后两天也都没有赛程 → 应判为接口/解析异常，允许告警。"""
    fake = _FakeESPN({"2026-12-08": 0, "2026-12-09": 0, "2026-12-10": 0})
    monkeypatch.setattr(watch, "espn", fake)
    assert watch._espn_neighbors_have_games("2026-12-09") is False


def test_probe_failure_does_not_mask_outage(monkeypatch):
    """探针自身抛异常时应保守返回 False（宁可告警也不吞掉真故障）。"""
    class Boom:
        def fetch_scoreboard(self, slate_date=None):
            raise RuntimeError("network down")

    monkeypatch.setattr(watch, "espn", Boom())
    assert watch._espn_neighbors_have_games("2026-12-09") is False
