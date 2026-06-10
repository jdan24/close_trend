import { AgGridReact } from "ag-grid-react";
import type { ColDef } from "ag-grid-community";
import type { DayRow } from "../api/types";
import { toThirtySeconds } from "../lib/format";

interface Props {
  rows: DayRow[];
  subdivisions: number;
}

export default function DayBreakdownGrid({ rows, subdivisions }: Props) {
  const priceFmt = (p: number | null) =>
    p == null ? "—" : toThirtySeconds(p, subdivisions);

  const columns: ColDef<DayRow>[] = [
    { field: "date", headerName: "Date", sort: "desc", width: 120 },
    { field: "weekday_label", headerName: "Day", width: 80 },
    {
      field: "open_price",
      headerName: "Open",
      valueFormatter: (p) => priceFmt(p.value),
      width: 110,
    },
    {
      field: "close_price",
      headerName: "Close",
      valueFormatter: (p) => priceFmt(p.value),
      width: 110,
    },
    {
      field: "net_ticks",
      headerName: "Net (ticks)",
      width: 120,
      valueFormatter: (p) =>
        p.value == null ? "—" : `${p.value > 0 ? "+" : ""}${p.value.toFixed(2)}`,
      cellClassRules: {
        "cell-up": (p) => (p.value ?? 0) > 0,
        "cell-down": (p) => (p.value ?? 0) < 0,
      },
    },
    { field: "direction", headerName: "Dir", width: 80 },
    {
      field: "volume",
      headerName: "Volume",
      width: 120,
      valueFormatter: (p) => (p.value == null ? "—" : Math.round(p.value).toLocaleString()),
    },
    {
      field: "final_bucket_pct",
      headerName: "% in last bucket",
      width: 150,
      valueFormatter: (p) => (p.value == null ? "—" : `${p.value.toFixed(0)}%`),
    },
  ];

  return (
    <div className="ag-theme-quartz-dark" style={{ height: 320, width: "100%" }}>
      <AgGridReact<DayRow>
        rowData={rows}
        columnDefs={columns}
        defaultColDef={{ sortable: true, filter: true, resizable: true }}
      />
    </div>
  );
}
