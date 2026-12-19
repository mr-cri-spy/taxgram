export interface GraphSnapshot {
  nodes: { id: string; kind: string; label: string; tax_year: number | null; source_ids: string[]; attributes: Record<string, unknown> }[];
  edges: { id: string; source: string; target: string; relationship: string; tax_year: number | null; source_ids: string[]; verification_status: string }[];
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

export interface FormField {
  field_id: string;
  line_code: string;
  label: string;
  page: number;
  data_type: string;
  external_references: string[];
  dependencies: string[];
  operation: string | null;
  status: string;
}

export interface FormFieldsResponse {
  form_id: string;
  tax_year: number;
  source_id: string;
  source_url: string;
  catalog_status: string;
  fields: FormField[];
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
  sources: (taxYear = 2025) => read<SourceCandidatesResponse>(`/v1/sources/candidates?tax_year=${taxYear}`),
  formFields: () => read<FormFieldsResponse>("/v1/forms/1040/2025/fields"),
  schedule1Fields: () => read<FormFieldsResponse>("/v1/forms/schedule-1/2025/fields"),
  schedule1aFields: () => read<FormFieldsResponse>("/v1/forms/schedule-1a/2025/fields"),
  schedule2Fields: () => read<FormFieldsResponse>("/v1/forms/schedule-2/2025/fields"),
  schedule3Fields: () => read<FormFieldsResponse>("/v1/forms/schedule-3/2025/fields"),
  scheduleAFields: () => read<FormFieldsResponse>("/v1/forms/schedule-a/2025/fields"),
  scheduleCFields: () => read<FormFieldsResponse>("/v1/forms/schedule-c/2025/fields"),
  scheduleDFields: () => read<FormFieldsResponse>("/v1/forms/schedule-d/2025/fields"),
  scheduleEFields: () => read<FormFieldsResponse>("/v1/forms/schedule-e/2025/fields"),
  scheduleBFields: () => read<FormFieldsResponse>("/v1/forms/schedule-b/2025/fields"),
  schedule8812Fields: () => read<FormFieldsResponse>("/v1/forms/schedule-8812/2025/fields"),
  scheduleSEFields: () => read<FormFieldsResponse>("/v1/forms/schedule-se/2025/fields"),
  scheduleFFields: () => read<FormFieldsResponse>("/v1/forms/schedule-f/2025/fields")
};
