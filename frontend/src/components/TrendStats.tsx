import type { TrendStats as Stats } from "../api/types";
import { fmtNum, fmtPct, fmtTicks, fmtTStat } from "../lib/format";

function Stat({ label, value, hint, tone }: { label: string; value: string; hint?: string; tone?: "up" | "down" | "neutral" }) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className={`stat-value ${tone ?? ""}`}>{value}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}

export default function TrendStats({ stats }: { stats: Stats }) {
  const netTone = stats.net_ticks > 0 ? "up" : stats.net_ticks < 0 ? "down" : "neutral";
  const significant = stats.t_stat !== null && Math.abs(stats.t_stat) >= 2;
  return (
    <div className="stats-strip">
      <Stat label="Avg net move" value={`${fmtTicks(stats.net_ticks)} ticks`} tone={netTone} />
      <Stat label="% days up" value={fmtPct(stats.pct_up)} tone={stats.pct_up >= 0.5 ? "up" : "down"} />
      <Stat label="Drift / min" value={`${fmtTicks(stats.drift_per_min)} ticks`} tone={netTone} />
      <Stat
        label="t-stat"
        value={fmtTStat(stats.t_stat)}
        hint={significant ? "significant (|t|≥2)" : "not significant"}
        tone={significant ? (stats.net_ticks > 0 ? "up" : "down") : "neutral"}
      />
      <Stat label="Days" value={fmtNum(stats.n_days)} />
    </div>
  );
}
