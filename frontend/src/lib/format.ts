// Treasury futures display helpers.

// Convert a decimal price to 32nds notation, e.g. 110.515625 -> "110-16+"
// `subdivisions` = sub-divisions of a 32nd that the contract trades in
// (1 = whole 32nds, 2 = half, 4 = quarter, 8 = eighth).
export function toThirtySeconds(price: number, subdivisions = 1): string {
  const handle = Math.floor(price);
  const frac = price - handle;
  const total32 = frac * 32; // 32nds, possibly fractional
  const whole32 = Math.floor(total32 + 1e-9);
  const sub = Math.round((total32 - whole32) * subdivisions);
  const pad = whole32.toString().padStart(2, "0");
  if (subdivisions === 1 || sub === 0) {
    return `${handle}-${pad}`;
  }
  if (subdivisions === 2) {
    return `${handle}-${pad}${sub === 1 ? "+" : ""}`;
  }
  // quarter / eighth: trailing digit is eighths-of-a-32nd
  const eighths = Math.round((total32 - whole32) * 8);
  return `${handle}-${pad}${eighths}`;
}

export function fmtTicks(ticks: number | null | undefined, digits = 2): string {
  if (ticks === null || ticks === undefined || Number.isNaN(ticks)) return "—";
  const sign = ticks > 0 ? "+" : "";
  return `${sign}${ticks.toFixed(digits)}`;
}

export function fmtPct(frac: number | null | undefined): string {
  if (frac === null || frac === undefined || Number.isNaN(frac)) return "—";
  return `${(frac * 100).toFixed(0)}%`;
}

export function fmtNum(n: number | null | undefined, digits = 0): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return n.toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function fmtTStat(t: number | null | undefined): string {
  if (t === null || t === undefined || Number.isNaN(t)) return "—";
  return t.toFixed(2);
}

// Format seconds-to-event for axis labels: -120 -> "-2m", -45 -> "-45s", 0 -> "0".
export function fmtTimeToEvent(sec: number): string {
  if (sec === 0) return "0";
  const abs = Math.abs(sec);
  if (abs >= 60 && abs % 60 === 0) return `-${abs / 60}m`;
  if (abs >= 60) return `-${(abs / 60).toFixed(1)}m`;
  return `-${abs}s`;
}
