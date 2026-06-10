import ReactECharts from "echarts-for-react";
import type { SymbolResult } from "../api/types";
import { fmtTimeToEvent } from "../lib/format";

export type ViewMode = "single" | "average" | "both";

const COLOR_SINGLE = "#4dabf7";
const COLOR_MEAN = "#ffd43b";
const COLOR_BAND = "rgba(255, 212, 59, 0.18)";
const COLOR_VOL = "#5c7cfa";
const AXIS = "#8a93a6";
const GRID_LINE = "rgba(138, 147, 166, 0.15)";

interface Props {
  result: SymbolResult;
  view: ViewMode;
  lookbackSeconds: number;
}

export default function PriceVolumeChart({ result, view, lookbackSeconds }: Props) {
  const showSingle = view === "single" || view === "both";
  const showAverage = view === "average" || view === "both";

  const xMin = -lookbackSeconds;

  const singleLine = result.single_day_series.map((p) => [p.t, p.ticks]);
  const meanLine = result.average_series.map((p) => [p.t, p.mean]);
  // ±1σ band as two stacked line series.
  const bandLower = result.average_series.map((p) => [p.t, p.mean - p.std]);
  const bandSpan = result.average_series.map((p) => [p.t, 2 * p.std]);

  const volSource = view === "average" ? result.average_volume : result.volume_buckets;
  const volBars = volSource.map((b) => [b.t, b.volume]);

  const series: any[] = [];

  if (showAverage && result.average_series.length > 0) {
    series.push(
      {
        name: "band-lower",
        type: "line",
        data: bandLower,
        lineStyle: { opacity: 0 },
        stack: "band",
        symbol: "none",
        silent: true,
        z: 1,
      },
      {
        name: "±1σ",
        type: "line",
        data: bandSpan,
        lineStyle: { opacity: 0 },
        areaStyle: { color: COLOR_BAND },
        stack: "band",
        symbol: "none",
        silent: true,
        z: 1,
      },
      {
        name: "Average",
        type: "line",
        data: meanLine,
        showSymbol: false,
        smooth: true,
        lineStyle: { color: COLOR_MEAN, width: 2.5 },
        itemStyle: { color: COLOR_MEAN },
        z: 3,
      },
    );
  }

  if (showSingle && result.single_day_series.length > 0) {
    series.push({
      name: "Single day",
      type: "line",
      data: singleLine,
      showSymbol: false,
      lineStyle: { color: COLOR_SINGLE, width: 1.8 },
      itemStyle: { color: COLOR_SINGLE },
      z: 4,
    });
  }

  series.push({
    name: "Volume",
    type: "bar",
    xAxisIndex: 1,
    yAxisIndex: 1,
    data: volBars,
    itemStyle: { color: COLOR_VOL, opacity: 0.75 },
    barWidth: "80%",
  });

  const option = {
    backgroundColor: "transparent",
    animation: false,
    legend: {
      data: [
        ...(showSingle ? ["Single day"] : []),
        ...(showAverage ? ["Average", "±1σ"] : []),
        "Volume",
      ],
      textStyle: { color: AXIS },
      top: 0,
    },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross", link: [{ xAxisIndex: "all" }] },
      valueFormatter: (v: number) => (v == null ? "—" : v.toFixed(2)),
    },
    axisPointer: { link: [{ xAxisIndex: "all" }] },
    grid: [
      { left: 56, right: 24, top: 36, height: "55%" },
      { left: 56, right: 24, top: "72%", height: "20%" },
    ],
    xAxis: [
      {
        type: "value",
        min: xMin,
        max: 0,
        gridIndex: 0,
        axisLabel: { show: false },
        axisLine: { lineStyle: { color: AXIS } },
        splitLine: { lineStyle: { color: GRID_LINE } },
      },
      {
        type: "value",
        min: xMin,
        max: 0,
        gridIndex: 1,
        axisLabel: {
          color: AXIS,
          formatter: (v: number) => fmtTimeToEvent(v),
        },
        axisLine: { lineStyle: { color: AXIS } },
        splitLine: { show: false },
      },
    ],
    yAxis: [
      {
        type: "value",
        name: "ticks",
        nameTextStyle: { color: AXIS },
        gridIndex: 0,
        axisLabel: { color: AXIS },
        axisLine: { lineStyle: { color: AXIS } },
        splitLine: { lineStyle: { color: GRID_LINE } },
      },
      {
        type: "value",
        name: "vol",
        nameTextStyle: { color: AXIS },
        gridIndex: 1,
        axisLabel: { color: AXIS },
        axisLine: { lineStyle: { color: AXIS } },
        splitLine: { show: false },
      },
    ],
    series,
  };

  return (
    <ReactECharts
      option={option}
      style={{ height: 360, width: "100%" }}
      notMerge
    />
  );
}
