import { useEffect, useState } from "react";
import { getHealth } from "../api/client";
import type { HealthResponse } from "../api/types";

export default function ConnectionStatus() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const poll = () =>
      getHealth()
        .then((h) => active && (setHealth(h), setError(null)))
        .catch((e) => active && setError(String(e)));
    poll();
    const id = setInterval(poll, 15000);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, []);

  if (error) {
    return <span className="conn conn-down">backend unreachable</span>;
  }
  if (!health) {
    return <span className="conn conn-idle">checking…</span>;
  }
  const live = health.mode === "live" && health.bloomberg_connected;
  return (
    <span
      className={`conn ${live ? "conn-live" : "conn-mock"}`}
      title={health.detail}
    >
      {live ? "● Bloomberg live" : "● Mock data"}
    </span>
  );
}
