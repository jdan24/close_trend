import { useState } from "react";
import type { SymbolResult } from "../api/types";
import PriceVolumeChart, { type ViewMode } from "./PriceVolumeChart";
import WeekdayChart from "./WeekdayChart";
import TrendStats from "./TrendStats";
import DayBreakdownGrid from "./DayBreakdownGrid";

// Sub-divisions of a 32nd per contract, for 32nds display.
const SUBDIVISIONS: Record<string, number> = {
  WNU6: 1,
  USU6: 1,
  UXYU6: 2,
  TYU6: 2,
  FVU6: 4,
  TUU6: 8,
};

interface Props {
  result: SymbolResult;
  lookbackSeconds: number;
}

export default function SecurityCard({ result, lookbackSeconds }: Props) {
  const [view, setView] = useState<ViewMode>("both");
  const [showDays, setShowDays] = useState(false);
  const subdivisions = SUBDIVISIONS[result.symbol] ?? 1;

  return (
    <section className="card">
      <header className="card-head">
        <div>
          <h2>{result.symbol}</h2>
          <span className="card-sub">{result.name}</span>
        </div>
        <div className="view-toggle">
          {(["single", "average", "both"] as ViewMode[]).map((v) => (
            <button
              key={v}
              className={view === v ? "on" : ""}
              onClick={() => setView(v)}
            >
              {v === "single" ? "Single day" : v === "average" ? "Average" : "Both"}
            </button>
          ))}
        </div>
      </header>

      <TrendStats stats={result.stats} />

      <PriceVolumeChart result={result} view={view} lookbackSeconds={lookbackSeconds} />

      <div className="card-lower">
        <WeekdayChart stats={result.weekday_stats} />
      </div>

      <button className="link-btn" onClick={() => setShowDays((s) => !s)}>
        {showDays ? "▾ Hide" : "▸ Show"} per-day breakdown ({result.day_breakdown.length} days)
      </button>
      {showDays && <DayBreakdownGrid rows={result.day_breakdown} subdivisions={subdivisions} />}

      {result.warnings.length > 0 && (
        <details className="warnings">
          <summary>{result.warnings.length} warning(s)</summary>
          <ul>
            {result.warnings.slice(0, 20).map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
