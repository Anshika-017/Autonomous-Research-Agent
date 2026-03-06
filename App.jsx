import { useState, useRef, useEffect } from "react";
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer, Tooltip } from "recharts";
import { useResearchAgent } from "./hooks/useResearchAgent";

// ── Tiny helpers ──────────────────────────────────────────────────────────────
function Spinner({ color = "#f97316" }) {
  const [f, setF] = useState(0);
  const fr = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"];
  useEffect(() => { const t = setInterval(() => setF(p => (p+1)%10), 80); return () => clearInterval(t); }, []);
  return <span style={{ color, fontFamily: "monospace" }}>{fr[f]}</span>;
}

const mono = "'IBM Plex Mono', monospace";
const syne = "'Syne', sans-serif";

const EVENT_COLORS = {
  system: "#475569", step: "#f97316", query: "#38bdf8",
  found: "#4ade80", scrape: "#a78bfa", graph: "#fb923c",
  error: "#f87171", done: "#4ade80",
};

const NODE_LABELS = {
  search: "01 · Tavily Search",
  scrape: "02 · Playwright + BS4",
  rag: "03 · ChromaDB RAG",
  graph: "04 · Neo4j Graph",
  synthesize: "05 · GPT-4o Synthesis",
};

// ── Components ────────────────────────────────────────────────────────────────

function PipelineViz({ events, status }) {
  const nodes = ["search", "scrape", "rag", "graph", "synthesize"];
  const activeNode = [...events].reverse().find(e => e.node)?.node;
  const doneNodes = new Set(
    events.filter(e => e.type === "step").map(e => e.node)
  );

  return (
    <div style={{ display: "flex", gap: 0, alignItems: "center", marginBottom: 28 }}>
      {nodes.map((n, i) => {
        const isActive = activeNode === n && status === "running";
        const isDone = doneNodes.has(n) && activeNode !== n;
        const color = isDone ? "#4ade80" : isActive ? "#f97316" : "#1e3a5f";
        return (
          <div key={n} style={{ display: "flex", alignItems: "center", flex: 1 }}>
            <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
              <div style={{
                width: 36, height: 36, borderRadius: 10,
                background: isActive ? "#f9731622" : isDone ? "#4ade8022" : "#0c1420",
                border: `2px solid ${color}`,
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 14, transition: "all 0.3s",
                boxShadow: isActive ? "0 0 16px #f9731666" : isDone ? "0 0 8px #4ade8033" : "none",
              }}>
                {isDone ? "✓" : isActive ? <Spinner color="#f97316" /> : (i + 1)}
              </div>
              <div style={{ fontSize: 9, fontFamily: mono, color, textAlign: "center", letterSpacing: "0.05em", lineHeight: 1.4 }}>
                {NODE_LABELS[n].split(" · ")[1]}
              </div>
            </div>
            {i < nodes.length - 1 && (
              <div style={{ height: 2, flex: 0.3, background: isDone ? "#4ade8066" : "#1e3a5f", transition: "background 0.3s", marginBottom: 20 }} />
            )}
          </div>
        );
      })}
    </div>
  );
}

function Terminal({ events, status }) {
  const ref = useRef(null);
  useEffect(() => { if (ref.current) ref.current.scrollTop = ref.current.scrollHeight; }, [events]);

  return (
    <div style={{ background: "#030810", border: "1px solid #0c1a2e", borderRadius: 12, overflow: "hidden", marginBottom: 24 }}>
      <div style={{ background: "#04090f", borderBottom: "1px solid #0c1a2e", padding: "8px 16px", display: "flex", alignItems: "center", gap: 7 }}>
        {["#f87171","#facc15","#4ade80"].map(c => <div key={c} style={{ width: 9, height: 9, borderRadius: "50%", background: c, opacity: 0.6 }} />)}
        <span style={{ marginLeft: 8, fontFamily: mono, fontSize: 10, color: "#1e3a5f" }}>openclaw · agent · live stream</span>
        {status === "running" && <span style={{ marginLeft: "auto", fontFamily: mono, fontSize: 10, color: "#334155", display: "flex", gap: 5, alignItems: "center" }}><Spinner /> live</span>}
      </div>
      <div ref={ref} style={{ padding: "14px 18px", maxHeight: 240, overflowY: "auto" }}>
        {events.map((ev, i) => (
          <div key={ev.id || i} style={{ display: "flex", gap: 8, marginBottom: 4, fontFamily: mono, fontSize: 11.5, lineHeight: 1.6, color: EVENT_COLORS[ev.type] || "#cbd5e1", animation: "fadeIn 0.2s ease" }}>
            <span style={{ color: "#1e293b", minWidth: 12 }}>▸</span>
            <span>
              {ev.node && <span style={{ fontWeight: 700, marginRight: 6, color: "#f97316" }}>[{NODE_LABELS[ev.node] || ev.node}]</span>}
              {ev.type === "query" && <span style={{ color: "#334155", marginRight: 6 }}>[SEARCH]</span>}
              {ev.type === "scrape" && <span style={{ color: "#334155", marginRight: 6 }}>[SCRAPE]</span>}
              {ev.message || ev.text || ev.url || ""}
            </span>
          </div>
        ))}
        {status === "running" && <div style={{ fontFamily: mono, fontSize: 11, color: "#1e3a5f", marginTop: 4 }}><Spinner /> processing…</div>}
      </div>
    </div>
  );
}

function ProfileCard({ profile }) {
  const [tab, setTab] = useState("overview");
  const tabs = [["overview","Overview"],["career","Career"],["mindset","Mindset"],["intel","Intel"],["sources","Sources"]];
  const conf = profile.confidence_score || 0;
  const confColor = conf >= 80 ? "#4ade80" : conf >= 60 ? "#facc15" : "#f87171";
  const radarData = Object.entries(profile.traits || {}).map(([trait, value]) => ({ trait, value }));

  const handleExport = () => {
    const blob = new Blob([JSON.stringify(profile, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${profile.name?.replace(/\s+/g,"_")}_openclaw.json`;
    a.click();
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(JSON.stringify(profile, null, 2));
  };

  return (
    <div style={{ background: "linear-gradient(160deg,#060d18 0%,#0a1525 100%)", border: "1px solid #1e3a5f", borderRadius: 16, overflow: "hidden", boxShadow: "0 0 60px #f9731611" }}>
      {/* Header */}
      <div style={{ padding: "22px 28px", borderBottom: "1px solid #0c1a2e", display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 14 }}>
        <div style={{ display: "flex", gap: 16, alignItems: "flex-start" }}>
          <div style={{ width: 52, height: 52, borderRadius: 12, background: "linear-gradient(135deg,#f97316,#ef4444)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 22, fontWeight: 800, color: "white", flexShrink: 0, boxShadow: "0 0 20px #f9731644" }}>
            {profile.name?.[0]}
          </div>
          <div>
            <h2 style={{ fontSize: 20, fontWeight: 800, color: "#f1f5f9", fontFamily: syne, letterSpacing: "-0.02em", margin: "0 0 4px" }}>{profile.name}</h2>
            <p style={{ color: "#f97316", fontSize: 13, margin: "0 0 10px" }}>{profile.headline}</p>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {(profile.companies || []).map((c, i) => (
                <span key={i} style={{ background: c.status === "current" ? "#f9731622" : "#1e293b", border: `1px solid ${c.status === "current" ? "#f9731688" : "#334155"}`, color: c.status === "current" ? "#fb923c" : "#64748b", padding: "2px 10px", borderRadius: 999, fontSize: 10.5, fontFamily: mono }}>
                  {c.role} @ {c.name}
                </span>
              ))}
              <span style={{ background: `${confColor}22`, border: `1px solid ${confColor}55`, color: confColor, padding: "2px 10px", borderRadius: 999, fontSize: 10.5, fontFamily: mono }}>
                {conf}% confidence
              </span>
            </div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={handleCopy} style={{ background: "#0c1624", border: "1px solid #1e3a5f", color: "#64748b", padding: "8px 14px", borderRadius: 8, fontSize: 11.5, fontFamily: mono, transition: "color 0.2s" }}
            onMouseEnter={e => e.target.style.color = "#e2e8f0"} onMouseLeave={e => e.target.style.color = "#64748b"}>
            ⎘ Copy JSON
          </button>
          <button onClick={handleExport} style={{ background: "#0c1624", border: "1px solid #1e3a5f", color: "#64748b", padding: "8px 14px", borderRadius: 8, fontSize: 11.5, fontFamily: mono, transition: "color 0.2s" }}
            onMouseEnter={e => e.target.style.color = "#e2e8f0"} onMouseLeave={e => e.target.style.color = "#64748b"}>
            ↓ Export
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: "flex", borderBottom: "1px solid #0c1a2e", padding: "0 20px", background: "#04090f", overflowX: "auto" }}>
        {tabs.map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)} style={{ background: "none", border: "none", borderBottom: tab === id ? "2px solid #f97316" : "2px solid transparent", color: tab === id ? "#f97316" : "#334155", padding: "11px 16px", fontSize: 11, fontWeight: 700, fontFamily: mono, letterSpacing: "0.06em", textTransform: "uppercase", whiteSpace: "nowrap", transition: "color 0.2s" }}>
            {label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div style={{ padding: "24px 28px", minHeight: 200 }}>
        {tab === "overview" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 260px", gap: 28 }}>
            <div>
              <p style={{ color: "#cbd5e1", lineHeight: 1.85, fontSize: 14, marginBottom: 20 }}>{profile.summary}</p>
              {(profile.education || []).length > 0 && (
                <>
                  <h4 style={{ color: "#f97316", margin: "0 0 8px", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.12em", fontFamily: mono }}>Education</h4>
                  {profile.education.map((e, i) => <div key={i} style={{ color: "#94a3b8", fontSize: 13, marginBottom: 5 }}>• {e}</div>)}
                </>
              )}
            </div>
            <div>
              <h4 style={{ color: "#f97316", margin: "0 0 4px", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.12em", fontFamily: mono }}>Trait Radar</h4>
              <div style={{ width: "100%", height: 240 }}>
                <ResponsiveContainer>
                  <RadarChart data={radarData} margin={{ top: 8, right: 18, bottom: 8, left: 18 }}>
                    <PolarGrid stroke="#1e3a5f" />
                    <PolarAngleAxis dataKey="trait" tick={{ fill: "#475569", fontSize: 10, fontFamily: mono }} />
                    <Radar dataKey="value" stroke="#f97316" fill="#f97316" fillOpacity={0.15} strokeWidth={2} dot={{ fill: "#f97316", r: 3 }} />
                    <Tooltip contentStyle={{ background: "#0c1420", border: "1px solid #1e3a5f", borderRadius: 8, fontSize: 11 }} formatter={v => [`${v}/100`, ""]} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {tab === "career" && (
          <div style={{ position: "relative", paddingLeft: 28 }}>
            <div style={{ position: "absolute", left: 9, top: 8, bottom: 8, width: 2, background: "linear-gradient(180deg,#f97316,#ef444400)" }} />
            {(profile.career_timeline || []).map((item, i) => (
              <div key={i} style={{ display: "flex", gap: 16, marginBottom: 18 }}>
                <div style={{ position: "absolute", left: 4, marginTop: 4, width: 10, height: 10, borderRadius: "50%", background: "#f97316", boxShadow: "0 0 10px #f97316" }} />
                <span style={{ color: "#f97316", fontFamily: mono, fontSize: 11, fontWeight: 700, minWidth: 44, paddingTop: 2 }}>{item.year}</span>
                <span style={{ color: "#cbd5e1", fontSize: 13, lineHeight: 1.65 }}>{item.event}</span>
              </div>
            ))}
          </div>
        )}

        {tab === "mindset" && (
          <div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 20 }}>
              {(profile.philosophy || []).map((p, i) => (
                <div key={i} style={{ background: "#04090f", border: "1px solid #1e3a5f", borderLeft: "3px solid #f97316", borderRadius: 10, padding: "12px 16px", color: "#cbd5e1", fontSize: 13, lineHeight: 1.7 }}>{p}</div>
              ))}
            </div>
            {(profile.notable_quotes || []).length > 0 && (
              <>
                <h4 style={{ color: "#f97316", margin: "0 0 12px", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.12em", fontFamily: mono }}>Notable Quotes</h4>
                {profile.notable_quotes.map((q, i) => (
                  <div key={i} style={{ background: "#04090f", borderRadius: 10, padding: "14px 18px", border: "1px solid #1e3a5f", marginBottom: 10 }}>
                    <span style={{ color: "#f97316", fontSize: 26, lineHeight: 1, display: "block", marginBottom: -4 }}>"</span>
                    <p style={{ color: "#e2e8f0", fontSize: 13.5, lineHeight: 1.85, margin: 0, fontStyle: "italic" }}>{q}</p>
                  </div>
                ))}
              </>
            )}
          </div>
        )}

        {tab === "intel" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
            <div>
              <h4 style={{ color: "#4ade80", margin: "0 0 10px", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.12em", fontFamily: mono }}>✦ Achievements</h4>
              {(profile.notable_achievements || []).map((a, i) => <div key={i} style={{ color: "#94a3b8", fontSize: 13, marginBottom: 7, lineHeight: 1.6 }}>• {a}</div>)}
            </div>
            <div>
              <h4 style={{ color: "#f87171", margin: "0 0 10px", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.12em", fontFamily: mono }}>⚠ Controversies</h4>
              {(profile.controversies || []).length
                ? profile.controversies.map((c, i) => <div key={i} style={{ color: "#94a3b8", fontSize: 13, marginBottom: 7, lineHeight: 1.6 }}>• {c}</div>)
                : <div style={{ color: "#334155", fontSize: 12, fontFamily: mono }}>None on record.</div>}
            </div>
            <div style={{ gridColumn: "1/-1" }}>
              <h4 style={{ color: "#f97316", margin: "0 0 12px", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.12em", fontFamily: mono }}>◉ Trait Scores</h4>
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                {Object.entries(profile.traits || {}).map(([k, v]) => {
                  const c = v >= 80 ? "#4ade80" : v >= 60 ? "#facc15" : "#f87171";
                  return (
                    <div key={k} style={{ background: "#04090f", border: `1px solid ${c}44`, borderRadius: 10, padding: "10px 18px", textAlign: "center", minWidth: 82 }}>
                      <div style={{ color: c, fontSize: 22, fontWeight: 800, fontFamily: mono }}>{v}</div>
                      <div style={{ color: "#475569", fontSize: 9.5, textTransform: "uppercase", letterSpacing: "0.1em", marginTop: 2 }}>{k}</div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {tab === "sources" && (
          <div>
            <p style={{ color: "#334155", fontSize: 11.5, fontFamily: mono, marginBottom: 14 }}>
              {(profile.sources || []).length} real web sources · scraped + embedded via RAG
            </p>
            {(profile.sources || []).map((s, i) => (
              <a key={i} href={s.url} target="_blank" rel="noreferrer" style={{ textDecoration: "none", display: "block" }}>
                <div style={{ background: "#04090f", border: "1px solid #1e3a5f", borderRadius: 10, padding: "11px 14px", marginBottom: 8, transition: "border-color 0.2s, transform 0.15s" }}
                  onMouseEnter={e => { e.currentTarget.style.borderColor = "#38bdf8"; e.currentTarget.style.transform = "translateX(4px)"; }}
                  onMouseLeave={e => { e.currentTarget.style.borderColor = "#1e3a5f"; e.currentTarget.style.transform = "translateX(0)"; }}>
                  <div style={{ color: "#38bdf8", fontSize: 12, fontWeight: 700, marginBottom: 3, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{s.title || s.url}</div>
                  <div style={{ color: "#334155", fontSize: 10.5, fontFamily: mono, marginBottom: 5, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{s.url}</div>
                  <div style={{ color: "#64748b", fontSize: 12, lineHeight: 1.5, display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>{s.snippet}</div>
                </div>
              </a>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ── Main App ──────────────────────────────────────────────────────────────────
export default function App() {
  const [input, setInput] = useState("");
  const [depth, setDepth] = useState("deep");
  const { status, events, profile, progress, research, cancel } = useResearchAgent();

  return (
    <div style={{ minHeight: "100vh", background: "#04090f", padding: "32px 20px", position: "relative", overflow: "hidden" }}>
      {/* Ambient */}
      <div style={{ position: "fixed", top: -300, right: -200, width: 600, height: 600, borderRadius: "50%", background: "radial-gradient(circle,#f9731608 0%,transparent 70%)", pointerEvents: "none" }} />

      <div style={{ maxWidth: 960, margin: "0 auto" }}>
        {/* Header */}
        <div style={{ marginBottom: 32, textAlign: "center" }}>
          <div style={{ display: "inline-flex", alignItems: "center", gap: 8, background: "#0c1420", border: "1px solid #1e3a5f", borderRadius: 999, padding: "5px 16px", marginBottom: 16 }}>
            <span style={{ color: "#f97316" }}>◈</span>
            <span style={{ fontFamily: mono, fontSize: 10, color: "#334155", letterSpacing: "0.15em", textTransform: "uppercase" }}>
              OpenClaw v3 · FastAPI · LangGraph · GPT-4o · Playwright · ChromaDB · Neo4j
            </span>
          </div>
          <h1 style={{ fontSize: "clamp(28px,4.5vw,50px)", fontWeight: 800, margin: "0 0 10px", letterSpacing: "-0.03em", background: "linear-gradient(90deg,#f1f5f9 0%,#f97316 55%,#ef4444 100%)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
            Autonomous Founder Intel
          </h1>
          <p style={{ color: "#334155", fontSize: 12.5, fontFamily: mono }}>
            Real search · Real scraping · RAG pipeline · Knowledge graph · GPT-4o synthesis
          </p>
        </div>

        {/* Input row */}
        <div style={{ display: "flex", gap: 10, marginBottom: 24 }}>
          <div style={{ flex: 1, display: "flex", background: "#060d16", border: "1px solid #1e3a5f", borderRadius: 12, padding: 8 }}>
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === "Enter" && status !== "running" && research(input, depth)}
              disabled={status === "running"}
              placeholder="Enter founder or CEO name — e.g. Jensen Huang, Brian Chesky..."
              style={{ flex: 1, background: "none", border: "none", outline: "none", color: "#e2e8f0", fontSize: 14, padding: "8px 12px", fontFamily: mono }}
            />
            <select value={depth} onChange={e => setDepth(e.target.value)} disabled={status === "running"}
              style={{ background: "#0c1624", border: "1px solid #1e3a5f", color: "#64748b", borderRadius: 8, padding: "6px 10px", fontFamily: mono, fontSize: 11 }}>
              <option value="fast">Fast</option>
              <option value="deep">Deep</option>
            </select>
          </div>
          {status === "running"
            ? <button onClick={cancel} style={{ background: "#f8711622", border: "1px solid #f9731644", color: "#f97316", padding: "10px 22px", borderRadius: 10, fontWeight: 800, fontSize: 13, fontFamily: syne }}>■ Stop</button>
            : <button onClick={() => input.trim() && research(input, depth)} disabled={!input.trim()} style={{ background: input.trim() ? "linear-gradient(135deg,#f97316,#ef4444)" : "#0c1420", border: "1px solid #1e3a5f", color: input.trim() ? "white" : "#334155", padding: "10px 26px", borderRadius: 10, fontWeight: 800, fontSize: 13, fontFamily: syne, opacity: input.trim() ? 1 : 0.5, transition: "all 0.2s" }}>
                ◈ Launch
              </button>
          }
        </div>

        {/* Progress bar */}
        {(status === "running" || status === "done") && (
          <div style={{ height: 2, background: "#0c1a2e", borderRadius: 2, marginBottom: 20, overflow: "hidden" }}>
            <div style={{ height: "100%", width: `${progress}%`, background: "linear-gradient(90deg,#f97316,#ef4444)", transition: "width 0.6s ease", boxShadow: "0 0 8px #f97316" }} />
          </div>
        )}

        {/* Pipeline viz */}
        {(status === "running" || status === "done") && (
          <PipelineViz events={events} status={status} />
        )}

        {/* Terminal */}
        {events.length > 0 && <Terminal events={events} status={status} />}

        {/* Profile */}
        {profile && <ProfileCard profile={profile} />}

        {/* Idle state hint */}
        {status === "idle" && events.length === 0 && (
          <div style={{ textAlign: "center", padding: "60px 20px", color: "#1e3a5f" }}>
            <div style={{ fontSize: 40, marginBottom: 16, opacity: 0.4 }}>◈</div>
            <div style={{ fontFamily: mono, fontSize: 12 }}>Enter a name above and hit Launch to start the agent</div>
            <div style={{ fontFamily: mono, fontSize: 11, marginTop: 8, color: "#0f1f30" }}>Requires backend running on localhost:8000</div>
          </div>
        )}
      </div>
    </div>
  );
}
