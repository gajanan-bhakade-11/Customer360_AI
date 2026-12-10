import { useEffect, useState } from "react";
import { Activity, Users, TrendingDown, DollarSign, Search, RefreshCw, Sparkles, AlertTriangle, ArrowRight, Layers } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell, PieChart, Pie } from "recharts";
import { ApiError, getAccount, getSummary, getCustomers, getMetrics, getInsights, getSegments, getBilling, getRecommendations, login, logout, predict, predictSegment, predictValue, type Account, type Insight, type Summary, type Customer, type BillingResponse, type SegmentProfile, type RecommendationResponse } from "./api";

type Page = "overview" | "customers" | "churn" | "insights" | "segments";

export default function App() {
  const [page, setPage] = useState<Page>("overview");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [metrics, setMetrics] = useState<Record<string, unknown>>({});
  const [selected, setSelected] = useState<Customer | null>(null);
  const [prediction, setPrediction] = useState<any>(null);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [account, setAccount] = useState<Account | null>(null);
  const [showAccountInfo, setShowAccountInfo] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [authPending, setAuthPending] = useState(false);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [insightSource, setInsightSource] = useState("");
  const [insightLoading, setInsightLoading] = useState(false);
  const [insightError, setInsightError] = useState("");
  const [segments, setSegments] = useState<SegmentProfile[]>([]);
  const [segmentSource, setSegmentSource] = useState("");
  const [billing, setBilling] = useState<BillingResponse | null>(null);
  const [recommendations, setRecommendations] = useState<RecommendationResponse | null>(null);
  const [recommendationLoading, setRecommendationLoading] = useState(false);
  const [recommendationError, setRecommendationError] = useState("");

  const pageContent: Record<Page, { eyebrow: string; title: string; description: string }> = {
    overview: {
      eyebrow: "CUSTOMER INTELLIGENCE / OVERVIEW",
      title: "Customer overview",
      description: "Understand customer health, behavior, and retention signals.",
    },
    customers: {
      eyebrow: "CUSTOMER INTELLIGENCE / CUSTOMERS",
      title: "Customers",
      description: "Browse the supplied Telco customer records.",
    },
    churn: {
      eyebrow: "CUSTOMER INTELLIGENCE / CHURN",
      title: "Churn intelligence",
      description: "Review observed churn and inspect model estimates for individual records.",
    },
    insights: {
      eyebrow: "CUSTOMER INTELLIGENCE / INSIGHTS",
      title: "Customer insights",
      description: "Explore descriptive patterns calculated from the loaded customer records.",
    },
    segments: {
      eyebrow: "CUSTOMER INTELLIGENCE / SEGMENTS",
      title: "Customer segments",
      description: "Explore K-Means groups ranked by historical Telco charges.",
    },
  };

  async function load() {
    setLoading(true); setError("");
    try {
      const [s, c, m] = await Promise.all([getSummary(), getCustomers(), getMetrics()]);
      setSummary(s); setCustomers(c); setMetrics(m);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        setAccount(null);
        setShowAccountInfo(true);
      } else {
        setError(e instanceof Error ? e.message : "Could not load dashboard");
      }
    }
    finally { setLoading(false); }
  }
  useEffect(() => {
    void getAccount().then(async user => {
      setAccount(user);
      await load();
    }).catch(e => {
      setAccount(null);
      setLoading(false);
      if (e instanceof ApiError && e.status === 401) {
        setShowAccountInfo(true);
      } else {
        setError(e instanceof Error ? e.message : "Could not verify sign-in");
      }
    });
  }, []);

  useEffect(() => {
    if (page !== "insights" || !account) return;
    setInsightLoading(true);
    setInsightError("");
    void Promise.all([getInsights(), getBilling()]).then(([result, billingResult]) => {
      setInsights(result.insights);
      setInsightSource(result.source);
      setBilling(billingResult);
    }).catch(e => {
      if (e instanceof ApiError && e.status === 401) {
        setAccount(null);
        setShowAccountInfo(true);
      } else {
        setInsightError(e instanceof Error ? e.message : "Could not load insights");
      }
    }).finally(() => setInsightLoading(false));
  }, [page, account]);

  useEffect(() => {
    if (page !== "segments" || !account) return;
    void getSegments().then(result => {
      setSegments(result.segments);
      setSegmentSource(result.source);
    }).catch(e => {
      setError(e instanceof Error ? e.message : "Could not load segments");
    });
  }, [page, account]);

  async function handleLogin(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthError("");
    setAuthPending(true);
    try {
      const user = await login(email, password);
      setAccount(user);
      setPassword("");
      setShowAccountInfo(false);
      await load();
    } catch (e) {
      setAuthError(e instanceof Error ? e.message : "Sign-in failed");
    } finally {
      setAuthPending(false);
    }
  }

  async function handleLogout() {
    setAuthPending(true);
    setAuthError("");
    try {
      await logout();
      setAccount(null);
      setShowAccountInfo(true);
      setSelected(null);
      setPrediction(null);
    } catch (e) {
      setAuthError(e instanceof Error ? e.message : "Sign-out failed");
    } finally {
      setAuthPending(false);
    }
  }

  async function runPrediction(customer: Customer) {
    setSelected(customer); setPrediction(null);
    try {
      const [churn, segment, value] = await Promise.all([
        predict(customer), predictSegment(customer), predictValue(customer),
      ]);
      setPrediction({ ...churn, segment, value });
    }
    catch (e) { setError(e instanceof Error ? e.message : "Prediction failed"); }
  }

  async function runRecommendations() {
    setRecommendationLoading(true);
    setRecommendationError("");
    setRecommendations(null);
    try {
      setRecommendations(await getRecommendations());
    } catch (e) {
      setRecommendationError(e instanceof Error ? e.message : "Could not generate recommendations");
    } finally {
      setRecommendationLoading(false);
    }
  }

  const filtered = customers.filter(c => c.customer_id.toLowerCase().includes(query.toLowerCase()));
  const pct = summary ? (summary.churn_rate * 100).toFixed(1) : "—";
  const metric = (key: string) => typeof metrics[key] === "number" ? Number(metrics[key]).toFixed(3) : "—";
  const retentionData = summary ? [
    { name: "Active", value: Math.max(0, summary.total_customers - summary.churned_customers) },
    { name: "Churned", value: summary.churned_customers },
  ] : [];

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">C</span><div><b>Customer360</b><small>INTELLIGENCE CLOUD</small></div></div>
      <div className="nav-label">WORKSPACE</div>
      <button className={`nav-item${page === "overview" ? " active" : ""}`} aria-current={page === "overview" ? "page" : undefined} onClick={() => setPage("overview")}><Activity size={18}/> Overview</button>
      <button className={`nav-item${page === "customers" ? " active" : ""}`} aria-current={page === "customers" ? "page" : undefined} onClick={() => setPage("customers")}><Users size={18}/> Customers</button>
      <button className={`nav-item${page === "churn" ? " active" : ""}`} aria-current={page === "churn" ? "page" : undefined} onClick={() => setPage("churn")}><TrendingDown size={18}/> Churn intelligence</button>
      <button className={`nav-item${page === "insights" ? " active" : ""}`} aria-current={page === "insights" ? "page" : undefined} onClick={() => setPage("insights")}><Sparkles size={18}/> Insights</button>
      <button className={`nav-item${page === "segments" ? " active" : ""}`} aria-current={page === "segments" ? "page" : undefined} onClick={() => setPage("segments")}><Layers size={18}/> Segments</button>
      <button className="profile" onClick={() => {setAuthError("");setShowAccountInfo(true)}} aria-label="Account and sign-in"><div className="avatar">C</div><div><b>{account?.email ?? "Sign in"}</b><small>{account ? "Signed in" : "Account access"}</small></div></button>
    </aside>
    <main className="main">
      <header className="topbar"><div><span className="eyebrow">{pageContent[page].eyebrow}</span><h1>{pageContent[page].title}</h1><p>{pageContent[page].description}</p></div>{account && <button className="refresh" onClick={() => void load()}><RefreshCw size={16}/> Refresh data</button>}</header>
      {error && <div className="error"><AlertTriangle size={18}/>{error}</div>}
      {account && <div className="notice"><AlertTriangle size={17}/><span><b>Provided dataset:</b> dashboard results use the supplied Telco customer records. Validate model output before any operational use.</span></div>}
      {loading ? <div className="loading">Loading customer intelligence…</div> : !account ? <section className="panel sign-in-required"><h2>Sign in required</h2><p>An administrator must create your account before you can view customer records.</p><button className="refresh" onClick={() => setShowAccountInfo(true)}>Sign in</button></section> : <>
        {page === "overview" && <section className="dashboard-hero">
          <div className="hero-copy"><span>RETENTION OVERVIEW</span><h2>See the signals shaping customer churn.</h2><p>A clear snapshot of your supplied Telco customer records and model evaluation.</p></div>
          <div className="hero-highlight"><span>OBSERVED CHURN RATE</span><strong>{pct}%</strong><small>{summary?.churned_customers.toLocaleString() ?? "—"} of {summary?.total_customers.toLocaleString() ?? "—"} customers</small><button onClick={() => setPage("churn")}>Explore churn <ArrowRight size={15}/></button></div>
        </section>}
        {page === "overview" && <section className="kpis">
          <Kpi icon={<Users/>} label="Total customers" value={summary?.total_customers.toLocaleString() ?? "—"} foot="Customers in supplied dataset"/>
          <Kpi icon={<TrendingDown/>} label="Churned customers" value={summary?.churned_customers.toLocaleString() ?? "—"} foot={`${pct}% observed churn`}/>
          <Kpi icon={<DollarSign/>} label="Avg. monthly charge" value={`$${summary?.average_monthly_charges.toFixed(0) ?? "—"}`} foot="Provided dataset"/>
          <Kpi icon={<Activity/>} label="Model ROC-AUC" value={metric("roc_auc")} foot="Held-out evaluation"/>
        </section>}
        {page === "overview" && <section className="grid analytics-grid">
          <div className="panel chart-panel retention-panel"><div className="panel-head"><div><h2>Retention snapshot</h2><p>Active vs. churned customer records</p></div><span className="tag">COHORT</span></div>
            <div className="retention-content">
              <div className="donut-wrap"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={retentionData} dataKey="value" nameKey="name" innerRadius={57} outerRadius={78} paddingAngle={3} stroke="none"><Cell fill="#19a987"/><Cell fill="#ef806e"/></Pie><Tooltip/></PieChart></ResponsiveContainer><div className="donut-center"><strong>{pct}%</strong><span>churn</span></div></div>
              <div className="retention-legend"><div><span className="legend-label"><i className="legend-dot active"/>Active</span><strong>{summary ? (summary.total_customers - summary.churned_customers).toLocaleString() : "—"}</strong></div><div><span className="legend-label"><i className="legend-dot churned"/>Churned</span><strong>{summary?.churned_customers.toLocaleString() ?? "—"}</strong></div></div>
            </div>
          </div>
          <div className="panel chart-panel contract-panel"><div className="panel-head"><div><h2>Contract mix</h2><p>Customer distribution by contract</p></div><span className="tag">CUSTOMERS</span></div>
            <div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={summary?.contract_distribution ?? []} layout="vertical" margin={{left: 2, right: 14}}><CartesianGrid strokeDasharray="3 3" horizontal={false}/><XAxis type="number" axisLine={false} tickLine={false}/><YAxis type="category" dataKey="name" width={112} axisLine={false} tickLine={false}/><Tooltip/><Bar dataKey="count" fill="#6875dc" radius={[0,7,7,0]} barSize={24}/></BarChart></ResponsiveContainer></div>
          </div>
          <div className="panel metrics-panel"><div className="panel-head"><div><h2>Model performance</h2><p>Held-out evaluation metrics</p></div><span className="tag purple">ML MODEL</span></div>
            <div className="model-score"><strong>{metric("roc_auc")}</strong><span>ROC-AUC</span><small>Discrimination on holdout data</small></div>
            <div className="metric-list"><ScoreMetric label="Accuracy" value={metrics.accuracy}/><ScoreMetric label="Precision" value={metrics.precision}/><ScoreMetric label="Recall" value={metrics.recall}/><ScoreMetric label="F1 score" value={metrics.f1}/></div>
            <small className="muted">{String(metrics.evaluation_note ?? "Train models to generate evaluation metrics.")}</small>
          </div>
        </section>}
        {page === "churn" && <section className="panel metrics-panel"><div className="panel-head"><div><h2>Model evaluation</h2><p>Validation on a held-out portion of the supplied dataset</p></div><span className="tag purple">ML MODEL</span></div>
          <div className="metric-list"><Metric label="Observed churn rate" value={`${pct}%`}/><Metric label="Accuracy" value={metric("accuracy")}/><Metric label="Precision" value={metric("precision")}/><Metric label="Recall" value={metric("recall")}/><Metric label="ROC-AUC" value={metric("roc_auc")}/><Metric label="PR-AUC" value={metric("pr_auc")}/></div>
          <small className="muted">{String(metrics.evaluation_note ?? "Train models to generate evaluation metrics.")}</small>
        </section>}
        {page === "insights" && <section className="insights-section">
          <div className="panel-head insights-header"><div><h2>Dataset insights</h2><p>Churn comparisons across contract, payment, and tenure groups.</p></div><span className="tag">DATA-DRIVEN</span></div>
          {insightError && <div className="error" role="alert">{insightError}</div>}
          {insightLoading ? <div className="loading">Calculating customer insights…</div> : insights.length ? <div className="insights-grid">
            {insights.map((insight, index) => <article className="panel insight-card" key={`${index}-${insight.title}`}>
              <span className="insight-number">INSIGHT {index + 1}</span>
              <h2>{insight.title}</h2>
              <p>{insight.detail}</p>
            </article>)}
          </div> : !insightError && <div className="panel empty-insights">No customer records are available to analyze.</div>}
          {insightSource && <p className="muted insight-source">{insightSource}</p>}
          {billing && <div className="billing-section">
            <div className="panel-head"><div><h2>Subscription billing patterns</h2><p>Charge and churn comparisons by contract and payment group.</p></div><span className="tag">TELCO BILLING</span></div>
            <div className="billing-grid">
              {[["Contract", billing.contract_groups], ["Payment method", billing.payment_groups]].map(([title, groups]) =>
                <div className="panel billing-card" key={String(title)}><h2>{String(title)}</h2>
                  {(groups as BillingResponse["contract_groups"]).map(group => <div className="billing-row" key={group.name}>
                    <span>{group.name}</span><b>${group.average_monthly_charges.toFixed(2)} / mo</b>
                    <small>{group.customer_count.toLocaleString()} customers · {(group.observed_churn_rate * 100).toFixed(1)}% observed churn</small>
                  </div>)}
                </div>
              )}
            </div>
            <p className="muted">{billing.source}</p>
          </div>}
          <div className="panel recommendations-panel">
            <div className="panel-head"><div><h2>AI business recommendations</h2><p>Generate practical retention ideas from aggregate metrics with local Ollama.</p></div>
              <button className="refresh" onClick={() => void runRecommendations()} disabled={recommendationLoading}>{recommendationLoading ? "Generating…" : "Generate recommendations"}</button>
            </div>
            {recommendationError && <div className="error" role="alert">{recommendationError}</div>}
            {recommendations && <><p className="recommendation-text">{recommendations.recommendations}</p><small className="muted">{recommendations.provider} · {recommendations.source}</small></>}
          </div>
        </section>}
        {page === "segments" && <section className="segments-section">
          <div className="insights-grid">
            {segments.map(segment => <article className="panel segment-card" key={segment.segment_id}>
              <span className="insight-number">SEGMENT {segment.segment_id + 1}</span>
              <h2>{segment.segment_label}</h2>
              <p>{segment.customer_count.toLocaleString()} customers · {segment.average_tenure_months.toFixed(1)} months average tenure</p>
              <div className="segment-metrics"><Metric label="Avg. monthly charge" value={`$${segment.average_monthly_charges.toFixed(2)}`}/><Metric label="Avg. historical charges" value={`$${segment.average_historical_charges.toFixed(2)}`}/><Metric label="Observed churn" value={`${(segment.observed_churn_rate * 100).toFixed(1)}%`}/></div>
            </article>)}
          </div>
          {segmentSource && <p className="muted insight-source">{segmentSource}</p>}
        </section>}
        {(page === "customers" || page === "churn") && <section className="panel table-panel">
          <div className="panel-head"><div><h2>{page === "churn" ? "Customers to analyze" : "Customer records"}</h2><p>{page === "churn" ? "Analyze a record to view its estimated churn risk." : "Search records and inspect an individual customer."}</p></div><label className="search"><Search size={16}/><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search customer ID"/></label></div>
          <div className="table-wrap"><table><thead><tr><th>Customer</th><th>Tenure</th><th>Monthly charge</th><th>Support tickets</th><th>Contract</th><th>Label</th><th></th></tr></thead><tbody>
            {filtered.map(c => <tr key={c.customer_id}><td><b>{c.customer_id}</b></td><td>{c.tenure_months} mo</td><td>${c.monthly_charges.toFixed(2)}</td><td>N/A</td><td>{c.contract_type}</td><td><span className={c.churned ? "status risk" : "status stable"}>{c.churned ? "Churned" : "Active"}</span></td><td><button className="text-btn" onClick={() => void runPrediction(c)}>Analyze</button></td></tr>)}
          </tbody></table></div>
        </section>}
        {selected && <section className="panel prediction-panel"><div className="panel-head"><div><h2>Churn analysis · {selected.customer_id}</h2><p>Model estimate for this customer record</p></div><button className="text-btn" onClick={() => {setSelected(null);setPrediction(null)}}>Close</button></div>
          {!prediction ? <p>Calculating prediction…</p> : <div className="prediction-result"><div className="probability"><strong>{(prediction.churn_probability * 100).toFixed(1)}%</strong><span>Estimated churn probability</span><em className={`risk-${prediction.risk_band}`}>{prediction.risk_band.toUpperCase()} RISK</em><p className="prediction-value">12-month billings proxy<br/><b>${prediction.value.estimated_12_month_billings.toFixed(2)}</b></p><p className="prediction-value">Historical-spend segment<br/><b>{prediction.segment.segment_label}</b></p></div><div className="explanation"><b>Largest feature perturbations</b><p className="muted">Approximate sensitivity checks, not causal explanations or SHAP values.</p>{prediction.explanation.map((x: any) => <div className="effect" key={x.feature}><span>{x.feature.replaceAll("_"," ")}</span><b>{x.probability_change > 0 ? "+" : ""}{x.probability_change}</b></div>)}</div></div>}
          <small className="muted">A prediction is not a fact about a person. Review context before taking any action.</small>
        </section>}
      </>}
      <footer>Customer360 AI · Telco customer dataset · Research and demonstration use</footer>
    </main>
    {showAccountInfo && <div className="modal-backdrop" onClick={() => {if (account) setShowAccountInfo(false)}}>
      <section className="account-dialog" role="dialog" aria-modal="true" aria-labelledby="account-dialog-title" onClick={event => event.stopPropagation()}>
        {account && <button className="dialog-close" onClick={() => setShowAccountInfo(false)} aria-label="Close">×</button>}
        <h2 id="account-dialog-title">{account ? "Account" : "Sign in"}</h2>
        {account ? <>
          <p>Signed in as <b>{account.email}</b>.</p>
          {authError && <div className="error">{authError}</div>}
          <button className="refresh" onClick={() => void handleLogout()} disabled={authPending}>{authPending ? "Signing out…" : "Sign out"}</button>
        </> : <form className="login-form" onSubmit={event => void handleLogin(event)}>
          <p>Use an administrator-created account. Self-registration is disabled.</p>
          <label>Email<input type="email" autoComplete="username" required value={email} onChange={event => setEmail(event.target.value)} /></label>
          <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={event => setPassword(event.target.value)} /></label>
          {authError && <div className="error" role="alert">{authError}</div>}
          <button className="refresh" type="submit" disabled={authPending}>{authPending ? "Signing in…" : "Sign in"}</button>
        </form>}
      </section>
    </div>}
  </div>;
}

function Kpi({icon,label,value,foot}:{icon:React.ReactNode,label:string,value:string,foot:string}) {
  return <div className="kpi"><div className="kpi-top"><span>{label}</span><i>{icon}</i></div><strong>{value}</strong><small>{foot}</small></div>;
}
function Metric({label,value}:{label:string,value:string}) {
  return <div className="metric"><span>{label}</span><b>{value}</b></div>;
}

function ScoreMetric({label,value}:{label:string,value:unknown}) {
  const score = typeof value === "number" ? Math.min(1, Math.max(0, value)) : 0;
  return <div className="score-metric">
    <div><span>{label}</span><b>{score.toFixed(3)}</b></div>
    <div className="score-track"><i style={{width: `${score * 100}%`}}/></div>
  </div>;
}
