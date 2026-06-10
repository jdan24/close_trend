import type {
  ContractsResponse,
  HealthResponse,
  StudyRequest,
  StudyResponse,
} from "./types";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(`${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export async function getHealth(): Promise<HealthResponse> {
  return json(await fetch("/api/health"));
}

export async function getContracts(): Promise<ContractsResponse> {
  return json(await fetch("/api/contracts"));
}

export async function runStudy(req: StudyRequest): Promise<StudyResponse> {
  return json(
    await fetch("/api/study", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    }),
  );
}
