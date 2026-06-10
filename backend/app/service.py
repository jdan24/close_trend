"""Study orchestration: timezone math, day enumeration, fetch + analytics."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import analytics
from .contracts import get_contract
from .models import StudyRequest

# Bloomberg intraday-tick history limit (calendar days).
TICK_HISTORY_LIMIT_DAYS = 140


def _benchmark_utc(day: date, benchmark_time: str, tz: str) -> datetime:
    hh, mm = (int(x) for x in benchmark_time.split(":")[:2])
    local = datetime(day.year, day.month, day.day, hh, mm, tzinfo=ZoneInfo(tz))
    return local.astimezone(ZoneInfo("UTC"))


def _parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def _weekdays_in_range(start: date, end: date) -> list[date]:
    if start > end:
        start, end = end, start
    days = []
    d = start
    while d <= end:
        if d.weekday() < 5:  # Mon..Fri
            days.append(d)
        d += timedelta(days=1)
    return days


def _last_n_weekdays(anchor: date, n: int) -> list[date]:
    """The n most recent weekdays ending at (and including) `anchor`."""
    days: list[date] = []
    d = anchor
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    return sorted(days)


def averaging_days(req: StudyRequest) -> list[date]:
    spec = req.average
    if spec.mode == "range" and spec.start and spec.end:
        return _weekdays_in_range(_parse_date(spec.start), _parse_date(spec.end))
    n = spec.n or 20
    return _last_n_weekdays(_parse_date(req.single_day), n)


def request_cache_key(req: StudyRequest, mode: str) -> str:
    payload = req.model_dump()
    payload["__mode"] = mode
    blob = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def run_study(provider, req: StudyRequest) -> dict:
    grid = analytics.build_grid(req.lookback_seconds, req.bucket_seconds)
    single = _parse_date(req.single_day)
    avg_days = averaging_days(req)

    results = []
    for symbol in req.symbols:
        contract = get_contract(symbol)
        warnings: list[str] = []

        # --- multi-day averaging set ---
        day_results: list[analytics.DayResult] = []
        for d in avg_days:
            bench = _benchmark_utc(d, req.benchmark_time, req.timezone)
            start = bench - timedelta(seconds=req.lookback_seconds)
            try:
                ticks = provider.fetch_ticks(contract.bloomberg, start, bench)
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"{d.isoformat()}: {exc}")
                continue
            day_results.append(analytics.compute_day(ticks, bench, grid, contract))

        # --- single chosen day (its own per-tick series + volume) ---
        bench_single = _benchmark_utc(single, req.benchmark_time, req.timezone)
        start_single = bench_single - timedelta(seconds=req.lookback_seconds)
        try:
            single_ticks = provider.fetch_ticks(
                contract.bloomberg, start_single, bench_single
            )
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"single-day {single.isoformat()}: {exc}")
            single_ticks = []
        single_day_result = analytics.compute_day(
            single_ticks, bench_single, grid, contract
        )

        non_empty = [d for d in day_results if d.net_ticks is not None]

        results.append(
            {
                "symbol": contract.symbol,
                "bloomberg": contract.bloomberg,
                "name": contract.name,
                "tick_size": contract.tick_size,
                "single_day_series": analytics.single_day_series(
                    single_ticks, bench_single, contract
                ),
                "volume_buckets": analytics.buckets_to_points(
                    grid, single_day_result.bucket_volume
                ),
                "average_series": analytics.average_series(non_empty, grid),
                "average_volume": analytics.average_volume(non_empty, grid),
                "stats": analytics.trend_stats(non_empty, req.lookback_seconds),
                "weekday_stats": analytics.weekday_stats(non_empty),
                "day_breakdown": analytics.day_breakdown(day_results),
                "warnings": warnings,
            }
        )

    return {
        "benchmark_time": req.benchmark_time,
        "timezone": req.timezone,
        "lookback_seconds": req.lookback_seconds,
        "bucket_seconds": req.bucket_seconds,
        "single_day": req.single_day,
        "mode": provider.mode,
        "results": results,
    }
