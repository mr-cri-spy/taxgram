import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  Activity, ArrowUpRight, BookOpen, CheckCircle2, ChevronDown, CircleHelp,
  FileText, GitBranch, Layers3, LockKeyhole, Network, RefreshCw,
  Search, ShieldCheck, Sigma, Sparkles
} from "lucide-react";
import { api, type FormField, type GraphSnapshot, type SourceCandidate } from "./api";
import { FormExplorer } from "./FormExplorer";

type Page = "overview" | "sources" | "form" | "schedule1" | "schedule1a" | "schedule2" | "schedule3" | "schedulea" | "schedulec" | "scheduled" | "schedulee" | "scheduleb" | "schedule8812" | "schedulese" | "schedulef" | "graph" | "calculations" | "architecture";
type LoadState = "loading" | "ready" | "error";

const navigation: { id: Page; label: string; icon: typeof Activity; group: string }[] = [
  { id: "overview", label: "Overview", icon: Activity, group: "WORKSPACE" },
  { id: "sources", label: "IRS source library", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "form", label: "Form 1040 explorer", icon: BookOpen, group: "TAX KNOWLEDGE" },
  { id: "schedule1", label: "Schedule 1 explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedule1a", label: "Schedule 1-A explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedule2", label: "Schedule 2 explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedule3", label: "Schedule 3 explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedulea", label: "Schedule A explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedulec", label: "Schedule C explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "scheduled", label: "Schedule D explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedulee", label: "Schedule E explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "scheduleb", label: "Schedule B explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedule8812", label: "Schedule 8812 explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedulese", label: "Schedule SE explorer", icon: FileText, group: "TAX KNOWLEDGE" },
  { id: "schedulef", label: "Schedule F explorer", icon: FileText, group: "TAX KNOWLEDGE" },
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
  const [schedule2Fields, setSchedule2Fields] = useState<FormField[]>([]);
  const [schedule3Fields, setSchedule3Fields] = useState<FormField[]>([]);
  const [scheduleAFields, setScheduleAFields] = useState<FormField[]>([]);
  const [scheduleCFields, setScheduleCFields] = useState<FormField[]>([]);
  const [scheduleDFields, setScheduleDFields] = useState<FormField[]>([]);
  const [scheduleEFields, setScheduleEFields] = useState<FormField[]>([]);
  const [scheduleBFields, setScheduleBFields] = useState<FormField[]>([]);
  const [schedule8812Fields, setSchedule8812Fields] = useState<FormField[]>([]);
  const [scheduleSEFields, setScheduleSEFields] = useState<FormField[]>([]);
  const [scheduleFFields, setScheduleFFields] = useState<FormField[]>([]);
  const [service, setService] = useState("checking");
  const [query, setQuery] = useState("");

  const refresh = async () => {
    setState("loading");
    setError("");
    try {
      const [health, graphData, sourceData, formData, schedule1Data, schedule1aData, schedule2Data, schedule3Data, scheduleAData, scheduleCData, scheduleDData, scheduleEData, scheduleBData, schedule8812Data, scheduleSEData, scheduleFData] = await Promise.all([
        api.health(), api.graph(), api.sources(2025), api.formFields(), api.schedule1Fields(), api.schedule1aFields(), api.schedule2Fields(), api.schedule3Fields(), api.scheduleAFields(), api.scheduleCFields(), api.scheduleDFields(), api.scheduleEFields(), api.scheduleBFields(), api.schedule8812Fields(), api.scheduleSEFields(), api.scheduleFFields()
      ]);
      setService(health.status);
      setGraph(graphData);
      setSources(sourceData.sources);
      setFormFields(formData.fields);
      setSchedule1Fields(schedule1Data.fields);
      setSchedule1aFields(schedule1aData.fields);
      setSchedule2Fields(schedule2Data.fields);
      setSchedule3Fields(schedule3Data.fields);
      setScheduleAFields(scheduleAData.fields);
      setScheduleCFields(scheduleCData.fields);
      setScheduleDFields(scheduleDData.fields);
      setScheduleEFields(scheduleEData.fields);
      setScheduleBFields(scheduleBData.fields);
      setSchedule8812Fields(schedule8812Data.fields);
      setScheduleSEFields(scheduleSEData.fields);
      setScheduleFFields(scheduleFData.fields);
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

  const filteredSchedule2Fields = useMemo(() => schedule2Fields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [schedule2Fields, query]);

  const filteredSchedule3Fields = useMemo(() => schedule3Fields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [schedule3Fields, query]);

  const filteredScheduleAFields = useMemo(() => scheduleAFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [scheduleAFields, query]);

  const filteredScheduleCFields = useMemo(() => scheduleCFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [scheduleCFields, query]);

  const filteredScheduleDFields = useMemo(() => scheduleDFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [scheduleDFields, query]);

  const filteredScheduleEFields = useMemo(() => scheduleEFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [scheduleEFields, query]);

  const filteredScheduleBFields = useMemo(() => scheduleBFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [scheduleBFields, query]);

  const filteredSchedule8812Fields = useMemo(() => schedule8812Fields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [schedule8812Fields, query]);

  const filteredScheduleSEFields = useMemo(() => scheduleSEFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [scheduleSEFields, query]);

  const filteredScheduleFFields = useMemo(() => scheduleFFields.filter((field) =>
    (field.line_code + " " + field.label + " " + field.data_type).toLowerCase().includes(query.toLowerCase())
  ), [scheduleFFields, query]);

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
          <a href="/trace.html" style={{display:"block",padding:"12px",background:"#08695e",color:"white",borderRadius:7,marginBottom:12,textDecoration:"none"}}>Form 1040 field trace ↗</a>
          <a href="/clients.html" style={{display:"block",padding:"12px",marginBottom:12}}>Private client review ↗</a>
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
          {page === "schedule2" && <FormExplorer fields={filteredSchedule2Fields} query={query} setQuery={setQuery} formTitle="Schedule 2 (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040s2--2025.pdf" formDescription="An extracted inventory of 2025 additional taxes, including alternative minimum tax, payroll-related taxes, recaptures and other tax items that feed Form 1040 lines 17 and 23."/>}
          {page === "schedule3" && <FormExplorer fields={filteredSchedule3Fields} query={query} setQuery={setQuery} formTitle="Schedule 3 (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040s3--2025.pdf" formDescription="An extracted inventory of 2025 nonrefundable credits, refundable credits and other payments that feed Form 1040 lines 20 and 31."/>}
          {page === "schedulea" && <FormExplorer fields={filteredScheduleAFields} query={query} setQuery={setQuery} formTitle="Schedule A (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf" formDescription="An extracted inventory of 2025 itemized deductions, including medical expenses, SALT, mortgage interest, charitable gifts and casualty losses that feed Form 1040 line 12e."/>}
          {page === "schedulec" && <FormExplorer fields={filteredScheduleCFields} query={query} setQuery={setQuery} formTitle="Schedule C (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040sc--2025.pdf" formDescription="An extracted inventory of 2025 sole-proprietor business activity, income, expenses, cost of goods sold, vehicle information and net profit/loss feeding Schedule 1 line 3."/>}
          {page === "scheduled" && <FormExplorer fields={filteredScheduleDFields} query={query} setQuery={setQuery} formTitle="Schedule D (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040sd--2025.pdf" formDescription="An extracted inventory of 2025 short-term and long-term capital gains/losses, carryovers, worksheets and Form 1040 line 7a outputs."/>}
          {page === "schedulee" && <FormExplorer fields={filteredScheduleEFields} query={query} setQuery={setQuery} formTitle="Schedule E (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf" formDescription="An extracted inventory of rental real estate, royalties, partnerships, S corporations, estates, trusts and REMIC supplemental income feeding Schedule 1 line 5."/>}
          {page === "scheduleb" && <FormExplorer fields={filteredScheduleBFields} query={query} setQuery={setQuery} formTitle="Schedule B (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040sb--2025.pdf" formDescription="An extracted inventory of interest and ordinary dividends, payer entries and foreign account/trust disclosures feeding Form 1040 lines 2b and 3b."/>}
          {page === "schedule8812" && <FormExplorer fields={filteredSchedule8812Fields} query={query} setQuery={setQuery} formTitle="Schedule 8812 (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040s8--2025.pdf" formDescription="An extracted inventory of the child tax credit, credit for other dependents and additional child tax credit feeding Form 1040 lines 19 and 28."/>}
          {page === "schedulese" && <FormExplorer fields={filteredScheduleSEFields} query={query} setQuery={setQuery} formTitle="Schedule SE (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf" formDescription="An extracted inventory of net self-employment earnings, Social Security/Medicare tax and the deductible half of self-employment tax feeding Schedule 2 line 4 and Schedule 1 line 15."/>}
          {page === "schedulef" && <FormExplorer fields={filteredScheduleFFields} query={query} setQuery={setQuery} formTitle="Schedule F (Form 1040)" pdfUrl="https://www.irs.gov/pub/irs-prior/f1040sf--2025.pdf" formDescription="An extracted inventory of cash/accrual farm income, expenses, inventory and net farm profit/loss feeding Schedule 1 line 6 and Schedule SE."/>}
          {page === "graph" && <GraphExplorer graph={graph}/>}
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
          <Milestone done label="Schedule 1 field catalog" detail="73 extracted fields with Form 1040 line 8 and 10 mappings"/>
          <Milestone done label="Schedule 1-A field catalog" detail="52 extracted fields with Form 1040 line 13b mapping"/>
          <Milestone done label="Schedule 2 field catalog" detail="62 extracted additional-tax fields with Form 1040 line 17 and 23 mappings"/>
          <Milestone done label="Schedule 3 field catalog" detail="35 extracted credit and payment fields with Form 1040 line 20 and 31 mappings"/>
          <Milestone done label="Schedule A field catalog" detail="29 extracted itemized deduction fields with Form 1040 line 12e mapping"/>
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

function GraphExplorer({ graph }: { graph: GraphSnapshot }) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const labels = new Map(graph.nodes.map((node) => [node.id, node.label]));
  const dependencies = graph.edges.filter((edge) => edge.relationship === "CALCULATED_FROM");
  const form1040Count = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("form1040:")).length;
  const schedule1Count = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule1:")).length;
  const schedule1aCount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule1a:")).length;
  const schedule2Count = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule2:")).length;
  const schedule3Count = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule3:")).length;
  const scheduleACount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedulea:")).length;
  const scheduleCCount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedulec:")).length;
  const scheduleDCount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("scheduled:")).length;
  const scheduleECount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedulee:")).length;
  const scheduleBCount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("scheduleb:")).length;
  const schedule8812Count = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule8812:")).length;
  const scheduleSECount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedule-se:")).length;
  const scheduleFCount = graph.nodes.filter((node) => node.kind === "FormField" && node.id.startsWith("schedulef:")).length;
  const conceptCount = graph.nodes.filter((node) => node.kind === "TaxConcept").length;
  const conceptLinks = graph.edges.filter((edge) => edge.relationship === "REPORTED_ON");
  const crossFormMappings = graph.edges.filter((edge) => edge.relationship === "POPULATES_FIELD");
  const layout: Record<string, { x: number; y: number; w: number; h: number }> = {
    "source:irs:form1040:2025:v1": { x: 24, y: 45, w: 210, h: 48 },
    "source:irs:schedule1:2025:v1": { x: 24, y: 190, w: 210, h: 48 },
    "source:irs:schedule1a:2025:v1": { x: 24, y: 335, w: 210, h: 48 },
    "source:irs:schedule2:2025:v1": { x: 24, y: 480, w: 210, h: 48 },
    "source:irs:schedule3:2025:v1": { x: 24, y: 625, w: 210, h: 48 },
    "source:irs:schedule-a:2025:v1": { x: 24, y: 770, w: 210, h: 48 },
    "source:irs:schedule-c:2025:v1": { x: 24, y: 915, w: 210, h: 48 },
    "source:irs:schedule-d:2025:v1": { x: 24, y: 1060, w: 210, h: 48 },
    "source:irs:schedule-e:2025:v1": { x: 24, y: 1210, w: 210, h: 48 },
    "source:irs:schedule-b:2025:v1": { x: 24, y: 1360, w: 210, h: 48 },
    "source:irs:schedule-8812:2025:v1": { x: 24, y: 1510, w: 210, h: 48 },
    "source:irs:schedule-se:2025:v1": { x: 24, y: 1660, w: 210, h: 48 },
    "source:irs:schedule-f:2025:v1": { x: 24, y: 1960, w: 210, h: 48 },
    "schedule1:2025:line:10": { x: 330, y: 190, w: 210, h: 48 },
    "schedule1:2025:line:26": { x: 330, y: 330, w: 210, h: 48 },
    "schedule1a:2025:line:1": { x: 610, y: 58, w: 210, h: 48 },
    "schedule1a:2025:line:3": { x: 610, y: 118, w: 210, h: 48 },
    "schedule1a:2025:line:13": { x: 610, y: 178, w: 210, h: 48 },
    "schedule1a:2025:line:21": { x: 610, y: 238, w: 210, h: 48 },
    "schedule1a:2025:line:30": { x: 610, y: 298, w: 210, h: 48 },
    "schedule1a:2025:line:37": { x: 610, y: 358, w: 210, h: 48 },
    "schedule1a:2025:line:38": { x: 610, y: 418, w: 210, h: 48 },
    "schedule2:2025:line:3": { x: 610, y: 490, w: 210, h: 48 },
    "schedule2:2025:line:21": { x: 610, y: 550, w: 210, h: 48 },
    "schedule3:2025:line:8": { x: 610, y: 620, w: 210, h: 48 },
    "schedule3:2025:line:15": { x: 610, y: 680, w: 210, h: 48 },
    "schedulea:2025:line:2": { x: 610, y: 760, w: 210, h: 48 },
    "schedulea:2025:line:17": { x: 610, y: 820, w: 210, h: 48 },
    "schedulec:2025:line:31": { x: 610, y: 915, w: 210, h: 48 },
    "schedule1:2025:line:3": { x: 330, y: 915, w: 210, h: 48 },
    "scheduled:2025:line:22": { x: 610, y: 980, w: 210, h: 48 },
    "scheduled:2025:line:16": { x: 610, y: 1060, w: 210, h: 48 },
    "scheduled:2025:line:21": { x: 610, y: 1120, w: 210, h: 48 },
    "form1040:2025:line:8": { x: 950, y: 100, w: 220, h: 48 },
    "form1040:2025:line:10": { x: 950, y: 200, w: 220, h: 48 },
    "form1040:2025:line:11b": { x: 950, y: 300, w: 220, h: 48 },
    "form1040:2025:line:13b": { x: 950, y: 400, w: 220, h: 48 },
    "form1040:2025:line:17": { x: 950, y: 500, w: 220, h: 48 },
    "form1040:2025:line:23": { x: 950, y: 570, w: 220, h: 48 },
    "form1040:2025:line:20": { x: 950, y: 640, w: 220, h: 48 },
    "form1040:2025:line:31": { x: 950, y: 710, w: 220, h: 48 },
    "form1040:2025:line:12e": { x: 950, y: 780, w: 220, h: 48 },
    "form1040:2025:line:3a": { x: 950, y: 980, w: 220, h: 48 },
    "form1040:2025:line:7a": { x: 950, y: 1090, w: 220, h: 48 },
    "form1040:2025:line:2b": { x: 950, y: 1300, w: 220, h: 48 },
    "form1040:2025:line:3b": { x: 950, y: 1360, w: 220, h: 48 },
    "form1040:2025:line:11a": { x: 950, y: 1450, w: 220, h: 48 },
    "form1040:2025:line:19": { x: 950, y: 1510, w: 220, h: 48 },
    "form1040:2025:line:28": { x: 950, y: 1570, w: 220, h: 48 },
    "schedule-se:2025:line:12": { x: 610, y: 1660, w: 210, h: 48 },
    "schedule-se:2025:line:13": { x: 610, y: 1720, w: 210, h: 48 },
    "schedule2:2025:line:4": { x: 950, y: 1660, w: 220, h: 48 },
    "schedule1:2025:line:15": { x: 330, y: 1720, w: 210, h: 48 },
    "schedulef:2025:line:34": { x: 610, y: 1960, w: 210, h: 48 },
    "schedulef:2025:line:9": { x: 610, y: 2020, w: 210, h: 48 },
    "schedule1:2025:line:6": { x: 330, y: 1960, w: 210, h: 48 },
    "schedule-se:2025:line:1a": { x: 950, y: 1960, w: 220, h: 48 },
    "schedule-se:2025:line:15": { x: 330, y: 2020, w: 210, h: 48 },
    "schedulee:2025:line:41": { x: 610, y: 1210, w: 210, h: 48 },
    "schedule1:2025:line:5": { x: 330, y: 1210, w: 210, h: 48 },
    "scheduleb:2025:line:4": { x: 610, y: 1360, w: 210, h: 48 },
    "scheduleb:2025:line:6": { x: 610, y: 1420, w: 210, h: 48 },
    "schedule8812:2025:line:1": { x: 610, y: 1450, w: 210, h: 48 },
    "schedule8812:2025:line:14": { x: 610, y: 1510, w: 210, h: 48 },
    "schedule8812:2025:line:27": { x: 610, y: 1570, w: 210, h: 48 }
  };
  const visibleNodes = graph.nodes.filter((node) => Object.prototype.hasOwnProperty.call(layout, node.id));
  const visibleEdges = graph.edges.filter((edge) =>
    Object.prototype.hasOwnProperty.call(layout, edge.source) &&
    Object.prototype.hasOwnProperty.call(layout, edge.target)
  );
  const selectedNode = graph.nodes.find((node) => node.id === selectedNodeId);
  const shortLabel = (value: string) => value.length > 31 ? value.slice(0, 28) + "..." : value;
  const nodeColor = (id: string) => id.startsWith("source:") ? "#e5f3ef" : id.startsWith("schedule1a:") ? "#f1ebfb" : id.startsWith("schedule2:") ? "#e5f3f5" : id.startsWith("schedule3:") ? "#edf4e8" : id.startsWith("schedulea:") ? "#e9edf6" : id.startsWith("schedulec:") ? "#f8eaea" : id.startsWith("scheduled:") ? "#f2eafa" : id.startsWith("schedulee:") ? "#e6f2f2" : id.startsWith("scheduleb:") ? "#fff6e6" : id.startsWith("schedule8812:") ? "#e8f2e9" : id.startsWith("schedule-se:") ? "#e9edf5" : id.startsWith("schedulef:") ? "#f1e9df" : id.startsWith("schedule1:") ? "#fff2df" : "#eaf0fb";
  const nodeStroke = (id: string) => id.startsWith("source:") ? "#398d7c" : id.startsWith("schedule1a:") ? "#9474bd" : id.startsWith("schedule2:") ? "#398c9a" : id.startsWith("schedule3:") ? "#789a59" : id.startsWith("schedulea:") ? "#6678a5" : id.startsWith("schedulec:") ? "#bf7777" : id.startsWith("scheduled:") ? "#8f6ba8" : id.startsWith("schedulee:") ? "#568d8c" : id.startsWith("scheduleb:") ? "#b58a44" : id.startsWith("schedule8812:") ? "#6f9c72" : id.startsWith("schedule-se:") ? "#6c7d9f" : id.startsWith("schedulef:") ? "#a47c50" : id.startsWith("schedule1:") ? "#bf8b3d" : "#6c83b5";
  return <>
    <PageHeader eyebrow="TAX ONTOLOGY & RELATIONSHIPS" title="Knowledge graph explorer" description="Trace IRS source documents through form fields, calculations and cross-form destinations."/>
    <div className="notice-bar"><ShieldCheck size={17}/><span>All displayed relationships are extracted candidates, not reviewed tax rules. They remain excluded from default execution traversal.</span></div>
    <div className="graph-toolbar"><div className="graph-filters"><span className="filter-chip">Tax year <strong>2025</strong></span><span className="filter-chip">Form 1040 <strong>{form1040Count} fields</strong></span><span className="filter-chip">Schedule 1 <strong>{schedule1Count} fields</strong></span><span className="filter-chip">Schedule 1-A <strong>{schedule1aCount} fields</strong></span><span className="filter-chip">Schedule 2 <strong>{schedule2Count} fields</strong></span><span className="filter-chip">Schedule 3 <strong>{schedule3Count} fields</strong></span><span className="filter-chip">Schedule A <strong>{scheduleACount} fields</strong></span><span className="filter-chip">Schedule C <strong>{scheduleCCount} fields</strong></span><span className="filter-chip">Schedule D <strong>{scheduleDCount} fields</strong></span><span className="filter-chip">Schedule E <strong>{scheduleECount} fields</strong></span><span className="filter-chip">Schedule B <strong>{scheduleBCount} fields</strong></span><span className="filter-chip">Schedule 8812 <strong>{schedule8812Count} fields</strong></span><span className="filter-chip">Schedule SE <strong>{scheduleSECount} fields</strong></span><span className="filter-chip">Schedule F <strong>{scheduleFCount} fields</strong></span><span className="filter-chip">Ontology <strong>{conceptCount} concepts</strong></span></div><span className="result-count">{graph.nodes.length} nodes · {graph.edges.length} relationships</span></div>
    <div className="graph-stage"><div className="graph-grid-bg"/>
      <svg className="taxgram-graph-svg" viewBox="0 0 1200 2130" role="img" aria-label="Source-to-form lineage graph for Form 1040, Schedule 1, Schedule 1-A, Schedule 2, Schedule 3, Schedule A, Schedule C, Schedule D, Schedule E, Schedule B, Schedule 8812, Schedule SE and Schedule F">
        <defs><marker id="taxgram-arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#8b98aa"/></marker></defs>
        {visibleEdges.map((edge) => {
          const source = layout[edge.source];
          const target = layout[edge.target];
          const forward = source.x < target.x;
          const x1 = forward ? source.x + source.w : source.x;
          const x2 = forward ? target.x : target.x + target.w;
          const y1 = source.y + source.h / 2;
          const y2 = target.y + target.h / 2;
          const stroke = edge.relationship === "POPULATES_FIELD" ? "#278b79" : edge.relationship === "INPUTS_FROM" ? "#9272bd" : "#9aa6b5";
          return <line key={edge.id} x1={x1} y1={y1} x2={x2} y2={y2} stroke={stroke} strokeWidth={edge.relationship === "POPULATES_FIELD" ? 2.6 : 1.35} strokeDasharray={edge.relationship === "DEFINES_FIELD" ? "4 4" : undefined} markerEnd="url(#taxgram-arrow)" opacity=".82"><title>{edge.relationship}: {labels.get(edge.source)} → {labels.get(edge.target)}</title></line>;
        })}
        {visibleNodes.map((node) => {
          const point = layout[node.id];
          const selected = selectedNodeId === node.id;
          return <g key={node.id} role="button" tabIndex={0} aria-label={"Inspect " + node.label} onClick={() => setSelectedNodeId(node.id)} onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") setSelectedNodeId(node.id); }} style={{ cursor: "pointer" }}>
            <rect x={point.x} y={point.y} width={point.w} height={point.h} rx="8" fill={nodeColor(node.id)} stroke={selected ? "#263b5c" : nodeStroke(node.id)} strokeWidth={selected ? 2.8 : 1.35}/>
            <text x={point.x + 11} y={point.y + 18} fill="#34445b" fontSize="10" fontWeight="700">{shortLabel(node.label)}</text>
            <text x={point.x + 11} y={point.y + 34} fill="#7d8999" fontSize="8">{node.id.startsWith("source:") ? "IRS SOURCE · EXTRACTED" : "FORM FIELD · TAX YEAR 2025"}</text>
          </g>;
        })}
      </svg>
      <div className="graph-legend"><span><i className="dot source"/> IRS sources</span><span><i className="dot field"/> Form 1040</span><span><i className="dot" style={{background:"#bf8b3d"}}/> Schedule 1</span><span><i className="dot" style={{background:"#9474bd"}}/> Schedule 1-A</span><span><i className="dot" style={{background:"#398c9a"}}/> Schedule 2</span><span><i className="dot" style={{background:"#789a59"}}/> Schedule 3</span><span><i className="dot" style={{background:"#6678a5"}}/> Schedule A</span><span><i className="dot" style={{background:"#bf7777"}}/> Schedule C</span><span><i className="dot" style={{background:"#8f6ba8"}}/> Schedule D</span><span><i className="dot" style={{background:"#568d8c"}}/> Schedule E</span><span><i className="dot" style={{background:"#b58a44"}}/> Schedule B</span><span><i className="dot" style={{background:"#6f9c72"}}/> Schedule 8812</span><span><i className="dot" style={{background:"#6c7d9f"}}/> Schedule SE</span><span><i className="dot" style={{background:"#a47c50"}}/> Schedule F</span><span><i className="dot" style={{background:"#278b79"}}/> Output mapping</span></div>
    </div>
    {selectedNode && <div className="panel graph-selection-panel"><div className="panel-heading"><div><div className="eyebrow">SELECTED GRAPH NODE</div><h2>{selectedNode.label}</h2></div><button className="text-button" onClick={() => setSelectedNodeId(null)}>Clear selection</button></div><div className="graph-selection-meta"><span>Kind: {selectedNode.kind}</span><span>Tax year: {selectedNode.tax_year ?? "Not specified"}</span><span>Source IDs: {selectedNode.source_ids.join(", ") || "None"}</span></div><div className="graph-selection-meta"><span>Node ID: <code>{selectedNode.id}</code></span></div></div>}
    <div className="panel graph-data-panel"><div className="panel-heading"><div><div className="eyebrow">SCHEDULE-TO-FORM LINEAGE</div><h2>Output mappings</h2></div><span className="status-pill candidate">NOT REVIEWED</span></div>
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
