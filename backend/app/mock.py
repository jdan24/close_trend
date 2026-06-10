"""Synthetic tick generator.

Lets the whole stack (averaging math, stats, charts) run and be tested with no
Bloomberg Terminal -- also makes the public repo runnable with no entitlement.

The synthetic process bakes in a mild upward drift into the benchmark time plus
a weekday effect, so the dashboard shows a non-trivial (and reproducible)
pattern in mock mode.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

import numpy as np

from .analytics import Tick
from .contracts import get_contract


def _seed(security: str, day: datetime) -> int:
    raw = f"{security}|{day.date().isoformat()}".encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:4], "big")


# Per-weekday drift multiplier (Mon..Sun). Mid-week skewed a touch stronger so
# the weekday breakdown is visibly non-flat in mock mode.
_WEEKDAY_DRIFT = [0.6, 1.0, 1.4, 1.1, 0.8, 0.0, 0.0]


def generate_ticks(
    security: str, start_utc: datetime, end_utc: datetime
) -> list[Tick]:
    """Generate synthetic trades in [start_utc, end_utc]."""
    rng = np.random.default_rng(_seed(security, start_utc))
    contract = get_contract(security)
    tick_size = contract.tick_size

    window = (end_utc - start_utc).total_seconds()
    if window <= 0:
        return []

    # Roughly one trade every ~2s, jittered; volume ramps into the close.
    n_ticks = max(5, int(window / 2))
    offsets = np.sort(rng.uniform(0, window, size=n_ticks))

    weekday = start_utc.weekday()
    drift_mult = _WEEKDAY_DRIFT[weekday]
    # Total expected drift over the window, in ticks, then to price points.
    total_drift_ticks = drift_mult * rng.uniform(1.5, 4.0)
    drift_per_sec = (total_drift_ticks * tick_size) / window

    base_price = 100.0 + rng.uniform(0, 30)  # arbitrary handle
    noise_scale = tick_size * 0.8

    ticks: list[Tick] = []
    for off in offsets:
        # Deterministic upward drift plus independent (non-accumulating) noise,
        # so the net move into the close stays reliably positive while still
        # looking jittery tick-to-tick.
        price = base_price + drift_per_sec * off + rng.normal(0, noise_scale)
        snapped = round(price / tick_size) * tick_size
        # Volume swells in the final third of the window.
        frac_into = off / window
        vol_base = rng.integers(1, 40)
        ramp = 1.0 + 2.5 * max(0.0, frac_into - 0.66)
        size = float(max(1, int(vol_base * ramp)))
        ticks.append(
            Tick(time=start_utc + timedelta(seconds=float(off)), price=snapped, size=size)
        )
    return ticks


class MockProvider:
    mode = "mock"

    def fetch_ticks(
        self, security: str, start_utc: datetime, end_utc: datetime
    ) -> list[Tick]:
        return generate_ticks(security, start_utc, end_utc)

    def health(self) -> dict:
        return {
            "bloomberg_connected": False,
            "mode": "mock",
            "tick_history_days": 9999,
            "detail": "Mock data provider (no Bloomberg connection).",
        }
