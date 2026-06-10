export interface PricePoint {
  t: number;
  price: number;
  ticks: number;
}

export interface VolumeBucket {
  t: number;
  volume: number;
}

export interface AveragePoint {
  t: number;
  mean: number;
  std: number;
  n: number;
}

export interface WeekdayStat {
  weekday: number;
  weekday_label: string;
  mean_ticks: number;
  pct_up: number;
  std: number;
  n: number;
}

export interface DayRow {
  date: string;
  open_price: number | null;
  close_price: number | null;
  net_ticks: number | null;
  direction: string | null;
  volume: number;
  final_bucket_pct: number | null;
  weekday_label: string;
}

export interface TrendStats {
  n_days: number;
  net_ticks: number;
  pct_up: number;
  drift_per_min: number;
  t_stat: number | null;
}

export interface SymbolResult {
  symbol: string;
  bloomberg: string;
  name: string;
  tick_size: number;
  single_day_series: PricePoint[];
  volume_buckets: VolumeBucket[];
  average_series: AveragePoint[];
  average_volume: VolumeBucket[];
  stats: TrendStats;
  weekday_stats: WeekdayStat[];
  day_breakdown: DayRow[];
  warnings: string[];
}

export interface StudyResponse {
  benchmark_time: string;
  timezone: string;
  lookback_seconds: number;
  bucket_seconds: number;
  single_day: string;
  mode: "live" | "mock";
  results: SymbolResult[];
}

export interface AverageSpec {
  mode: "range" | "last_n";
  start?: string;
  end?: string;
  n?: number;
}

export interface StudyRequest {
  symbols: string[];
  benchmark_time: string;
  timezone: string;
  lookback_seconds: number;
  bucket_seconds: number;
  single_day: string;
  average: AverageSpec;
}

export interface HealthResponse {
  bloomberg_connected: boolean;
  mode: "live" | "mock";
  tick_history_days: number;
  detail: string;
}

export interface ContractInfo {
  symbol: string;
  bloomberg: string;
  name: string;
  tick_size: number;
}

export interface ContractsResponse {
  default_symbols: string[];
  contracts: ContractInfo[];
}
