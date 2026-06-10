# Close-Trend

A dashboard for testing a trading hypothesis: **do US Treasury futures prices
drift in a consistent direction in the seconds/minutes leading into key
settlement / benchmark times?**

It pulls intraday **trade ticks** from a local Bloomberg Terminal for a group of
treasury futures, aligns each day's price path to a chosen benchmark time, and
shows both a **single chosen day** and a **multi-day average** with a ±1σ band,
a volume histogram, a day-of-week breakdown, and trend statistics (net move in
ticks, % of days up, drift per minute, t-stat).

> **Why two parts?** Bloomberg's API (`blpapi`) has no JavaScript/browser
> binding, so the React app can't call Bloomberg directly. A small Python
> service does the data pull + math; the React/Vite app renders it.

## Default contracts

`WNU6`, `USU6`, `UXYU6`, `TYU6`, `FVU6`, `TUU6` (` Comdty`) — Ultra Bond, Bond,
Ultra 10Y, 10Y, 5Y, 2Y. Any Bloomberg ticker can be used; price movement is
shown in **contract ticks (32nds)**.

## Architecture

```
backend/    FastAPI service — blpapi IntradayTickRequest, analytics, mock provider
frontend/   React + Vite + TypeScript — ECharts (price + volume), AG Grid (tables)
```

The frontend (`:5173`) proxies `/api/*` to the backend (`:8000`).

## Requirements

- **Bloomberg Terminal** logged in on this machine (for live data) — the Desktop
  API listens on `localhost:8194`.
- **Python 3.11+** and **Node 18+**.

## Quick start (run with only Python — no Node needed)

The pre-built frontend is committed to `frontend/dist/` and served by the
backend, so on the machine you actually run on you only need Python + a
logged-in Bloomberg Terminal:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip install blpapi `
  --index-url https://blpapi.bloomberg.com/repository/releases/python/simple/

.venv\Scripts\python.exe run.py            # open http://127.0.0.1:8000
```

The UI and the API are served on the same port (`8000`). Use `run.py --mock` to
run with synthetic data and no Terminal. The Node/Vite setup below is only
needed if you want to *change* the frontend (then rebuild with `npm run build`
and commit the updated `frontend/dist/`).

## Setup (development — editing the frontend)

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# Bloomberg Desktop API (NOT on PyPI) — only needed for live data:
.venv\Scripts\python.exe -m pip install blpapi `
  --index-url https://blpapi.bloomberg.com/repository/releases/python/simple/

# Run (live; auto-falls back to mock if the Terminal is unreachable):
.venv\Scripts\python.exe run.py

# Run with synthetic data (no Terminal needed):
.venv\Scripts\python.exe run.py --mock
```

### Frontend

```powershell
cd frontend
npm install
npm run dev      # http://localhost:5173
```

## Data flow & key choices

- **Granularity:** raw `TRADE` ticks (`IntradayTickRequest`), so sub-minute
  windows into the close are supported. Bloomberg limits tick history to ~140
  calendar days.
- **No persistent cache:** queries are live. A short-lived **in-memory** cache
  in the running backend (TTL 5 min, cleared on restart, never written to disk)
  avoids re-pulling identical queries when you toggle chart options.
- **Averaging:** each day is aligned by *time-to-event* and re-based to 0 at the
  window open, so the average curve is cumulative move in ticks; the band is
  ±1σ across days.
- **Mock mode:** a synthetic tick generator with a built-in upward drift +
  weekday effect lets the whole app (and the test suite) run with no Bloomberg
  entitlement. Selected via `--mock` / `CLOSE_TREND_MOCK=1`, or automatically
  when `blpapi` is missing or the Terminal is unreachable.

## Tests

```powershell
cd backend
.venv\Scripts\python.exe -m pytest        # analytics + API tests (mock provider)

cd ../frontend
npm run build                             # type-check + production build
```

## API

| Endpoint            | Description                                           |
| ------------------- | ----------------------------------------------------- |
| `GET /api/health`   | Bloomberg connectivity + mode (`live`/`mock`)         |
| `GET /api/contracts`| Default symbols + tick metadata                       |
| `POST /api/study`   | Run a study (symbols, time, tz, window, single day, averaging) |

## ⚠️ Bloomberg data licensing

Bloomberg data is licensed to the terminal user. Run this only against your own
entitlement, and **do not commit pulled market data** to this (public) repo —
`.gitignore` already excludes common data files. The Desktop API requires no
extra credentials beyond a logged-in Terminal.

## Verifying the hypothesis

Run a study, then read the **Summary** grid and each card's stats strip:

- **Avg net move** > 0 and **% days up** > 50% suggest an upward drift.
- **t-stat** with |t| ≥ 2 indicates the mean move is statistically distinct from
  zero (rough guide, not a formal test).
- The **weekday chart** shows whether the drift concentrates on particular days.
- The **per-day breakdown** (AG Grid) lets you inspect/sort individual days and
  spot outliers driving the average.
