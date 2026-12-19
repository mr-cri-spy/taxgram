import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  Activity, ArrowUpRight, BookOpen, CheckCircle2, ChevronDown, CircleHelp,
  FileText, GitBranch, Layers3, LockKeyhole, Network, RefreshCw,
  Search, ShieldCheck, Sigma, Sparkles
} from "lucide-react";
import { api, type FormField, type GraphSnapshot, type SourceCandidate } from "./api";
import { FormExplorer } from "./FormExplorer";

type Page = "overview" | "sources" | "form" | "schedule1" | "schedule1a" | "graph" | "calculations" | "architecture";
type LoadState = "loading" | "ready" | "error";

const navigation: { id: Page; label: string; icon: typeof Activity; group: string }[] = [
  { id: "overview", label: "Overview", icon: Activity, group: "WORKSPACE" },
  { id: "sources", label: "IRS source library", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "form", label: "Form 1040 explorer", icon: BookOpen, group: "TAX KNOWLEDGE" },
  { id: "schedule1", label: "Schedule 1 explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedule1a", label: "Schedule 1-A explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "graph", label: "Knowledge graph", icon: Network, group: "TAX KNOWLEDGE" },
  { id: "calculations", label: "Calculation workbench", icon: Sigma, group: "TAX EXECUTION" },
  { id: "architecture", label: "Architecture & trust", icon: ShieldCheck, group: "GOVERNANCE" }
];

export function App() {
  const [page, setPage] = useState<Page>("overview");
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [graph, setGraph] = useState<GraphSnapshot>({ nodes: [], edges: [] });
  const [sources, setSources] = useState<SourceCandidate[]>([]);
  const [formFields, setFormFields] = useState<FormField[]>([]);
  const [schedule1Fields, setSchedule1Fields] = useState<FormField[]>([]);
  const [schedule1aFields, setSchedule1aFields] = useState<FormField[]>([]);
  const [service, setService] = useState("checking");
  const [query, setQuery] = useState("");

  const refresh = async () => {
    setState("loading");
    setError("");
    try {
      const [health, graphData, sourceData, formData, schedule1Data, schedule1aData] = await Promise.all([
        api.health(), api.graph(), api.sources(2025), api.formFields(), api.schedule1Fields(), api.schedule1aFields()
      ]);
      setService(health.status);
      setGraph(graphData);
      setSources(sourceData.sources);
      setFormFields(formData.fields);
      setSchedule1Fields(schedule1Data.fields);
      setSchedule1aFields(schedule1aData.fields);
      setState("ready");
    } catch (reason) {
      setService("unavailable");
      setError(reason instanceof Error ? reason.message : "Unable to connect to TaxGram API");
      setState("error");
    }
  };

  useEffect(() => { void refresh(); }, []);

  const filteredSources = useMemo(() => sources.filter((source) =>
    `${source.title} ${source.category} ${source.source_id}`.toLowerCase().includes(query.toLowerCase())
  ), [sources, query]);
  const filteredFormFields = useMemo(() => formFields.filter((field) =>
    `${field.line_code} ${field.label} ${field.data_type}`.toLowerCase().includes(query.toLowerCase())
  ), [formFields, query]);

  const filteredSchedule1Fields = useMemo(() => schedule1Fields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [schedule1Fields, query]);

  const filteredSchedule1aFields = useMemo(() => schedule1aFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [schedule1aFields, query]);

  const title = navigation.find((item) => item.id === page)?.label ?? "Overview";
  const groups = [...new Set(navigation.map((item) => item.group))];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-symbol"><Network size={21} strokeWidth={2.2} /></div>
          <div><div className="brand-name">TaxGram</div><div className="brand-caption">TAX INTELLIGENCE OS</div></div>
        </div>
        <div className="workspace-switch"><div className="workspace-dot"/><div className="workspace-copy"><span>US Individual Tax</span><small>Knowledge workspace</small></div><ChevronDown size={15}/></div>
        <nav aria-label="Main navigation" className="nav-area">
          {groups.map((group) => (
            <div className="nav-group" key={group}>
              <div className="nav-heading">{group}</div>
              {navigation.filter((item) => item.group === group).map((item) => {
                const Icon = item.icon;
                return <button key={item.id} className={`nav-item ${page === item.id ? "active" : ""}`} onClick={() => setPage(item.id)}>
                  <Icon size={17}/><span>{item.label}</span>{item.id === "sources" && <span className="nav-count">{sources.length}</span>}
                </button>;
              })}
            </div>
          ))}
        </nav>
        <div className="sidebar-footer"><div className="privacy-lock"><LockKeyhole size={14}/> Synthetic workspace</div><div className="build-version">TAXGRAM FOUNDATION · v0.1</div></div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>TaxGram</span><span className="slash">/</span><strong>{title}</strong></div>
          <div className="topbar-actions">
            <div className={`connection ${service === "ok" ? "online" : service === "checking" ? "checking" : "offline"}`}><span/>{service === "ok" ? "API connected" : service === "checking" ? "Connecting" : "API unavailable"}</div>
            <button className="icon-button" aria-label="Refresh data" onClick={() => void refresh()}><RefreshCw size={16}/></button>
            <div className="avatar">TG</div>
          </div>
        </header>

        <div className="page-content">
          {state === "error" && <div className="error-banner" role="alert"><CircleHelp size={18}/><div><strong>TaxGram API is unavailable</strong><p>{error}. Start the FastAPI service and refresh.</p></div><button onClick={() => void refresh()}>Retry</button></div>}
          {page === "overview" && <Overview graph={graph} sources={sources} state={state} onNavigate={setPage}/>}
          {page === "sources" && <SourceLibrary sources={filteredSources} query={query} setQuery={setQuery} state={state}/>}
          {page === "form" && <FormExplorer fields={filteredFormFields} query={query} setQuery={setQuery}/>}
          {page === "schedule1" && <FormExplorer fields={filteredSchedule1Fields} query={query} setQuery={setQuery} formTitle="Schedule 1 (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040s1--2025.pdf" formDescription="An extracted inventory of 2025 Schedule 1 additional income and adjustments, including printed subtotal dependencies and Form 1040 output mappings."/>}
          {page === "schedule1a" && <FormExplorer fields={filteredSchedule1aFields} query={query} setQuery={setQuery} formTitle="Schedule 1-A (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf" formDescription="An extracted inventory of 2025 Schedule 1-A additional deductions, including MAGI, tips, overtime, vehicle loan interest, senior deduction and Form 1040 output mapping."/>}
          {page === "graph" && <GraphExplorer graph={graph} state={state}/>}
          {page === "calculations" && <CalculationWorkbench/>}
          {page === "architecture" && <Architecture/>}
        </div>
      </main>
    </div>
  );
}

function PageHeader({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) {
  return <div className="page-header"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function Overview({ graph, sources, state, onNavigate }: { graph: GraphSnapshot; sources: SourceCandidate[]; state: LoadState; onNavigate: (page: Page) => void }) {
  return <>
    <PageHeader eyebrow="TAX KNOWLEDGE ENVIRONMENT · TAX YEAR 2025" title="Tax intelligence, connected." description="A source-backed workspace for exploring IRS authority, tax concepts, evidence and deterministic execution." action={<button className="primary-button" onClick={() => onNavigate("sources")}><BookOpen size={16}/> Explore IRS sources</button>}/>
    <section className="metrics-grid" aria-label="Live platform metrics">
      <Metric icon={FileText} label="Source candidates" value={state === "ready" ? String(sources.length) : "—"} note="2025 Form 1040 corpus"/>
      <Metric icon={ShieldCheck} label="Verified sources" value="0" note="Awaiting retrieval and review"/>
      <Metric icon={Network} label="Graph nodes" value={state === "ready" ? String(graph.nodes.length) : "—"} note="Live API count"/>
      <Metric icon={GitBranch} label="Relationships" value={state === "ready" ? String(graph.edges.length) : "—"} note="Live API count"/>
    </section>
    <section className="overview-grid">
      <div className="panel source-panel">
        <div className="panel-heading"><div><div className="eyebrow">SOURCE AUTHORITY</div><h2>2025 IRS source coverage</h2></div><button className="text-button" onClick={() => onNavigate("sources")}>Open library <ArrowUpRight size={14}/></button></div>
        <div className="source-list">
          {sources.length === 0 ? <EmptyState icon={FileText} title="No source candidates loaded" body="Connect the API to inspect the current IRS source registry."/> : sources.map((source) => <div className="source-row" key={source.source_id}><div className="file-icon"><FileText size={17}/></div><div className="source-meta"><strong>{source.title}</strong><span>{source.category.toUpperCase()} · TAX YEAR 2025</span></div><span className="status-pill candidate">DISCOVERED</span></div>)}
        </div>
        <div className="panel-foot"><span>Candidate metadata only</span><span>Not yet verified in TaxGram</span></div>
      </div>
      <div className="panel progress-panel">
        <div className="eyebrow">BUILD STATUS</div><h2>Foundation milestones</h2>
        <div className="milestone-list">
          <Milestone done label="Domain models & graph contracts" detail="Typed nodes, edges and tax-year traversal"/>
          <Milestone done label="Source governance" detail="Review states and provenance gates"/>
          <Milestone done label="IRS document pipeline" detail="Bounded retrieval and content-addressed storage"/>
          <Milestone done label="Source persistence" detail="SQLAlchemy repository and Alembic migration"/>
          <Milestone done label="Form 1040 field catalog" detail="189 extracted fields across both pages"/>
          <Milestone done label="Schedule 1 field catalog" detail="71 extracted fields with Form 1040 line 8 and 10 mappings"/>
          <Milestone done label="Schedule 1-A field catalog" detail="52 extracted fields with Form 1040 line 13b mapping"/>
          <Milestone active label="Tax ontology & schedules" detail="Versioned concepts, rules and cross-form dependencies"/>
          <Milestone label="Graph-driven execution" detail="Evidence mapping, calculations and lineage"/>
        </div>
      </div>
    </section>
    <section className="principles-grid">
      <Principle icon={ShieldCheck} title="Evidence before answers" body="Every material fact and relationship must have provenance and a review state."/>
      <Principle icon={Layers3} title="Tax-year aware" body="Form versions, source versions and rules are scoped to their applicable tax year."/>
      <Principle icon={Sigma} title="Deterministic execution" body="LLMs assist with understanding; approved calculation code produces amounts."/>
    </section>
  </>;
}

function Metric({ icon: Icon, label, value, note }: { icon: typeof Activity; label: string; value: string; note: string }) {
  return <div className="metric-card"><div className="metric-top"><span>{label}</span><Icon size={17}/></div><div className="metric-value">{value}</div><div className="metric-note">{note}</div></div>;
}

function SourceLibrary({ sources, query, setQuery, state }: { sources: SourceCandidate[]; query: string; setQuery: (value: string) => void; state: LoadState }) {
  return <>
    <PageHeader eyebrow="AUTHORITY & PROVENANCE" title="IRS source library" description="A controlled catalogue of official tax documents, revisions, applicability and verification state."/>
    <div className="notice-bar"><ShieldCheck size={17}/><span>Source candidates are not yet retrieved or verified. No source is currently approved for tax execution.</span></div>
    <div className="toolbar"><div className="search-field"><Search size={16}/><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search source title, category or ID" aria-label="Search sources"/></div><div className="filter-chip">Tax year <strong>2025</strong></div><div className="result-count">{sources.length} candidates</div></div>
    <div className="panel table-panel"><table><thead><tr><th>DOCUMENT</th><th>CATEGORY</th><th>TAX YEAR</th><th>VERIFICATION</th><th>PROVENANCE</th></tr></thead><tbody>{sources.map((source) => <tr key={source.source_id}><td><div className="table-title"><FileText size={17}/><div><strong>{source.title}</strong><small className="mono">{source.source_id}</small></div></div></td><td>{source.category}</td><td><span className="year-tag">{source.tax_years.join(", ")}</span></td><td><span className="status-pill candidate">{source.verification_status.replaceAll("_", " ")}</span></td><td><a href={source.uri} target="_blank" rel="noreferrer">Official IRS URL <ArrowUpRight size={13}/></a></td></tr>)}</tbody></table>{state === "loading" && <div className="table-empty">Loading source metadata…</div>}{state === "ready" && sources.length === 0 && <div className="table-empty">No source candidates match this search.</div>}</div>
    <div className="footnote"><LockKeyhole size={14}/> Source bytes are stored separately by SHA-256. Candidate records remain unusable until retrieval and human review.</div>
  </>;
}

function GraphExplorer({ graph, state }: { graph: GraphSnapshot; state: LoadState }) {
  const labels = new Map(graph.nodes.map((node) => [node.id, node.label]));
  const dependencies = graph.edges.filter((edge) => edge.relationship === "CALCULATED_FROM");
  const form1040Count = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("form1040:")).length;
  const schedule1Count = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule1:")).length;
  const schedule1aCount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule1a:")).length;
  const conceptCount = graph.nodes.filter((node) => node.kind === "TaxConcept").length;
  const conceptLinks = graph.edges.filter((edge) => edge.relationship === "REPORTED_ON");
  const crossFormMappings = graph.edges.filter((edge) => edge.relationship === "POPULATES_FIELD");
  return <>
    <PageHeader eyebrow="TAX ONTOLOGY & RELATIONSHIPS" title="Knowledge graph explorer" description="Explore IRS authority, Form 1040 and Schedule 1 fields, tax concepts and the printed cross-form mappings."/>
    <div className="notice-bar"><ShieldCheck size={17}/><span>Current graph contains extracted Form 1040 and Schedule 1 candidates. All relationships are unreviewed and excluded from execution traversal by default.</span></div>
    <div className="graph-toolbar"><div className="graph-filters"><span className="filter-chip">Tax year <strong>2025</strong></span><span className="filter-chip">Form 1040 <strong>{form1040Count} fields</strong></span><span className="filter-chip">Schedule 1 <strong>{schedule1Count} fields</strong></span><span className="filter-chip">Schedule 1-A <strong>{schedule1aCount} fields</strong></span><span className="filter-chip">Ontology <strong>{conceptCount} concepts</strong></span></div><span className="result-count">{graph.nodes.length} nodes · {graph.edges.length} relationships</span></div>
    <div className="graph-stage"><div className="graph-grid-bg"/><div className="graph-empty"><div className="graph-empty-icon"><Network size={28}/></div><h2>{state === "loading" ? "Loading graph" : (form1040Count + schedule1Count + schedule1aCount) + " form fields connected"}</h2><p>Source-to-field, printed arithmetic, ontology mappings and Schedule 1 to Form 1040 output edges are loaded as extracted candidates. Human review is required before execution.</p><div className="graph-legend"><span><i className="dot concept"/> Tax concepts</span><span><i className="dot source"/> IRS sources</span><span><i className="dot field"/> Form fields</span><span><i className="dot rule"/> Tax rules</span></div></div></div>
    <div className="panel graph-data-panel"><div className="panel-heading"><div><div className="eyebrow">SCHEDULE-TO-FORM LINEAGE</div><h2>Schedule 1 → Form 1040</h2></div><span className="status-pill candidate">NOT REVIEWED</span></div>
      {crossFormMappings.map((edge) => <div className="graph-edge-row" key={edge.id}><div className="graph-node-label">{labels.get(edge.source) ?? edge.source}</div><span className="edge-label">POPULATES_FIELD</span><div className="graph-node-label target">{labels.get(edge.target) ?? edge.target}</div><span className="status-pill candidate">{edge.verification_status}</span></div>)}
    </div>
    <div className="panel graph-data-panel"><div className="panel-heading"><div><div className="eyebrow">EXTRACTED ON-FORM RELATIONSHIPS</div><h2>Calculation dependencies</h2></div><span className="status-pill candidate">NOT REVIEWED</span></div>
      {dependencies.length ? dependencies.map((edge) => <div className="graph-edge-row" key={edge.id}><div className="graph-node-label">{labels.get(edge.source) ?? edge.source}</div><span className="edge-label">CALCULATED_FROM</span><div className="graph-node-label target">{labels.get(edge.target) ?? edge.target}</div><span className="status-pill candidate">{edge.verification_status}</span></div>) : <div className="table-empty">No calculation dependencies are available.</div>}
    </div>
    <div className="panel graph-data-panel"><div className="panel-heading"><div><div className="eyebrow">TAX ONTOLOGY MAPPINGS</div><h2>Concepts reported on Form 1040</h2></div><span className="status-pill candidate">NOT REVIEWED</span></div>
      {conceptLinks.map((edge) => <div className="graph-edge-row" key={edge.id}><div className="graph-node-label">{labels.get(edge.source) ?? edge.source}</div><span className="edge-label">REPORTED_ON</span><div className="graph-node-label target">{labels.get(edge.target) ?? edge.target}</div><span className="status-pill candidate">{edge.verification_status}</span></div>)}
    </div>
  </>;
}
function CalculationWorkbench() {
  return <>
    <PageHeader eyebrow="DETERMINISTIC TAX EXECUTION" title="Calculation workbench" description="Review calculation specifications, required inputs, tax-year parameters, validations and execution lineage."/>
    <div className="workbench-layout"><div className="panel workbench-main"><div className="panel-heading"><div><div className="eyebrow">EXECUTION CATALOGUE</div><h2>Approved calculations</h2></div><span className="status-pill pending">NOT CONFIGURED</span></div><EmptyState icon={Sigma} title="No tax calculations published" body="The foundation includes a Decimal-safe calculation runtime, but no tax formulas are activated until their IRS source, tax-year scope, inputs and validation tests are reviewed."/></div><div className="panel guardrail-panel"><div className="eyebrow">EXECUTION GUARDRAILS</div><h3>How TaxGram calculates</h3><Guardrail title="Verified inputs only" body="Unverified, inferred, missing or conflicting facts block execution."/><Guardrail title="Year-specific rules" body="A tax-year mismatch is an execution blocker, never an automatic fallback."/><Guardrail title="Explainable outputs" body="Every future result will record its calculation ID, inputs and derivation."/><Guardrail title="No LLM arithmetic" body="Language models can explain; deterministic code computes."/></div></div>
  </>;
}

function Architecture() {
  const layers = ["IRS source authority", "Evidence & taxpayer facts", "Tax ontology & graph", "Rule selection", "Deterministic calculations", "Validation & lineage", "Review & form output"];
  return <>
    <PageHeader eyebrow="PLATFORM GOVERNANCE" title="Architecture & trust" description="A transparent view of the system boundaries, implementation status and non-negotiable safety controls."/>
    <div className="architecture-grid"><div className="panel"><div className="eyebrow">LOGICAL EXECUTION MODEL</div><h2>From authority to output</h2><div className="layer-stack">{layers.map((layer, index) => <div className="layer" key={layer}><span>{String(index + 1).padStart(2, "0")}</span><strong>{layer}</strong>{index < layers.length - 1 && <i/>}</div>)}</div></div><div className="panel trust-panel"><div className="eyebrow">TRUST CONTRACT</div><h2>What the system will not do</h2><TrustItem title="Invent IRS authority" body="Unknown sources, missing documents and unverified rules remain explicit."/><TrustItem title="Mix tax years" body="Every form field and rule must resolve to a specific applicable year."/><TrustItem title="Turn missing into zero" body="Missing, unknown, not applicable, conflicting and explicit zero are separate states."/><TrustItem title="Let an LLM decide tax" body="Agents propose; reviewed rules and deterministic code execute."/><TrustItem title="Claim production readiness early" body="Security, tenant isolation and tax-professional review are separate release gates."/></div></div>
  </>;
}

function Milestone({ label, detail, done = false, active = false }: { label: string; detail: string; done?: boolean; active?: boolean }) {
  return <div className={`milestone ${done ? "done" : active ? "active" : ""}`}><div className="milestone-mark">{done ? <CheckCircle2 size={17}/> : active ? <Sparkles size={16}/> : <span/>}</div><div><strong>{label}</strong><small>{detail}</small></div><span className="milestone-state">{done ? "DONE" : active ? "IN PROGRESS" : "PLANNED"}</span></div>;
}

function Principle({ icon: Icon, title, body }: { icon: typeof Activity; title: string; body: string }) {
  return <div className="principle-card"><div className="principle-icon"><Icon size={18}/></div><div><strong>{title}</strong><p>{body}</p></div></div>;
}

function Guardrail({ title, body }: { title: string; body: string }) {
  return <div className="guardrail"><CheckCircle2 size={16}/><div><strong>{title}</strong><p>{body}</p></div></div>;
}

function TrustItem({ title, body }: { title: string; body: string }) {
  return <div className="trust-item"><LockKeyhole size={15}/><div><strong>{title}</strong><p>{body}</p></div></div>;
}

function EmptyState({ icon: Icon, title, body }: { icon: typeof Activity; title: string; body: string }) {
  return <div className="empty-state"><div className="empty-icon"><Icon size={22}/></div><h3>{title}</h3><p>{body}</p></div>;
}
