export interface GraphSnapshot {
  nodes: { id: string; kind: string; label: string; tax_year: number | null; source_ids: string[] }[];
  edges: { id: string; source: string; target: string; relationship: string; tax_year: number | null; source_ids: string[] }[];
}

export interface SourceCandidate {
  source_id: string;
  title: string;
  uri: string;
  category: string;
  tax_years: number[];
  verification_status: string;
  content_sha256: string | null;
}

export interface SourceCandidatesResponse {
  tax_year: number;
  sources: SourceCandidate[];
}

async function read<T>(path: string): Promise<T> {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status}: ${detail || response.statusText}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => read<{ status: string; service: string; scope: string }>("/health"),
  graph: () => read<GraphSnapshot>("/v1/graph"),
  sources: (taxYear = 2025) => read<SourceCandidatesResponse>(`/v1/sources/candidates?tax_year=${taxYear}`)
};
