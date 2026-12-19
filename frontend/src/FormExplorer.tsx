import { ArrowUpRight, LockKeyhole, Search, ShieldCheck } from "lucide-react";
import type { FormField } from "./api";

export function FormExplorer({ fields, query, setQuery, formTitle = "Form 1040", pdfUrl = "https://www.irs.gov/pub/irs-prior/f1040--2025.pdf", formDescription = "An extracted inventory of the 2025 Form 1040 lines, explicit on-form arithmetic and external form references." }: {
  fields: FormField[];
  query: string;
  setQuery: (value: string) => void;
  formTitle?: string;
  pdfUrl?: string;
  formDescription?: string;
}) {
  return <>
    <div className="page-header">
      <div>
        <div className="eyebrow">FORM & SCHEDULE INTELLIGENCE · TAX YEAR 2025</div>
        <h1>{formTitle} field explorer</h1>
        <p>{formDescription}</p>
      </div>
      <a className="primary-button" href={pdfUrl} target="_blank" rel="noreferrer">Official IRS PDF <ArrowUpRight size={14}/></a>
    </div>
    <div className="notice-bar"><ShieldCheck size={17}/><span>Field labels are extracted from the official IRS form. This catalog is not yet human-reviewed; external schedule mappings and tax rules are not inferred.</span></div>
    <div className="toolbar">
      <div className="search-field"><Search size={16}/><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search line number, label or data type" aria-label={`Search ${formTitle} fields`}/></div>
      <div className="filter-chip">Tax year <strong>2025</strong></div>
      <div className="result-count">{fields.length} fields</div>
    </div>
    <div className="panel table-panel">
      <table>
        <thead><tr><th>LINE</th><th>FIELD LABEL</th><th>TYPE</th><th>ON-FORM DEPENDENCIES</th><th>EXTERNAL REFERENCES</th></tr></thead>
        <tbody>{fields.map((field) => <tr key={field.field_id}>
          <td><span className="year-tag">{field.line_code}</span></td>
          <td><div className="table-title"><div><strong>{field.label}</strong><small className="mono">Page {field.page} · {field.status}</small></div></div></td>
          <td>{field.data_type}</td>
          <td>{field.operation ? <span className="dependency-chip">{field.operation}: {field.dependencies.join(", ")}</span> : <span className="muted-cell">—</span>}</td>
          <td>{field.external_references.length ? field.external_references.join("; ") : <span className="muted-cell">—</span>}</td>
        </tr>)}</tbody>
      </table>
      {fields.length === 0 && <div className="table-empty">No fields match this search.</div>}
    </div>
    <div className="footnote"><LockKeyhole size={14}/> Only arithmetic explicitly printed on this form is represented as an internal dependency. Cross-form mappings are included only where the source explicitly supports them; no tax rule is inferred.</div>
  </>;
}
