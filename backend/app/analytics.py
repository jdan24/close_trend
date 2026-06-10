"""Tick-data analytics: price paths, volume histograms, multi-day averaging,
weekday breakdown, and trend statistics.

All "ticks" in the output mean *contract ticks* (multiples of the minimum price
increment), not raw price points -- e.g. a 10-Year move of 0.03125 == 2 ticks.
The x-axis everywhere is *seconds-to-event*: negative values lead up to the
benchmark, 0 == the benchmark time.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable

import numpy as np

from .contracts import Contract

WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@dataclass(frozen=True)
class Tick:
    time: datetime   # timezone-aware UTC
    price: float
    size: float


def build_grid(lookback_seconds: int, bucket_seconds: int) -> np.ndarray:
    """Regular time-to-event grid from -lookback .. 0 (0 always included)."""
    k = math.ceil(lookback_seconds / bucket_seconds)
    pts = [min(0.0, -lookback_seconds + i * bucket_seconds) for i in range(k + 1)]
    return np.array(pts, dtype=float)


def _seconds_to_event(ticks: list[Tick], benchmark_utc: datetime) -> np.ndarray:
    return np.array(
        [(t.time - benchmark_utc).total_seconds() for t in ticks], dtype=float
    )


@dataclass
class DayResult:
    day: date
    open_price: float | None
    close_price: float | None
    net_ticks: float | None
    volume: float
    # cumulative move (ticks) resampled onto the shared grid; NaN where no data
    grid_ticks: np.ndarray
    bucket_volume: np.ndarray  # contracts per bucket (len == len(grid) - 1)
    final_bucket_pct: float | None


def compute_day(
    ticks: list[Tick],
    benchmark_utc: datetime,
    grid: np.ndarray,
    contract: Contract,
) -> DayResult:
    """Reduce one day's ticks within the window to grid-aligned series + scalars."""
    day = benchmark_utc.date()
    n_buckets = len(grid) - 1
    empty_bucket = np.zeros(n_buckets, dtype=float)

    if not ticks:
        return DayResult(
            day, None, None, None, 0.0,
            np.full(len(grid), np.nan), empty_bucket, None,
        )

    ticks = sorted(ticks, key=lambda t: t.time)
    secs = _seconds_to_event(ticks, benchmark_utc)
    prices = np.array([t.price for t in ticks], dtype=float)
    sizes = np.array([t.size for t in ticks], dtype=float)

    open_price = float(prices[0])
    close_price = float(prices[-1])
    tick_size = contract.tick_size

    # Resample: price at each grid point = last tick at or before that time.
    grid_ticks = np.full(len(grid), np.nan, dtype=float)
    for i, g in enumerate(grid):
        idx = int(np.searchsorted(secs, g, side="right")) - 1
        if idx >= 0:
            grid_ticks[i] = (prices[idx] - open_price) / tick_size

    # Volume histogram over [grid[i], grid[i+1]).
    bucket_volume = empty_bucket.copy()
    bucket_idx = np.searchsorted(grid, secs, side="right") - 1
    for bi, sz in zip(bucket_idx, sizes):
        if 0 <= bi < n_buckets:
            bucket_volume[bi] += sz

    net_ticks = (close_price - open_price) / tick_size

    # Share of the net move that happened in the final bucket.
    final_bucket_pct: float | None = None
    if abs(net_ticks) > 1e-12 and len(grid) >= 2:
        prev = grid_ticks[-2]
        last = grid_ticks[-1]
        if not math.isnan(prev) and not math.isnan(last):
            final_bucket_pct = float((last - prev) / net_ticks * 100.0)

    return DayResult(
        day=day,
        open_price=open_price,
        close_price=close_price,
        net_ticks=float(net_ticks),
        volume=float(sizes.sum()),
        grid_ticks=grid_ticks,
        bucket_volume=bucket_volume,
        final_bucket_pct=final_bucket_pct,
    )


def single_day_series(
    ticks: list[Tick], benchmark_utc: datetime, contract: Contract
) -> list[dict]:
    """Per-tick price path keyed by seconds-to-event (for the single-day chart)."""
    if not ticks:
        return []
    ticks = sorted(ticks, key=lambda t: t.time)
    open_price = ticks[0].price
    out = []
    for t in ticks:
        out.append(
            {
                "t": (t.time - benchmark_utc).total_seconds(),
                "price": t.price,
                "ticks": (t.price - open_price) / contract.tick_size,
            }
        )
    return out


def buckets_to_points(grid: np.ndarray, values: np.ndarray) -> list[dict]:
    """Map per-bucket values to {t: bucket-center, volume}."""
    out = []
    for i in range(len(values)):
        center = (grid[i] + grid[i + 1]) / 2.0
        out.append({"t": float(center), "volume": float(values[i])})
    return out


def average_series(day_results: list[DayResult], grid: np.ndarray) -> list[dict]:
    """Mean / std / n of cumulative move (ticks) across days at each grid point."""
    if not day_results:
        return []
    stacked = np.vstack([d.grid_ticks for d in day_results])  # (days, grid)
    out = []
    for j, g in enumerate(grid):
        col = stacked[:, j]
        valid = col[~np.isnan(col)]
        n = int(valid.size)
        mean = float(valid.mean()) if n else 0.0
        std = float(valid.std(ddof=1)) if n > 1 else 0.0
        out.append({"t": float(g), "mean": mean, "std": std, "n": n})
    return out


def average_volume(day_results: list[DayResult], grid: np.ndarray) -> list[dict]:
    """Mean contracts-per-bucket across days."""
    if not day_results:
        return []
    stacked = np.vstack([d.bucket_volume for d in day_results])  # (days, buckets)
    mean = stacked.mean(axis=0)
    return buckets_to_points(grid, mean)


def trend_stats(day_results: list[DayResult], lookback_seconds: int) -> dict:
    """Aggregate trend statistics across the averaging set."""
    nets = np.array(
        [d.net_ticks for d in day_results if d.net_ticks is not None], dtype=float
    )
    n = int(nets.size)
    if n == 0:
        return {
            "n_days": 0,
            "net_ticks": 0.0,
            "pct_up": 0.0,
            "drift_per_min": 0.0,
            "t_stat": None,
        }
    mean_net = float(nets.mean())
    pct_up = float((nets > 0).sum() / n)
    minutes = lookback_seconds / 60.0
    drift_per_min = mean_net / minutes if minutes > 0 else 0.0
    t_stat: float | None = None
    if n > 1:
        std = float(nets.std(ddof=1))
        if std > 1e-12:
            t_stat = mean_net / (std / math.sqrt(n))
    return {
        "n_days": n,
        "net_ticks": mean_net,
        "pct_up": pct_up,
        "drift_per_min": drift_per_min,
        "t_stat": t_stat,
    }


def weekday_stats(day_results: list[DayResult]) -> list[dict]:
    """Group net moves by weekday (Mon..Fri) to surface day-of-week patterns."""
    out = []
    for wd in range(5):  # Monday .. Friday
        nets = np.array(
            [
                d.net_ticks
                for d in day_results
                if d.net_ticks is not None and d.day.weekday() == wd
            ],
            dtype=float,
        )
        n = int(nets.size)
        out.append(
            {
                "weekday": wd,
                "weekday_label": WEEKDAY_LABELS[wd],
                "mean_ticks": float(nets.mean()) if n else 0.0,
                "pct_up": float((nets > 0).sum() / n) if n else 0.0,
                "std": float(nets.std(ddof=1)) if n > 1 else 0.0,
                "n": n,
            }
        )
    return out


def day_breakdown(day_results: list[DayResult]) -> list[dict]:
    rows = []
    for d in sorted(day_results, key=lambda r: r.day):
        if d.net_ticks is None:
            direction = None
        elif d.net_ticks > 0:
            direction = "up"
        elif d.net_ticks < 0:
            direction = "down"
        else:
            direction = "flat"
        rows.append(
            {
                "date": d.day.isoformat(),
                "open_price": d.open_price,
                "close_price": d.close_price,
                "net_ticks": d.net_ticks,
                "direction": direction,
                "volume": d.volume,
                "final_bucket_pct": d.final_bucket_pct,
                "weekday_label": WEEKDAY_LABELS[d.day.weekday()],
            }
        )
    return rows
