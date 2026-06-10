"""Pydantic request/response schemas for the study API."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class AverageSpec(BaseModel):
    mode: Literal["range", "last_n"] = "last_n"
    start: Optional[str] = None  # "YYYY-MM-DD" (inclusive) when mode == "range"
    end: Optional[str] = None    # "YYYY-MM-DD" (inclusive) when mode == "range"
    n: Optional[int] = Field(default=20, ge=1, le=140)  # trading days when last_n


class StudyRequest(BaseModel):
    symbols: list[str] = Field(..., min_length=1)
    benchmark_time: str = Field("15:00", description="HH:MM local benchmark time")
    timezone: str = Field("America/New_York")
    lookback_seconds: int = Field(300, ge=1, le=24 * 3600)
    bucket_seconds: int = Field(10, ge=1, le=3600)
    single_day: str = Field(..., description="YYYY-MM-DD for the single-day view")
    average: AverageSpec = Field(default_factory=AverageSpec)


class PricePoint(BaseModel):
    t: float          # seconds-to-event (negative .. 0)
    price: float      # raw price
    ticks: float      # cumulative move from window open, in ticks


class VolumeBucket(BaseModel):
    t: float          # bucket center, seconds-to-event
    volume: float     # contracts traded in the bucket


class AveragePoint(BaseModel):
    t: float          # seconds-to-event
    mean: float       # mean cumulative move (ticks)
    std: float        # standard deviation across days (ticks)
    n: int            # number of days contributing at this grid point


class WeekdayStat(BaseModel):
    weekday: int          # 0 = Monday .. 4 = Friday
    weekday_label: str    # "Mon" ..
    mean_ticks: float
    pct_up: float
    std: float
    n: int


class DayRow(BaseModel):
    date: str
    open_price: Optional[float]
    close_price: Optional[float]
    net_ticks: Optional[float]
    direction: Optional[str]      # "up" | "down" | "flat" | None
    volume: float
    final_bucket_pct: Optional[float]  # % of net move that occurred in the last bucket
    weekday_label: str


class TrendStats(BaseModel):
    n_days: int
    net_ticks: float          # mean net move at t=0
    pct_up: float             # fraction of days that closed higher
    drift_per_min: float      # average ticks of drift per minute
    t_stat: Optional[float]   # mean / (std / sqrt(n)); None when undefined


class SymbolResult(BaseModel):
    symbol: str
    bloomberg: str
    name: str
    tick_size: float
    single_day_series: list[PricePoint]
    volume_buckets: list[VolumeBucket]
    average_series: list[AveragePoint]
    average_volume: list[VolumeBucket]
    stats: TrendStats
    weekday_stats: list[WeekdayStat]
    day_breakdown: list[DayRow]
    warnings: list[str] = []


class StudyResponse(BaseModel):
    benchmark_time: str
    timezone: str
    lookback_seconds: int
    bucket_seconds: int
    single_day: str
    mode: Literal["live", "mock"]
    results: list[SymbolResult]


class HealthResponse(BaseModel):
    bloomberg_connected: bool
    mode: Literal["live", "mock"]
    tick_history_days: int
    detail: str


class ContractInfo(BaseModel):
    symbol: str
    bloomberg: str
    name: str
    tick_size: float


class ContractsResponse(BaseModel):
    default_symbols: list[str]
    contracts: list[ContractInfo]
