import { useEffect, useState } from "react";
import { getContracts, runStudy } from "./api/client";
import type { ContractsResponse, StudyRequest, StudyResponse } from "./api/types";
import ControlsPanel from "./components/ControlsPanel";
import SecurityCard from "./components/SecurityCard";
import SummaryGrid from "./components/SummaryGrid";
import ConnectionStatus from "./components/ConnectionStatus";

export default function App() {
  const [contracts, setContracts] = useState<ContractsResponse | null>(null);
  const [response, setResponse] = useState<StudyResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getContracts().then(setContracts).catch((e) => setError(String(e)));
  }, []);

  const handleRun = (req: StudyRequest) => {
    setLoading(true);
    setError(null);
    runStudy(req)
      .then(setResponse)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  };

  return (
    <div className="app">
      <header className="app-head">
        <div>
          <h1>Close-Trend</h1>
          <p className="tagline">Treasury futures drift into settlement / benchmark times</p>
        </div>
        <div className="head-right">
          {response && (
            <span className="ctx">
              {response.benchmark_time} {response.timezone} · {response.lookback_seconds}s window
            </span>
          )}
          <ConnectionStatus />
        </div>
      </header>

      {contracts && (
        <ControlsPanel
          contracts={contracts.contracts}
          defaultSymbols={contracts.default_symbols}
          loading={loading}
          onRun={handleRun}
        />
      )}

      {error && <div className="error">{error}</div>}

      {response && response.results.length > 0 && (
        <>
          <h3 className="section-title">Summary (averaged study)</h3>
          <SummaryGrid results={response.results} />
          <div className="cards">
            {response.results.map((r) => (
              <SecurityCard
                key={r.symbol}
                result={r}
                lookbackSeconds={response.lookback_seconds}
              />
            ))}
          </div>
        </>
      )}

      {!response && !error && (
        <div className="empty">Pick symbols and a benchmark time, then run a study.</div>
      )}
    </div>
  );
}
