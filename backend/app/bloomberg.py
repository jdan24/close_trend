"""Bloomberg Desktop API client (blpapi IntradayTickRequest).

Requires a Bloomberg Terminal logged in on the same machine; the session
connects to localhost:8194. `blpapi` must be installed from Bloomberg's wheel
index:

    pip install blpapi --index-url \
        https://blpapi.bloomberg.com/repository/releases/python/simple/

If blpapi is missing or the Terminal is unreachable, the service falls back to
the mock provider (see app.main).
"""

from __future__ import annotations

from datetime import datetime, timezone

from .analytics import Tick

# Bloomberg limits intraday tick history to roughly 140 calendar days.
TICK_HISTORY_DAYS = 140

try:  # pragma: no cover - import guarded for environments without blpapi
    import blpapi  # type: ignore

    _HAS_BLPAPI = True
except Exception:  # noqa: BLE001
    blpapi = None  # type: ignore
    _HAS_BLPAPI = False


class BloombergError(RuntimeError):
    pass


def blpapi_available() -> bool:
    return _HAS_BLPAPI


class BloombergProvider:
    """Thin wrapper over a blpapi session and IntradayTickRequest."""

    mode = "live"

    def __init__(self, host: str = "localhost", port: int = 8194) -> None:
        if not _HAS_BLPAPI:
            raise BloombergError("blpapi is not installed")
        self._host = host
        self._port = port
        self._session = None

    def _ensure_session(self):
        if self._session is not None:
            return self._session
        opts = blpapi.SessionOptions()
        opts.setServerHost(self._host)
        opts.setServerPort(self._port)
        session = blpapi.Session(opts)
        if not session.start():
            raise BloombergError(
                "Failed to start blpapi session. Is the Bloomberg Terminal running?"
            )
        if not session.openService("//blp/refdata"):
            session.stop()
            raise BloombergError("Failed to open //blp/refdata service.")
        self._session = session
        return session

    def health(self) -> dict:
        try:
            self._ensure_session()
            return {
                "bloomberg_connected": True,
                "mode": "live",
                "tick_history_days": TICK_HISTORY_DAYS,
                "detail": "Connected to Bloomberg Desktop API.",
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "bloomberg_connected": False,
                "mode": "live",
                "tick_history_days": TICK_HISTORY_DAYS,
                "detail": f"Bloomberg unavailable: {exc}",
            }

    def fetch_ticks(
        self, security: str, start_utc: datetime, end_utc: datetime
    ) -> list[Tick]:
        """Pull TRADE ticks for `security` in [start_utc, end_utc] (UTC)."""
        session = self._ensure_session()
        service = session.getService("//blp/refdata")
        request = service.createRequest("IntradayTickRequest")
        request.set("security", security)
        request.getElement("eventTypes").appendValue("TRADE")
        # blpapi expects naive UTC datetimes.
        request.set("startDateTime", _as_naive_utc(start_utc))
        request.set("endDateTime", _as_naive_utc(end_utc))
        request.set("includeNonPlottableEvents", False)

        cid = blpapi.CorrelationId(security)
        session.sendRequest(request, correlationId=cid)

        ticks: list[Tick] = []
        done = False
        while not done:
            event = session.nextEvent(500)
            for msg in event:
                if msg.hasElement("responseError"):
                    err = msg.getElement("responseError")
                    raise BloombergError(str(err))
                if not msg.hasElement("tickData"):
                    continue
                data = msg.getElement("tickData").getElement("tickData")
                for i in range(data.numValues()):
                    item = data.getValueAsElement(i)
                    ts = item.getElementAsDatetime("time")
                    price = item.getElementAsFloat("value")
                    size = (
                        item.getElementAsFloat("size")
                        if item.hasElement("size")
                        else 0.0
                    )
                    ticks.append(
                        Tick(time=_to_aware_utc(ts), price=float(price), size=float(size))
                    )
            if event.eventType() == blpapi.Event.RESPONSE:
                done = True
        return ticks


def _as_naive_utc(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _to_aware_utc(dt) -> datetime:
    # blpapi returns datetimes already in UTC for intraday requests.
    if isinstance(dt, datetime):
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
    # blpapi.Datetime fallback
    return datetime(
        dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second,
        getattr(dt, "microsecond", 0), tzinfo=timezone.utc,
    )
