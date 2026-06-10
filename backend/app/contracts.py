"""Treasury futures contract metadata.

Tick sizes are expressed as a *fraction of a price point* (1.0 = one full
handle). Treasury futures are quoted in 32nds of a point; the short end trades
in fractions of a 32nd. These values should be verified against the current
CME/CBOT contract specifications.

Reference (CME Group, US Treasury futures):
  * 2-Year  (TU): minimum tick = 1/8 of 1/32  = 1/256  = 0.00390625
  * 5-Year  (FV): minimum tick = 1/4 of 1/32  = 1/128  = 0.0078125
  * 10-Year (TY): minimum tick = 1/2 of 1/32  = 1/64   = 0.015625
  * Ultra 10Y (UXY): minimum tick = 1/2 of 1/32 = 1/64 = 0.015625
  * T-Bond  (US): minimum tick = 1/32                  = 0.03125
  * Ultra Bond (WN): minimum tick = 1/32              = 0.03125
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Contract:
    symbol: str          # Bloomberg ticker root used in the UI, e.g. "TYU6"
    bloomberg: str       # Full Bloomberg security string, e.g. "TYU6 Comdty"
    name: str            # Human friendly name
    tick_size: float     # Minimum price increment as a fraction of one point
    # Number of sub-divisions of a 32nd in one tick (for "32nds" display).
    # e.g. 10Y trades in half-32nds -> 2; 2Y in eighth-32nds -> 8.
    thirty_seconds_subdivisions: int


# Default symbol set (U6 = Sep-2026 expiry, the active contract).
CONTRACTS: dict[str, Contract] = {
    "WNU6": Contract("WNU6", "WNU6 Comdty", "Ultra US Treasury Bond", 0.03125, 1),
    "USU6": Contract("USU6", "USU6 Comdty", "US Treasury Bond (Classic)", 0.03125, 1),
    "UXYU6": Contract("UXYU6", "UXYU6 Comdty", "Ultra 10-Year Note", 0.015625, 2),
    "TYU6": Contract("TYU6", "TYU6 Comdty", "10-Year Note", 0.015625, 2),
    "FVU6": Contract("FVU6", "FVU6 Comdty", "5-Year Note", 0.0078125, 4),
    "TUU6": Contract("TUU6", "TUU6 Comdty", "2-Year Note", 0.00390625, 8),
}

DEFAULT_SYMBOLS: list[str] = list(CONTRACTS.keys())


def get_contract(symbol: str) -> Contract:
    """Look up a contract by its short symbol (case-insensitive).

    Falls back to a generic 1/32 contract for unknown symbols so the tool still
    works with tickers outside the default set.
    """
    key = symbol.upper().strip()
    if key in CONTRACTS:
        return CONTRACTS[key]
    # Unknown symbol: assume a full Bloomberg string was passed or default to 1/32.
    bbg = key if key.endswith("COMDTY") or " " in key else f"{key} Comdty"
    return Contract(key, bbg, key, 0.03125, 1)
