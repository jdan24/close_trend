from datetime import datetime, timezone

import numpy as np

from app import analytics
from app.analytics import Tick
from app.contracts import get_contract


def _ts(sec: float) -> datetime:
    base = datetime(2026, 6, 8, 19, 0, 0, tzinfo=timezone.utc)
    from datetime import timedelta

    return base + timedelta(seconds=sec)


def test_build_grid_includes_zero():
    grid = analytics.build_grid(300, 10)
    assert grid[0] == -300
    assert grid[-1] == 0
    assert len(grid) == 31


def test_build_grid_non_divisible_clamps_to_zero():
    grid = analytics.build_grid(95, 10)
    assert grid[0] == -95
    assert grid[-1] == 0  # last step clamped to 0


def test_tick_conversion_ty_half_32nd():
    # 10Y tick size = 1/64 = 0.015625; a 0.03125 move == 2 ticks.
    contract = get_contract("TYU6")
    benchmark = _ts(300)
    ticks = [
        Tick(_ts(0), 110.0, 5),
        Tick(_ts(150), 110.015625, 5),
        Tick(_ts(300), 110.03125, 5),
    ]
    grid = analytics.build_grid(300, 150)
    day = analytics.compute_day(ticks, benchmark, grid, contract)
    assert day.open_price == 110.0
    assert day.close_price == 110.03125
    assert abs(day.net_ticks - 2.0) < 1e-9


def test_volume_buckets_sum():
    contract = get_contract("USU6")
    benchmark = _ts(300)
    ticks = [Tick(_ts(s), 100.0, 10) for s in (10, 20, 290)]
    grid = analytics.build_grid(300, 100)  # buckets: [-300,-200),[-200,-100),[-100,0)
    day = analytics.compute_day(ticks, benchmark, grid, contract)
    # ticks at t=-290,-280 -> first bucket; t=-10 -> last bucket
    assert day.bucket_volume[0] == 20
    assert day.bucket_volume[-1] == 10
    assert day.volume == 30


def test_average_series_mean_std_n():
    contract = get_contract("TYU6")
    grid = analytics.build_grid(100, 50)  # grid points: -100, -50, 0
    benchmark = _ts(100)

    def day_with_close(close_ticks):
        delta = close_ticks * contract.tick_size
        ticks = [Tick(_ts(0), 110.0, 1), Tick(_ts(100), 110.0 + delta, 1)]
        return analytics.compute_day(ticks, benchmark, grid, contract)

    days = [day_with_close(2), day_with_close(4)]
    avg = analytics.average_series(days, grid)
    last = avg[-1]
    assert last["t"] == 0
    assert abs(last["mean"] - 3.0) < 1e-9  # mean of 2 and 4
    assert last["n"] == 2
    assert last["std"] > 0


def test_trend_stats_and_tstat():
    contract = get_contract("TYU6")
    grid = analytics.build_grid(60, 60)  # points: -60, 0
    benchmark = _ts(60)

    def day(net_ticks):
        delta = net_ticks * contract.tick_size
        return analytics.compute_day(
            [Tick(_ts(0), 100.0, 1), Tick(_ts(60), 100.0 + delta, 1)],
            benchmark, grid, contract,
        )

    days = [day(1), day(2), day(3)]  # all up
    stats = analytics.trend_stats(days, 60)
    assert stats["n_days"] == 3
    assert abs(stats["net_ticks"] - 2.0) < 1e-9
    assert stats["pct_up"] == 1.0
    assert stats["t_stat"] is not None and stats["t_stat"] > 0
    assert abs(stats["drift_per_min"] - 2.0) < 1e-9  # 60s window == 1 min


def test_weekday_stats_groups_by_day():
    contract = get_contract("TYU6")
    grid = analytics.build_grid(60, 60)
    from datetime import timedelta

    days = []
    # 2026-06-08 is a Monday.
    for offset, net in [(0, 2.0), (7, 4.0)]:  # two Mondays
        base = datetime(2026, 6, 8, 19, 0, tzinfo=timezone.utc) + timedelta(days=offset)
        start = base - timedelta(seconds=60)
        delta = net * contract.tick_size
        ticks = [Tick(start, 100.0, 1), Tick(base, 100.0 + delta, 1)]
        days.append(analytics.compute_day(ticks, base, grid, contract))
    ws = analytics.weekday_stats(days)
    monday = next(w for w in ws if w["weekday"] == 0)
    assert monday["n"] == 2
    assert abs(monday["mean_ticks"] - 3.0) < 1e-9
