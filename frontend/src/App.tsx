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
  const [search, setSearch] = useState("");
  const [kindFilter, setKindFilter] = useState("all");
  const [relationshipFilter, setRelationshipFilter] = useState("all");
  const [showAll, setShowAll] = useState(false);
  const labels = useMemo(() => new Map(graph.nodes.map((node) => [node.id, node.label])), [graph.nodes]);
  const selectedNode = graph.nodes.find((node) => node.id === selectedNodeId) ?? null;
  const filteredNodes = useMemo(() => graph.nodes.filter((node) => {
    const matchesKind = kindFilter === "all" || node.kind === kindFilter;
    const haystack = (node.label + " " + node.id + " " + node.kind + " " + node.source_ids.join(" ")).toLowerCase();
    return matchesKind && (!search || haystack.includes(search.toLowerCase()));
  }), [graph.nodes, kindFilter, search]);
  const filteredIds = useMemo(() => new Set(filteredNodes.map((node) => node.id)), [filteredNodes]);
  const filteredEdges = useMemo(() => graph.edges.filter((edge) =>
    filteredIds.has(edge.source) && filteredIds.has(edge.target) &&
    (relationshipFilter === "all" || edge.relationship === relationshipFilter)
  ), [graph.edges, filteredIds, relationshipFilter]);
  const concepts = graph.nodes.filter((node) => node.kind === "TaxConcept");
  const sources = graph.nodes.filter((node) => node.kind === "IRS_Source");
  const fields = graph.nodes.filter((node) => node.kind === "FormField");
  const adjacentConceptIds = new Set<string>();
  for (const edge of graph.edges) {
    if (concepts.some((concept) => concept.id === edge.source || concept.id === edge.target)) {
      adjacentConceptIds.add(edge.source);
      adjacentConceptIds.add(edge.target);
    }
  }
  const conceptSourceIds = new Set(concepts.flatMap((concept) => concept.source_ids));
  const focusNodes = showAll
    ? filteredNodes.slice(0, 240)
    : filteredNodes.filter((node) => node.kind === "TaxConcept" || adjacentConceptIds.has(node.id) || (node.kind === "IRS_Source" && node.source_ids.some((id) => conceptSourceIds.has(id))));
  const focusIds = new Set(focusNodes.map((node) => node.id));
  const focusEdges = graph.edges.filter((edge) =>
    focusIds.has(edge.source) && focusIds.has(edge.target) &&
    (relationshipFilter === "all" || edge.relationship === relationshipFilter)
  ).slice(0, 420);
  const lanes = [
    { kind: "IRS_Source", title: "IRS authority & source", x: 28, color: "#7fc7b4" },
    { kind: "TaxConcept", title: "Canonical tax concepts", x: 390, color: "#b39af4" },
    { kind: "FormField", title: "Forms, schedules & outputs", x: 752, color: "#8db5ef" }
  ];
  const nodePositions = new Map<string, { x: number; y: number; w: number; h: number; color: string }>();
  for (const lane of lanes) {
    const laneNodes = focusNodes.filter((node) => node.kind === lane.kind);
    laneNodes.forEach((node, index) => nodePositions.set(node.id, {
      x: lane.x, y: 52 + index * 76, w: 300, h: 54, color: lane.color
    }));
  }
  const canvasHeight = Math.max(720, ...lanes.map((lane) => focusNodes.filter((node) => node.kind === lane.kind).length * 76 + 100));
  const inbound = selectedNode ? graph.edges.filter((edge) => edge.target === selectedNode.id) : [];
  const outbound = selectedNode ? graph.edges.filter((edge) => edge.source === selectedNode.id) : [];
  const kindCounts = [...new Set(graph.nodes.map((node) => node.kind))].sort();
  const relationshipCounts = [...new Set(graph.edges.map((edge) => edge.relationship))].sort();
  const short = (value: string) => value.length > 42 ? value.slice(0, 39) + "…" : value;
  return <>
    <PageHeader eyebrow="TAX ONTOLOGY · LIVE GRAPH SNAPSHOT" title="Tax intelligence graph studio" description="Explore the actual tax graph as connected authority, concepts, form fields and year-specific relationships—not a hand-picked diagram."/>
    <div className="notice-bar"><ShieldCheck size={17}/><span>Graph records are candidate assertions unless individually reviewed. Candidate relationships are visible for inspection but are not eligible for default tax execution.</span></div>
    <section className="metrics-grid" aria-label="Graph inventory">
      <Metric icon={Network} label="Graph nodes" value={graph.nodes.length.toLocaleString()} note="Live API snapshot"/>
      <Metric icon={GitBranch} label="Relationships" value={graph.edges.length.toLocaleString()} note="Typed graph edges"/>
      <Metric icon={Sparkles} label="Tax concepts" value={concepts.length.toLocaleString()} note="Canonical concept candidates"/>
      <Metric icon={FileText} label="Form fields" value={fields.length.toLocaleString()} note="Year-specific field records"/>
    </section>
    <div className="panel" style={{padding:18,marginBottom:16}}>
      <div className="panel-heading"><div><div className="eyebrow">GRAPH EXPLORATION CONTROLS</div><h2>Find and inspect any graph object</h2></div><span className="status-pill candidate">CANDIDATE GRAPH</span></div>
      <div style={{display:"grid",gridTemplateColumns:"minmax(220px,2fr) minmax(150px,1fr) minmax(180px,1fr) auto",gap:10,alignItems:"center"}}>
        <div className="search-field"><Search size={16}/><input aria-label="Search graph nodes" placeholder="Search concept, field, source or node ID…" value={search} onChange={(event)=>setSearch(event.target.value)}/></div>
        <select aria-label="Filter graph node type" value={kindFilter} onChange={(event)=>setKindFilter(event.target.value)}><option value="all">All object types</option>{kindCounts.map((kind)=><option key={kind} value={kind}>{kind}</option>)}</select>
        <select aria-label="Filter graph relationship" value={relationshipFilter} onChange={(event)=>setRelationshipFilter(event.target.value)}><option value="all">All relationships</option>{relationshipCounts.map((name)=><option key={name} value={name}>{name}</option>)}</select>
        <button className="text-button" onClick={()=>setShowAll((value)=>!value)}>{showAll ? "Concept neighborhood" : "Expand graph view"}</button>
      </div>
      <div className="graph-selection-meta" style={{marginTop:12}}><span>{filteredNodes.length.toLocaleString()} matching objects</span><span>{filteredEdges.length.toLocaleString()} matching relationships</span><span>{sources.length} sources</span><span>{concepts.length} concepts</span><span>{fields.length} form fields</span></div>
    </div>
    <div className="panel" style={{padding:16,marginBottom:16}}>
      <div className="panel-heading"><div><div className="eyebrow">ONTOLOGY RELATIONSHIP MAP</div><h2>Authority → concept → tax form</h2></div><span className="result-count">{focusNodes.length} visible objects · {focusEdges.length} visible edges</span></div>
      <div className="graph-legend" style={{position:"static",marginBottom:12,boxShadow:"none"}}>{lanes.map((lane)=><span key={lane.kind}><i className="dot" style={{background:lane.color}}/>{lane.title}</span>)}</div>
      <div className="graph-stage" style={{height:Math.min(1600,Math.max(720,canvasHeight)),minHeight:620,overflow:"auto",background:"#f8fafc"}}>
        <svg className="taxgram-graph-svg" viewBox={"0 0 1080 " + canvasHeight} role="img" aria-label="Interactive tax ontology graph showing source, concept and form field nodes" style={{minWidth:900,width:"100%",height:canvasHeight}}>
          <defs><marker id="taxgram-studio-arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#8795a8"/></marker></defs>
          {lanes.map((lane)=><g key={lane.kind}><text x={lane.x} y="28" fill="#526174" fontSize="13" fontWeight="700">{lane.title}</text><line x1={lane.x} y1="36" x2={lane.x+300} y2="36" stroke={lane.color} strokeWidth="3"/></g>)}
          {focusEdges.map((edge)=>{
            const source=nodePositions.get(edge.source); const target=nodePositions.get(edge.target);
            if(!source||!target)return null;
            const selected=selectedNodeId===edge.source||selectedNodeId===edge.target;
            return <g key={edge.id}><path d={"M " + (source.x+source.w) + " " + (source.y+source.h/2) + " C " + (source.x+source.w+38) + " " + (source.y+source.h/2) + ", " + (target.x-38) + " " + (target.y+target.h/2) + ", " + target.x + " " + (target.y+target.h/2)} fill="none" stroke={selected?"#d97706":"#9aa8b8"} strokeWidth={selected?2.6:1.15} opacity={selected?1:.48} markerEnd="url(#taxgram-studio-arrow)"><title>{edge.relationship + ": " + labels.get(edge.source) + " → " + labels.get(edge.target) + " · " + edge.verification_status}</title></path></g>;
          })}
          {focusNodes.map((node)=>{
            const point=nodePositions.get(node.id); if(!point)return null;
            const selected=selectedNodeId===node.id;
            return <g key={node.id} role="button" tabIndex={0} aria-label={"Inspect " + node.label} onClick={()=>setSelectedNodeId(node.id)} onKeyDown={(event)=>{if(event.key==="Enter"||event.key===" ")setSelectedNodeId(node.id);}} style={{cursor:"pointer"}}>
              <rect x={point.x} y={point.y} width={point.w} height={point.h} rx="9" fill={selected?"#fff7ed":"#ffffff"} stroke={selected?"#d97706":point.color} strokeWidth={selected?3:1.7}/>
              <text x={point.x+12} y={point.y+21} fill="#243449" fontSize="11" fontWeight="700">{short(node.label)}</text>
              <text x={point.x+12} y={point.y+39} fill="#758397" fontSize="9">{node.kind + " · " + (node.tax_year ?? "year-neutral") + " · " + node.source_ids.length + " sources"}</text>
            </g>;
          })}
        </svg>
      </div>
      <div className="footnote"><Network size={14}/> Select any node to inspect its full identity, properties, provenance and connected relationships. Use search and object filters to focus the graph. “Expand graph view” displays a broader graph slice (up to 240 objects).</div>
    </div>
    {selectedNode && <div className="panel graph-selection-panel" style={{padding:18,marginBottom:16}}>
      <div className="panel-heading"><div><div className="eyebrow">OBJECT INSPECTOR</div><h2>{selectedNode.label}</h2></div><button className="text-button" onClick={()=>setSelectedNodeId(null)}>Clear selection</button></div>
      <div className="graph-selection-meta"><span>Type: {selectedNode.kind}</span><span>Tax year: {selectedNode.tax_year ?? "Not specified"}</span><span>Source IDs: {selectedNode.source_ids.join(", ") || "None recorded"}</span></div>
      <div style={{marginTop:12}}><strong>Canonical identifier</strong><p><code>{selectedNode.id}</code></p></div>
      <div style={{marginTop:12}}><strong>Object properties</strong><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere",background:"#f5f7fa",padding:12,borderRadius:8,fontSize:12}}>{JSON.stringify(selectedNode.attributes,null,2)}</pre></div>
      <div className="graph-selection-meta"><span>{inbound.length} inbound relationships</span><span>{outbound.length} outbound relationships</span></div>
      <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(280px,1fr))",gap:12,marginTop:12}}>
        <div><strong>Connected from</strong>{inbound.slice(0,30).map((edge)=><div className="graph-edge-row" key={edge.id}><span>{labels.get(edge.source)??edge.source}</span><small>{edge.relationship}</small><span className="status-pill candidate">{edge.verification_status}</span></div>)}</div>
        <div><strong>Connected to</strong>{outbound.slice(0,30).map((edge)=><div className="graph-edge-row" key={edge.id}><span>{labels.get(edge.target)??edge.target}</span><small>{edge.relationship}</small><span className="status-pill candidate">{edge.verification_status}</span></div>)}</div>
      </div>
    </div>}
    <div className="panel graph-data-panel" style={{padding:18}}>
      <div className="panel-heading"><div><div className="eyebrow">GRAPH OBJECT CATALOGUE</div><h2>Search results and relationship inventory</h2></div><span className="result-count">Showing {filteredNodes.slice(0,100).length} of {filteredNodes.length}</span></div>
      <div className="table-panel"><table><thead><tr><th>OBJECT</th><th>TYPE</th><th>TAX YEAR</th><th>SOURCES</th><th>CONNECTED EDGES</th></tr></thead><tbody>{filteredNodes.slice(0,100).map((node)=><tr key={node.id}><td><button className="text-button" onClick={()=>setSelectedNodeId(node.id)}>{node.label}</button><small className="mono" style={{display:"block"}}>{node.id}</small></td><td>{node.kind}</td><td>{node.tax_year??"—"}</td><td>{node.source_ids.length}</td><td>{graph.edges.filter((edge)=>edge.source===node.id||edge.target===node.id).length}</td></tr>)}</tbody></table></div>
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
