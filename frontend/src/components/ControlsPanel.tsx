import { useState } from "react";
import type { ContractInfo, StudyRequest } from "../api/types";

interface Preset {
  label: string;
  time: string;
  tz: string;
}

const PRESETS: Preset[] = [
  { label: "CBOT futures close (2:00pm CT)", time: "14:00", tz: "America/Chicago" },
  { label: "Cash close (3:00pm ET)", time: "15:00", tz: "America/New_York" },
  { label: "4:00pm ET", time: "16:00", tz: "America/New_York" },
  { label: "London 11:00 fix", time: "11:00", tz: "Europe/London" },
  { label: "London 4:00pm fix", time: "16:00", tz: "Europe/London" },
];

const TIMEZONES = [
  "America/New_York",
  "America/Chicago",
  "Europe/London",
  "UTC",
];

interface Props {
  contracts: ContractInfo[];
  defaultSymbols: string[];
  loading: boolean;
  onRun: (req: StudyRequest) => void;
}

export default function ControlsPanel({ contracts, defaultSymbols, loading, onRun }: Props) {
  const [symbols, setSymbols] = useState<string[]>(defaultSymbols);
  const [time, setTime] = useState("15:00");
  const [tz, setTz] = useState("America/New_York");
  const [lookbackValue, setLookbackValue] = useState(5);
  const [lookbackUnit, setLookbackUnit] = useState<"sec" | "min">("min");
  const [bucketSeconds, setBucketSeconds] = useState(10);
  const [singleDay, setSingleDay] = useState("2026-06-08");
  const [avgMode, setAvgMode] = useState<"last_n" | "range">("last_n");
  const [avgN, setAvgN] = useState(20);
  const [rangeStart, setRangeStart] = useState("2026-05-01");
  const [rangeEnd, setRangeEnd] = useState("2026-06-08");

  const toggleSymbol = (s: string) =>
    setSymbols((cur) => (cur.includes(s) ? cur.filter((x) => x !== s) : [...cur, s]));

  const submit = () => {
    const lookbackSeconds = lookbackUnit === "min" ? lookbackValue * 60 : lookbackValue;
    const req: StudyRequest = {
      symbols,
      benchmark_time: time,
      timezone: tz,
      lookback_seconds: lookbackSeconds,
      bucket_seconds: bucketSeconds,
      single_day: singleDay,
      average:
        avgMode === "last_n"
          ? { mode: "last_n", n: avgN }
          : { mode: "range", start: rangeStart, end: rangeEnd },
    };
    onRun(req);
  };

  return (
    <div className="controls">
      <div className="control-group symbols">
        <label>Symbols</label>
        <div className="chips">
          {contracts.map((c) => (
            <button
              key={c.symbol}
              className={`chip ${symbols.includes(c.symbol) ? "chip-on" : ""}`}
              onClick={() => toggleSymbol(c.symbol)}
              title={c.name}
            >
              {c.symbol}
            </button>
          ))}
        </div>
      </div>

      <div className="control-group">
        <label>Benchmark time</label>
        <input type="time" value={time} onChange={(e) => setTime(e.target.value)} />
        <select
          value=""
          onChange={(e) => {
            const p = PRESETS.find((x) => x.label === e.target.value);
            if (p) {
              setTime(p.time);
              setTz(p.tz);
            }
          }}
        >
          <option value="">presets…</option>
          {PRESETS.map((p) => (
            <option key={p.label} value={p.label}>
              {p.label}
            </option>
          ))}
        </select>
      </div>

      <div className="control-group">
        <label>Timezone</label>
        <select value={tz} onChange={(e) => setTz(e.target.value)}>
          {TIMEZONES.map((z) => (
            <option key={z} value={z}>
              {z}
            </option>
          ))}
        </select>
      </div>

      <div className="control-group">
        <label>Lookback window</label>
        <div className="row">
          <input
            type="number"
            min={1}
            value={lookbackValue}
            onChange={(e) => setLookbackValue(Number(e.target.value))}
          />
          <select value={lookbackUnit} onChange={(e) => setLookbackUnit(e.target.value as "sec" | "min")}>
            <option value="sec">seconds</option>
            <option value="min">minutes</option>
          </select>
        </div>
      </div>

      <div className="control-group">
        <label>Histogram bucket (sec)</label>
        <input
          type="number"
          min={1}
          value={bucketSeconds}
          onChange={(e) => setBucketSeconds(Number(e.target.value))}
        />
      </div>

      <div className="control-group">
        <label>Single day</label>
        <input type="date" value={singleDay} onChange={(e) => setSingleDay(e.target.value)} />
      </div>

      <div className="control-group">
        <label>Average over</label>
        <select value={avgMode} onChange={(e) => setAvgMode(e.target.value as "last_n" | "range")}>
          <option value="last_n">last N trading days</option>
          <option value="range">date range</option>
        </select>
        {avgMode === "last_n" ? (
          <input
            type="number"
            min={1}
            max={140}
            value={avgN}
            onChange={(e) => setAvgN(Number(e.target.value))}
          />
        ) : (
          <div className="row">
            <input type="date" value={rangeStart} onChange={(e) => setRangeStart(e.target.value)} />
            <input type="date" value={rangeEnd} onChange={(e) => setRangeEnd(e.target.value)} />
          </div>
        )}
      </div>

      <div className="control-group run">
        <button className="run-btn" onClick={submit} disabled={loading || symbols.length === 0}>
          {loading ? "Loading…" : "Run study"}
        </button>
      </div>
    </div>
  );
}
