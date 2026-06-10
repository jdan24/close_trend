import { AgGridReact } from "ag-grid-react";
import type { ColDef } from "ag-grid-community";
import type { SymbolResult } from "../api/types";

interface SummaryRow {
  symbol: string;
  name: string;
  net_ticks: number;
  pct_up: number;
  drift_per_min: number;
  t_stat: number | null;
  n_days: number;
}

export default function SummaryGrid({ results }: { results: SymbolResult[] }) {
  const rows: SummaryRow[] = results.map((r) => ({
    symbol: r.symbol,
    name: r.name,
    net_ticks: r.stats.net_ticks,
    pct_up: r.stats.pct_up,
    drift_per_min: r.stats.drift_per_min,
    t_stat: r.stats.t_stat,
    n_days: r.stats.n_days,
  }));

  const signedTicks = (v: number | null) =>
    v == null ? "—" : `${v > 0 ? "+" : ""}${v.toFixed(2)}`;

  const columns: ColDef<SummaryRow>[] = [
    { field: "symbol", headerName: "Symbol", width: 110, pinned: "left" },
    { field: "name", headerName: "Contract", flex: 1, minWidth: 180 },
    {
      field: "net_ticks",
      headerName: "Avg net (ticks)",
      width: 150,
      valueFormatter: (p) => signedTicks(p.value),
      cellClassRules: {
        "cell-up": (p) => (p.value ?? 0) > 0,
        "cell-down": (p) => (p.value ?? 0) < 0,
      },
      sort: "desc",
    },
    {
      field: "pct_up",
      headerName: "% days up",
      width: 120,
      valueFormatter: (p) => (p.value == null ? "—" : `${(p.value * 100).toFixed(0)}%`),
    },
    {
      field: "drift_per_min",
      headerName: "Drift / min",
      width: 130,
      valueFormatter: (p) => signedTicks(p.value),
    },
    {
      field: "t_stat",
      headerName: "t-stat",
      width: 110,
      valueFormatter: (p) => (p.value == null ? "—" : p.value.toFixed(2)),
      cellClassRules: {
        "cell-strong": (p) => p.value != null && Math.abs(p.value) >= 2,
      },
    },
    { field: "n_days", headerName: "Days", width: 90 },
  ];

  return (
    <div className="ag-theme-quartz-dark" style={{ height: 260, width: "100%" }}>
      <AgGridReact<SummaryRow>
        rowData={rows}
        columnDefs={columns}
        defaultColDef={{ sortable: true, filter: true, resizable: true }}
      />
    </div>
  );
}
