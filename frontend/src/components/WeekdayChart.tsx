import ReactECharts from "echarts-for-react";
import type { WeekdayStat } from "../api/types";

const AXIS = "#8a93a6";
const GRID_LINE = "rgba(138, 147, 166, 0.15)";
const UP = "#51cf66";
const DOWN = "#ff6b6b";

export default function WeekdayChart({ stats }: { stats: WeekdayStat[] }) {
  const labels = stats.map((s) => `${s.weekday_label}\n(n=${s.n})`);
  const bars = stats.map((s) => ({
    value: s.mean_ticks,
    itemStyle: { color: s.mean_ticks >= 0 ? UP : DOWN },
  }));
  // ±1σ error bars rendered as a custom series.
  const errorData = stats.map((s, i) => [i, s.mean_ticks - s.std, s.mean_ticks + s.std]);

  const option = {
    backgroundColor: "transparent",
    animation: false,
    title: {
      text: "Net move by weekday (ticks)",
      left: "center",
      textStyle: { color: AXIS, fontSize: 13, fontWeight: "normal" as const },
    },
    tooltip: {
      trigger: "axis",
      formatter: (params: any[]) => {
        const i = params[0].dataIndex;
        const s = stats[i];
        return `<b>${s.weekday_label}</b><br/>mean: ${s.mean_ticks.toFixed(2)} ticks<br/>±1σ: ${s.std.toFixed(2)}<br/>% up: ${(s.pct_up * 100).toFixed(0)}%<br/>n: ${s.n}`;
      },
    },
    grid: { left: 48, right: 16, top: 40, bottom: 40 },
    xAxis: {
      type: "category",
      data: labels,
      axisLabel: { color: AXIS, lineHeight: 14 },
      axisLine: { lineStyle: { color: AXIS } },
    },
    yAxis: {
      type: "value",
      name: "ticks",
      nameTextStyle: { color: AXIS },
      axisLabel: { color: AXIS },
      splitLine: { lineStyle: { color: GRID_LINE } },
    },
    series: [
      { type: "bar", data: bars, barWidth: "55%" },
      {
        type: "custom",
        renderItem: (_params: any, api: any) => {
          const xValue = api.value(0);
          const lowPoint = api.coord([xValue, api.value(1)]);
          const highPoint = api.coord([xValue, api.value(2)]);
          const halfWidth = 6;
          const style = { stroke: AXIS, lineWidth: 1.5 };
          return {
            type: "group",
            children: [
              {
                type: "line",
                shape: { x1: lowPoint[0], y1: lowPoint[1], x2: highPoint[0], y2: highPoint[1] },
                style,
              },
              {
                type: "line",
                shape: { x1: lowPoint[0] - halfWidth, y1: lowPoint[1], x2: lowPoint[0] + halfWidth, y2: lowPoint[1] },
                style,
              },
              {
                type: "line",
                shape: { x1: highPoint[0] - halfWidth, y1: highPoint[1], x2: highPoint[0] + halfWidth, y2: highPoint[1] },
                style,
              },
            ],
          };
        },
        data: errorData,
        z: 5,
      },
    ],
  };

  return <ReactECharts option={option} style={{ height: 260, width: "100%" }} notMerge />;
}
