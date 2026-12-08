"use client";

import dynamic from "next/dynamic";
import Image from "next/image";
import {
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";
import { Command } from "cmdk";
import { Group, Panel, Separator } from "react-resizable-panels";
import {
  Activity,
  Aperture,
  BookOpen,
  Bookmark,
  Check,
  ChevronDown,
  ChevronRight,
  Clock3,
  Compass,
  Download,
  ExternalLink,
  FileSearch,
  FileText,
  Filter,
  FolderClosed,
  Globe2,
  Image as ImageIcon,
  Layers3,
  LayoutDashboard,
  Link2,
  LockKeyhole,
  Maximize2,
  Menu,
  MessageSquare,
  Minus,
  Moon,
  Network,
  PanelLeftClose,
  PanelRightClose,
  Paperclip,
  Pause,
  Play,
  Plus,
  Radio,
  RotateCcw,
  Search,
  Settings2,
  ShieldCheck,
  SlidersHorizontal,
  Square,
  Sun,
  Telescope,
  Trash2,
  Upload,
  Wallet,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { detectInputs, downloadFile, csvCell } from "@/lib/utils";
import {
  caseTitle,
  sources,
  entities,
  modes,
  platforms,
  providerRecords,
  trace,
  type Source,
} from "@/demo/fixtures";

const Graph = dynamic(() => import("./intelligence-graph"), {
  ssr: false,
  loading: () => <Loading label="Loading graph workspace" />,
});
const Analytics = dynamic(() => import("./analytics"), {
  ssr: false,
  loading: () => <Loading label="Loading analytics" />,
});
type Screen =
  | "home"
  | "workspace"
  | "execution"
  | "results"
  | "graph"
  | "image"
  | "report"
  | "history"
  | "providers"
  | "settings"
  | "saved"
  | "monitoring"
  | "collections";
type Tab =
  | "Overview"
  | "Sources"
  | "Social"
  | "News"
  | "Images"
  | "Graph"
  | "Timeline"
  | "Geography"
  | "Analytics"
  | "Evidence"
  | "Report";
type PublicSearchResult = {
  query: string;
  retrieved_at: string;
  results: { id: number; title: string; url: string; extract: string }[];
};
const screenNames: Record<Screen, string> = {
  home: "New investigation",
  workspace: "Investigation workspace",
  execution: "Research execution",
  results: "Search results",
  graph: "Entity graph",
  image: "Image intelligence",
  report: "Intelligence report",
  history: "Research history",
  providers: "AI infrastructure",
  settings: "Workspace settings",
  saved: "Saved research",
  monitoring: "Monitoring",
  collections: "Collections",
};
const navItems: { screen: Screen; label: string; icon: typeof Search }[] = [
  { screen: "workspace", label: "Investigations", icon: Compass },
  { screen: "saved", label: "Saved research", icon: Bookmark },
  { screen: "monitoring", label: "Monitoring", icon: Radio },
  { screen: "history", label: "History", icon: Clock3 },
  { screen: "collections", label: "Collections", icon: FolderClosed },
];
const tabs: Tab[] = [
  "Overview",
  "Sources",
  "Social",
  "News",
  "Images",
  "Graph",
  "Timeline",
  "Geography",
  "Analytics",
  "Evidence",
  "Report",
];
function subscribeViewport(callback: () => void) {
  const media = window.matchMedia("(max-width: 1000px)");
  media.addEventListener("change", callback);
  return () => media.removeEventListener("change", callback);
}
function subscribeMotion(callback: () => void) {
  const media = window.matchMedia("(prefers-reduced-motion: reduce)");
  media.addEventListener("change", callback);
  return () => media.removeEventListener("change", callback);
}
function Loading({ label }: { label: string }) {
  return (
    <div className="loading-state" role="status">
      <Activity size={22} />
      <p>{label}…</p>
    </div>
  );
}
function Badge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: string;
}) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
function Empty({
  icon: Icon = FileSearch,
  title,
  children,
  action,
}: {
  icon?: typeof Search;
  title: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <section className="empty-state">
      <div className="empty-icon">
        <Icon size={26} />
      </div>
      <h2>{title}</h2>
      <p>{children}</p>
      {action}
    </section>
  );
}

export default function IntelligenceApp({
  liveContent,
  accountName,
  livePreferences,
  liveInspector,
  publicSearch = false,
}: {
  liveContent?: (screen: string) => ReactNode;
  liveInspector?: ReactNode;
  accountName?: string;
  publicSearch?: boolean;
  livePreferences?: {
    theme?: string;
    density?: string;
    reduced_motion?: boolean;
  };
} = {}) {
  const mobile = useSyncExternalStore(
    subscribeViewport,
    () => window.matchMedia("(max-width: 1000px)").matches,
    () => false,
  );
  const [screen, setScreen] = useState<Screen>("home");
  const [tab, setTab] = useState<Tab>("Overview");
  const [demo, setDemo] = useState(!liveContent && !publicSearch);
  const liveMode = Boolean(liveContent);
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState(modes[0]);
  const [advanced, setAdvanced] = useState(false);
  const [chosen, setChosen] = useState(["Web", "GitHub", "Wikipedia", "RSS"]);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [depth, setDepth] = useState("Balanced");
  const [attachments, setAttachments] = useState<File[]>([]);
  const [message, setMessage] = useState("");
  const [liveSearchResult, setLiveSearchResult] =
    useState<PublicSearchResult | null>(null);
  const [liveSearchLoading, setLiveSearchLoading] = useState(false);
  const [selectedSource, setSelectedSource] = useState<Source | null>(null);
  const [selectedEntity, setSelectedEntity] = useState<string | null>(null);
  const [leftVisible, setLeftVisible] = useState(true);
  const [rightVisible, setRightVisible] = useState(true);
  const [focus, setFocus] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);
  const [theme, setTheme] = useState(livePreferences?.theme || "dark");
  const [density, setDensity] = useState(
    livePreferences?.density || "Comfortable",
  );
  const [reduced, setReduced] = useState(
    livePreferences?.reduced_motion || false,
  );
  const systemReduced = useSyncExternalStore(
    subscribeMotion,
    () => window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    () => false,
  );
  const motionReduced = reduced || systemReduced;
  const [saved, setSaved] = useState(false);
  const [collection, setCollection] = useState(false);
  const [step, setStep] = useState(-1);
  const [replay, setReplay] = useState(false);
  const [stateOverride, setRunState] = useState<string | null>(null);
  const runState = stateOverride ?? (step >= 0 ? trace[step].stage : "idle");
  const [searchFilter, setSearchFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("All types");
  const [sort, setSort] = useState("Relevance");
  const [historyFilter, setHistoryFilter] = useState("");
  const [budgets, setBudgets] = useState({
    calls: 24,
    pages: 30,
    tokens: 120000,
  });
  const [priority, setPriority] = useState([
    "Google Gemini",
    "Groq",
    "Cloudflare Workers AI",
    "OpenRouter",
  ]);
  const navDialog = useRef<HTMLDialogElement>(null);
  const evidenceDialog = useRef<HTMLDialogElement>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const composerRef = useRef<HTMLTextAreaElement>(null);
  const mainRef = useRef<HTMLElement>(null);

  useEffect(() => {
    mainRef.current?.scrollTo({ top: 0 });
  }, [screen, tab]);

  useEffect(() => {
    const onHash = () => {
      const value = location.hash.slice(1) as Screen;
      if (value in screenNames) setScreen(value);
    };
    const initialize = requestAnimationFrame(() => {
      onHash();
      restorePreferences();
    });
    window.addEventListener("hashchange", onHash);
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandOpen((v) => !v);
      }
      const target = event.target as HTMLElement | null;
      if (
        event.key.toLowerCase() === "n" &&
        !event.ctrlKey &&
        !event.metaKey &&
        !event.altKey &&
        !target?.closest(
          "input, textarea, select, [contenteditable=true], [role=dialog], dialog",
        )
      ) {
        event.preventDefault();
        setQuery("");
        setAttachments([]);
        setSelectedSource(null);
        setSelectedEntity(null);
        setScreen("home");
        location.hash = "home";
      }
    };
    window.addEventListener("keydown", onKey);
    function restorePreferences() {
      if (liveMode) return;
      try {
        const prefs = JSON.parse(
          localStorage.getItem("lattice.preferences.v1") || "null",
        );
        if (prefs) {
          setTheme(prefs.theme === "light" ? "light" : "dark");
          setDensity(prefs.density === "Compact" ? "Compact" : "Comfortable");
          setReduced(Boolean(prefs.reduced));
        }
      } catch {}
    }
    return () => {
      cancelAnimationFrame(initialize);
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("hashchange", onHash);
    };
  }, [liveMode]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.density = density;
    document.documentElement.dataset.reduced = String(reduced);
  }, [theme, density, reduced]);
  useEffect(() => {
    if (!replay || !demo || motionReduced || step >= trace.length - 1) return;
    const timer = setInterval(
      () =>
        setStep((v) => {
          if (v >= trace.length - 1) return v;
          return v + 1;
        }),
      1600,
    );
    return () => clearInterval(timer);
  }, [replay, demo, step, motionReduced]);

  function go(next: Screen) {
    setScreen(next);
    location.hash = next;
    setCommandOpen(false);
    navDialog.current?.close();
    setMessage("");
  }
  function pickSource(source: Source) {
    setSelectedSource(source);
    setSelectedEntity(null);
    setRightVisible(true);
    if (window.matchMedia("(max-width: 1000px)").matches)
      evidenceDialog.current?.showModal();
  }
  function pickEntity(id: string) {
    setSelectedEntity(id);
    setSelectedSource(null);
    setRightVisible(true);
    if (window.matchMedia("(max-width: 1000px)").matches)
      evidenceDialog.current?.showModal();
  }
  async function runPublicSearch() {
    const searchQuery = query.trim();
    if (searchQuery.length < 2) {
      setMessage("Enter at least two characters to search.");
      composerRef.current?.focus();
      return;
    }
    if (attachments.length) {
      setMessage("Live search currently accepts text questions only.");
      return;
    }
    setLiveSearchLoading(true);
    setLiveSearchResult(null);
    setMessage("");
    try {
      const endpoint = new URL("https://en.wikipedia.org/w/api.php");
      endpoint.searchParams.set("action", "query");
      endpoint.searchParams.set("generator", "search");
      endpoint.searchParams.set("gsrsearch", searchQuery.slice(0, 256));
      endpoint.searchParams.set("gsrnamespace", "0");
      endpoint.searchParams.set("gsrlimit", "8");
      endpoint.searchParams.set("prop", "extracts|info");
      endpoint.searchParams.set("inprop", "url");
      endpoint.searchParams.set("exintro", "1");
      endpoint.searchParams.set("explaintext", "1");
      endpoint.searchParams.set("exchars", "1000");
      endpoint.searchParams.set("format", "json");
      endpoint.searchParams.set("origin", "*");
      const response = await fetch(endpoint, {
        headers: { Accept: "application/json" },
        signal: AbortSignal.timeout(12000),
      });
      if (!response.ok) throw new Error("Wikipedia search is temporarily unavailable.");
      const data = await response.json();
      const results = Object.values(data.query?.pages || {})
        .sort((a: any, b: any) => (a.index || 0) - (b.index || 0))
        .map((page: any) => ({
          id: page.pageid,
          title: page.title,
          url: page.fullurl,
          extract: page.extract || "No article summary is available.",
        }))
        .filter((item) => item.id && item.title && item.url);
      setLiveSearchResult({
        query: searchQuery,
        retrieved_at: new Date().toISOString(),
        results,
      });
      go("results");
    } catch (error) {
      setMessage(
        error instanceof Error && error.name === "TimeoutError"
          ? "Wikipedia search timed out. Try again."
          : error instanceof Error
            ? error.message
            : "Live search failed. Try again.",
      );
    } finally {
      setLiveSearchLoading(false);
    }
  }
  function startDemo() {
    if (publicSearch && !demo) {
      void runPublicSearch();
      return;
    }
    if (!query.trim() && !attachments.length) {
      setMessage("Add a question, keyword, URL or local attachment to begin.");
      composerRef.current?.focus();
      return;
    }
    if (dateFrom && dateTo && dateFrom > dateTo) {
      setMessage("The start date must be on or before the end date.");
      return;
    }
    if (!chosen.length) {
      setMessage("Choose at least one demonstration source.");
      return;
    }
    if (!demo) {
      setMessage(
        "No verified backend is connected. Research cannot run in production preview.",
      );
      return;
    }
    setStep(0);
    setRunState(null);
    setReplay(false);
    go("execution");
  }
  function addFiles(files: FileList | null) {
    if (!files) return;
    const accepted = [...files].filter(
      (f) =>
        [
          "image/png",
          "image/jpeg",
          "image/webp",
          "application/pdf",
          "text/plain",
        ].includes(f.type) && f.size <= 10 * 1024 * 1024,
    );
    setAttachments((v) => [...v, ...accepted].slice(0, 5));
    if (accepted.length !== files.length)
      setMessage(
        "Use PNG, JPG, WebP, PDF or text files up to 10 MB. Maximum 5 attachments.",
      );
  }
  function savePrefs() {
    localStorage.setItem(
      "lattice.preferences.v1",
      JSON.stringify({ theme, density, reduced }),
    );
    setMessage(
      "Appearance preferences saved on this device. Research inputs and files are not stored.",
    );
  }
  function followup(text: string) {
    setQuery(text);
    evidenceDialog.current?.close();
    go("home");
    setTimeout(() => composerRef.current?.focus(), 0);
  }
  function exportReport(format: string) {
    const header =
      "DEMONSTRATION DATA — fictional exercise, not actual research. External URLs are reference material only.";
    if (format === "json")
      downloadFile(
        "lattice-demonstration.json",
        JSON.stringify(
          { demonstration: true, notice: header, title: caseTitle, sources },
          null,
          2,
        ),
        "application/json",
      );
    if (format === "md")
      downloadFile(
        "lattice-demonstration.md",
        `# ${caseTitle}\n\n${header}\n\n## Illustrative findings\n\nA fictional modular research workflow links discovery and provenance [S01, S02]. Coverage is disputed [S04].\n\n## Reference material\n\n${sources.map((s) => `- [${s.id}] ${s.title}: ${s.url}`).join("\n")}`,
        "text/markdown",
      );
    if (format === "csv")
      downloadFile(
        "lattice-demonstration.csv",
        [
          ["notice", "id", "title", "url"].join(","),
          ...sources.map((s) =>
            [header, s.id, s.title, s.url].map(csvCell).join(","),
          ),
        ].join("\r\n"),
        "text/csv",
      );
  }
  const entity = entities.find((e) => e.id === selectedEntity);
  const filteredSources = (demo ? sources : [])
    .filter(
      (s) =>
        (typeFilter === "All types" || s.type === typeFilter) &&
        `${s.title} ${s.publisher} ${s.excerpt}`
          .toLowerCase()
          .includes(searchFilter.toLowerCase()) &&
        (!dateFrom || s.date >= dateFrom) &&
        (!dateTo || s.date <= dateTo),
    )
    .sort((a, b) =>
      sort === "Newest"
        ? b.date.localeCompare(a.date)
        : sort === "Oldest"
          ? a.date.localeCompare(b.date)
          : 0,
    );

  const sidebar = (
    <aside className="sidebar" aria-label="Main navigation">
      <div className="workspace-switch">
        <span className="workspace-avatar">L</span>
        <span>
          Personal workspace<small>Research environment</small>
        </span>
        <ChevronDown size={14} />
      </div>
      <Button
        variant="secondary"
        className="new-button"
        onClick={() => go("home")}
      >
        <Plus size={16} />
        New investigation<kbd>N</kbd>
      </Button>
      <div className="nav-caption">WORKSPACE</div>
      <nav>
        {navItems.map((item) => (
          <button
            key={item.screen}
            className={`nav-item ${screen === item.screen ? "active" : ""}`}
            onClick={() => go(item.screen)}
          >
            <item.icon size={17} />
            {item.label}
            {item.screen === "saved" && saved && demo && (
              <span className="nav-count">1</span>
            )}
          </button>
        ))}
      </nav>
      <div className="nav-caption nav-section">RESEARCH MODES</div>
      <nav>
        {[
          { label: "Universal search", value: modes[0], icon: Globe2 },
          { label: "Deep research", value: modes[1], icon: Telescope },
          {
            label: "Social intelligence",
            value: modes[2],
            icon: MessageSquare,
          },
          { label: "Image intelligence", value: modes[3], icon: ImageIcon },
        ].map((item) => (
          <button
            className="nav-item"
            key={item.label}
            disabled={liveMode && item.value !== modes[0]}
            onClick={() => {
              setMode(item.value);
              go(item.value === modes[3] ? "image" : "home");
            }}
          >
            <item.icon size={17} />
            {item.label}
            {liveMode && item.value !== modes[0] && <small>Unavailable</small>}
          </button>
        ))}
      </nav>
      {demo && (
        <>
          <div className="nav-caption nav-section">DEMONSTRATION CASE</div>
          <button className="case-nav" onClick={() => go("workspace")}>
            <span className="case-mark">
              <Network size={15} />
            </span>
            <span>
              Open research landscape
              <small>Fictional case · 6 references</small>
            </span>
          </button>
        </>
      )}
      <div className="sidebar-bottom">
        <div className="local-state">
          <ShieldCheck size={16} />
          <span>
            Zero-cost policy
            <small>
              {liveContent
                ? "Private workspace · free-only policy"
                : "No services connected"}
            </small>
          </span>
          <LockKeyhole size={12} />
        </div>
        <button
          className={`nav-item ${screen === "providers" ? "active" : ""}`}
          onClick={() => go("providers")}
        >
          <Layers3 size={17} />
          AI infrastructure
        </button>
        <button
          className={`nav-item ${screen === "settings" ? "active" : ""}`}
          onClick={() => go("settings")}
        >
          <Settings2 size={17} />
          Settings
        </button>
        <button className="profile" onClick={() => go("settings")}>
          <span className="profile-avatar">RS</span>
          <span>
            {accountName || "Research studio"}
            <small>
              {liveContent ? "Authenticated workspace" : "Local prototype"}
            </small>
          </span>
          <ChevronDown size={14} />
        </button>
      </div>
    </aside>
  );

  const inspector = (
    <aside className="inspector" aria-label="Intelligence inspector">
      <div className="panel-title">
        <span>INTELLIGENCE PANEL</span>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Close intelligence panel"
          onClick={() => {
            setRightVisible(false);
            evidenceDialog.current?.close();
          }}
        >
          <PanelRightClose size={16} />
        </Button>
      </div>
      {liveInspector ? (
        liveInspector
      ) : entity ? (
        <>
          <div className="inspector-symbol">
            <Network size={25} />
          </div>
          <Badge>{entity.type}</Badge>
          <h2>{entity.label}</h2>
          <p>{entity.detail}</p>
          <div className="section-label">SUPPORTING REFERENCE MATERIAL</div>
          {entity.sources.map((id) => {
            const s = sources.find((x) => x.id === id)!;
            return (
              <button
                className="inspector-ref"
                key={id}
                onClick={() => pickSource(s)}
              >
                <span>{id}</span>
                {s.title}
                <ChevronRight size={15} />
              </button>
            );
          })}
          <Button
            variant="secondary"
            onClick={() =>
              followup(
                `Investigate ${entity.label} and its supporting evidence`,
              )
            }
          >
            <Plus size={15} />
            Follow-up investigation
          </Button>
        </>
      ) : selectedSource ? (
        <>
          <div className="source-inspector-id">
            <FileText size={23} />
            <span>{selectedSource.id} / REFERENCE</span>
          </div>
          <Badge
            tone={
              selectedSource.relation === "contradicts" ? "warning" : "cyan"
            }
          >
            {selectedSource.relation === "contradicts"
              ? "Contradictory material"
              : "Illustrative evidence"}
          </Badge>
          <h2>{selectedSource.title}</h2>
          <p className="inspector-publisher">{selectedSource.publisher}</p>
          <blockquote>{selectedSource.excerpt}</blockquote>
          <a
            className="source-link"
            href={selectedSource.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            Open original reference
            <ExternalLink size={14} />
          </a>
          <div className="metadata-list">
            <div>
              <span>Reference ID</span>
              <code>{selectedSource.id}</code>
            </div>
            <div>
              <span>Fixture date</span>
              <span>{selectedSource.date}</span>
            </div>
            <div>
              <span>Source type</span>
              <span>{selectedSource.type}</span>
            </div>
            <div>
              <span>Quality category</span>
              <span>{selectedSource.quality}</span>
            </div>
            <div>
              <span>Live verification</span>
              <span>Not performed</span>
            </div>
          </div>
          <details className="quality-details">
            <summary>How evidence is described</summary>
            <p>
              Primary reference means a first-party reference link. It does not
              verify the fictional assertion. All passages and case
              relationships are demonstration material.
            </p>
          </details>
          <Button
            variant="secondary"
            onClick={() =>
              followup(
                `Cross-check the claim in ${selectedSource.id}: ${selectedSource.title}`,
              )
            }
          >
            <FileSearch size={15} />
            Investigate further
          </Button>
        </>
      ) : (
        <>
          <div className="inspector-empty">
            <div className="reticle">
              <FileSearch size={27} />
            </div>
            <h3>Follow the evidence.</h3>
            <p>
              Select a source, citation or entity to inspect its context and
              supporting material.
            </p>
          </div>
          <div className="inspector-guide">
            <div>
              <Link2 size={16} />
              <span>
                Original references
                <small>Trace every finding to its source</small>
              </span>
            </div>
            <div>
              <ShieldCheck size={16} />
              <span>
                Transparent evidence
                <small>Criteria, limitations and conflicts</small>
              </span>
            </div>
            <div>
              <Network size={16} />
              <span>
                Connected context<small>Relationships backed by evidence</small>
              </span>
            </div>
          </div>
        </>
      )}
      <div className="inspector-foot">
        <LockKeyhole size={13} />
        {demo
          ? "Demonstration material only"
          : liveContent
            ? "Private evidence · unverified content"
            : "No research services connected"}
      </div>
    </aside>
  );

  function composer(compact = false) {
    return (
      <div
        className={`composer ${compact ? "composer-compact" : ""}`}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          addFiles(e.dataTransfer.files);
        }}
      >
        <label
          className="sr-only"
          htmlFor={compact ? "workspace-query" : "research-query"}
        >
          Research question or combined inputs
        </label>
        <textarea
          ref={composerRef}
          id={compact ? "workspace-query" : "research-query"}
          placeholder={
            compact
              ? "Ask a follow-up question or add a source…"
              : "Ask a question. Connect the dots."
          }
          value={query}
          maxLength={4000}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              startDemo();
            }
          }}
        />
        {attachments.length > 0 && (
          <div className="attachments">
            {attachments.map((f, i) => (
              <span key={`${f.name}-${i}`}>
                <Paperclip size={13} />
                {f.name}
                <button
                  aria-label={`Remove ${f.name}`}
                  onClick={() =>
                    setAttachments((v) => v.filter((_, n) => n !== i))
                  }
                >
                  <X size={13} />
                </button>
              </span>
            ))}
          </div>
        )}
        {query && (
          <div className="input-hints">
            {detectInputs(query).map((t) => (
              <span key={t}>{t}</span>
            ))}
          </div>
        )}
        <div className="composer-toolbar">
          <div className="composer-tools">
            {!(publicSearch && !demo) && (
              <Button
                variant="ghost"
                size="icon"
                aria-label="Attach local files"
                onClick={() => fileInput.current?.click()}
              >
                <Paperclip size={18} />
              </Button>
            )}
            <span className="toolbar-rule" />
            {publicSearch && !demo ? (
              <span className="select-with-icon">
                <Globe2 size={15} /> English Wikipedia
              </span>
            ) : (
              <>
                <label className="select-with-icon">
                  <Globe2 size={15} />
                  <select
                    aria-label="Research mode"
                    value={mode}
                    onChange={(e) => setMode(e.target.value)}
                  >
                    {modes.map((m) => (
                      <option key={m}>{m}</option>
                    ))}
                  </select>
                </label>
                <Button
                  variant="ghost"
                  className={advanced ? "is-selected" : ""}
                  aria-label="Advanced research controls"
                  onClick={() => setAdvanced((v) => !v)}
                >
                  <SlidersHorizontal size={16} />
                  <span className="desktop-label">Controls</span>
                </Button>
              </>
            )}
          </div>
          <Button
            onClick={startDemo}
            disabled={liveSearchLoading}
            aria-label={
              publicSearch && !demo
                ? "Run live Wikipedia search"
                : "Run demonstration research"
            }
          >
            <span>{liveSearchLoading ? "Searching…" : "Investigate"}</span>
            <Search size={16} />
          </Button>
        </div>
        {advanced && (
          <div className="advanced-controls">
            <div className="control-header">
              <span>Research configuration</span>
              <Badge>
                {demo ? "Demo configuration" : "Unverified sources"}
              </Badge>
            </div>
            <div className="filter-fields">
              <label>
                From
                <input
                  type="date"
                  value={dateFrom}
                  onChange={(e) => setDateFrom(e.target.value)}
                />
              </label>
              <label>
                Until
                <input
                  type="date"
                  value={dateTo}
                  onChange={(e) => setDateTo(e.target.value)}
                />
              </label>
              <label>
                Research depth
                <select
                  value={depth}
                  onChange={(e) => setDepth(e.target.value)}
                >
                  <option>Quick</option>
                  <option>Balanced</option>
                  <option>Deep</option>
                </select>
              </label>
            </div>
            <div className="platform-grid">
              {platforms.map((p) => (
                <label key={p}>
                  <input
                    type="checkbox"
                    checked={chosen.includes(p)}
                    onChange={() =>
                      setChosen((v) =>
                        v.includes(p) ? v.filter((x) => x !== p) : [...v, p],
                      )
                    }
                  />
                  <span>
                    {p}
                    <small>Not connected</small>
                  </span>
                </label>
              ))}
            </div>
            <p className="fine-print">
              Selection configures the prototype only. No connector is verified
              or connected.
            </p>
          </div>
        )}
      </div>
    );
  }
  const notice = message && (
    <div className="notice" role="status">
      <ShieldCheck size={16} />
      <span>{message}</span>
      <button aria-label="Dismiss notice" onClick={() => setMessage("")}>
        <X size={15} />
      </button>
    </div>
  );

  function sourceRows(list: Source[]) {
    return (
      <div className="source-list">
        {list.map((s, i) => (
          <article
            className={`source-row ${selectedSource?.id === s.id ? "selected" : ""}`}
            key={s.id}
          >
            <button className="source-main" onClick={() => pickSource(s)}>
              <div className="source-eyebrow">
                <span className="source-favicon">
                  {s.type === "GitHub" ? (
                    <Network size={14} />
                  ) : s.type === "Social" ? (
                    <MessageSquare size={14} />
                  ) : (
                    <Globe2 size={14} />
                  )}
                </span>
                <span>{s.publisher}</span>
                <code>{s.id}</code>
                <span className="source-date">{s.date}</span>
              </div>
              <h3>{s.title}</h3>
              <p>{s.excerpt}</p>
              <div className="source-tags">
                <Badge>{s.type}</Badge>
                <Badge
                  tone={s.relation === "contradicts" ? "warning" : "neutral"}
                >
                  {s.relation === "contradicts" ? "Counterpoint" : s.quality}
                </Badge>
                <span>Demonstration</span>
              </div>
            </button>
            <span className="source-rank">
              {String(i + 1).padStart(2, "0")}
            </span>
            <a
              className="source-external"
              aria-label={`Open reference ${s.id}`}
              href={s.url}
              target="_blank"
              rel="noopener noreferrer"
            >
              <ExternalLink size={15} />
            </a>
          </article>
        ))}
      </div>
    );
  }

  function report() {
    return (
      <article className="report-document">
        <div className="report-kicker">
          <Badge tone="cyan">DEMONSTRATION REPORT</Badge>
          <span>36 sec fixture · 6 reference records</span>
        </div>
        <h1>
          The architecture of
          <br />
          connected research.
        </h1>
        <p className="report-deck">
          An illustrative investigation into discovery, evidence and the limits
          of coverage.
        </p>
        <div className="report-byline">
          <span>
            <Aperture size={16} />
            Lattice research studio
          </span>
          <span>Fictional case / v1.0</span>
        </div>
        <div className="report-warning">
          This report contains synthetic claims. Reference URLs are real
          contextual resources, not proof of this fictional case.
        </div>
        <div className="report-actions">
          <Button
            variant="secondary"
            onClick={() => {
              setSaved((v) => !v);
              setMessage(
                saved
                  ? "Demo report removed from saved research."
                  : "Demo report saved for this session.",
              );
            }}
          >
            <Bookmark size={15} />
            {saved ? "Saved" : "Save report"}
          </Button>
          <label className="export-control">
            <Download size={15} />
            <select
              aria-label="Export demonstration report"
              defaultValue=""
              onChange={(e) => {
                if (e.target.value === "print") window.print();
                else exportReport(e.target.value);
                e.target.value = "";
              }}
            >
              <option value="" disabled>
                Export report
              </option>
              <option value="md">Markdown</option>
              <option value="json">JSON</option>
              <option value="csv">CSV</option>
              <option value="print">Print / Save as PDF</option>
            </select>
          </label>
        </div>
        <h2>Executive overview</h2>
        <p>
          In this fictional exercise, Project Atlas brings public-source
          discovery and evidence provenance into one modular workflow. The case
          illustrates how a research workspace can distinguish an assertion from
          its supporting material.{" "}
          <button className="citation" onClick={() => pickSource(sources[0])}>
            S01
          </button>{" "}
          <button className="citation" onClick={() => pickSource(sources[1])}>
            S02
          </button>
        </p>
        <h2>Discovery is only the beginning</h2>
        <p>
          The demonstration architecture separates finding a reference from
          extracting a passage and validating a claim. Its evidence ledger
          preserves the context behind each conclusion. These are invented case
          details for interaction review.{" "}
          <button className="citation" onClick={() => pickSource(sources[4])}>
            S05
          </button>
        </p>
        <div className="pullquote">
          A source link makes a finding traceable.
          <br />
          It does not make the finding true.
        </div>
        <h2>Where the evidence disagrees</h2>
        <p>
          The fictional counterpoint questions whether Atlas covers the range of
          sources suggested by the opening brief. The claim remains disputed;
          this exercise does not resolve it.{" "}
          <button className="citation" onClick={() => pickSource(sources[3])}>
            S04
          </button>
        </p>
        <h2>Open questions</h2>
        <ul>
          <li>Which operations have been independently tested?</li>
          <li>What does the observed source sample leave out?</li>
          <li>Can each cited passage support the exact assertion?</li>
        </ul>
        <h2>Reference material</h2>
        {sources.map((s) => (
          <button
            className="report-reference"
            key={s.id}
            onClick={() => pickSource(s)}
          >
            <code>{s.id}</code>
            <span>
              {s.title}
              <small>{s.url}</small>
            </span>
            <ExternalLink size={14} />
          </button>
        ))}
      </article>
    );
  }

  function resultsView() {
    if (!demo)
      return (
        <Empty
          title="Your evidence starts here"
          action={
            <Button
              variant="secondary"
              onClick={() => {
                setDemo(true);
                go("workspace");
              }}
            >
              Explore the demonstration
            </Button>
          }
        >
          No verified research service is connected. Results, sources and
          reports will appear only after actual research is available.
        </Empty>
      );
    if (tab === "Graph")
      return (
        <Graph
          onSelect={pickEntity}
          onEvidence={(id) => pickSource(sources.find((s) => s.id === id)!)}
          reducedMotion={motionReduced}
        />
      );
    if (tab === "Analytics") return <Analytics />;
    if (tab === "Report") return report();
    if (tab === "Images")
      return <ImageWorkbench key={String(demo)} allowDemo={demo} />;
    if (tab === "Geography")
      return (
        <Empty icon={Globe2} title="No geographic evidence available">
          No verified locations or licensed map source are connected. A
          geographic view appears only when source-backed location data is
          available.
        </Empty>
      );
    if (tab === "Timeline")
      return (
        <section className="content-section">
          <div className="section-heading">
            <h2>Chronological context</h2>
            <Badge>Fixture dates</Badge>
          </div>
          <div className="timeline">
            {[...sources].reverse().map((s) => (
              <button key={s.id} onClick={() => pickSource(s)}>
                <time>{s.date}</time>
                <span className="timeline-dot" />
                <div>
                  <Badge>{s.type}</Badge>
                  <h3>{s.title}</h3>
                  <p>
                    {s.publisher} · Demonstration reference {s.id}
                  </p>
                </div>
              </button>
            ))}
          </div>
        </section>
      );
    if (tab === "Overview")
      return (
        <>
          <div className="case-overview">
            <div className="overview-heading">
              <span className="eyebrow">INVESTIGATION BRIEF</span>
              <Badge tone="cyan">Demonstration case</Badge>
            </div>
            <h2>
              Understanding the systems
              <br />
              behind connected research.
            </h2>
            <p>
              A fictional landscape study of public discovery, evidence
              infrastructure and the questions that remain unanswered.
            </p>
            <div className="case-facts">
              <div>
                <strong>06</strong>
                <span>Reference records</span>
              </div>
              <div>
                <strong>05</strong>
                <span>Visible entities</span>
              </div>
              <div>
                <strong>01</strong>
                <span>Unresolved counterpoint</span>
              </div>
            </div>
          </div>
          <div className="findings-section">
            <div className="section-heading">
              <h2>Key findings</h2>
              <Button variant="ghost" onClick={() => setTab("Report")}>
                Read report
                <ChevronRight size={15} />
              </Button>
            </div>
            {[
              {
                title: "A modular research workflow",
                text: "Discovery, extraction and provenance are separate layers in the fictional architecture.",
                source: sources[1],
              },
              {
                title: "Evidence with inspectable context",
                text: "Every illustrative assertion carries a reference ID and a visible limitation.",
                source: sources[4],
              },
              {
                title: "Coverage is still disputed",
                text: "The fictional counterpoint questions the breadth of the investigation.",
                source: sources[3],
              },
            ].map((f, i) => (
              <button
                className="finding-row"
                key={f.title}
                onClick={() => pickSource(f.source)}
              >
                <span className="finding-number">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <div>
                  <h3>{f.title}</h3>
                  <p>{f.text}</p>
                </div>
                <Badge tone={i === 2 ? "warning" : "neutral"}>
                  {f.source.id}
                </Badge>
              </button>
            ))}
          </div>
          <div className="section-heading padded">
            <h2>Selected reference material</h2>
            <Button variant="ghost" onClick={() => setTab("Sources")}>
              View all
              <ChevronRight size={15} />
            </Button>
          </div>
          {sourceRows(sources.slice(0, 3))}
        </>
      );
    const list =
      tab === "Social"
        ? filteredSources.filter((s) => s.type === "Social")
        : tab === "News"
          ? filteredSources.filter((s) => s.type === "News")
          : filteredSources;
    return (
      <>
        <div className="result-filter">
          <label>
            <Search size={16} />
            <input
              aria-label="Filter source results"
              value={searchFilter}
              placeholder="Filter reference material…"
              onChange={(e) => setSearchFilter(e.target.value)}
            />
          </label>
          <select
            aria-label="Source type filter"
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
          >
            {["All types", "Web", "GitHub", "Social", "News", "Academic"].map(
              (t) => (
                <option key={t}>{t}</option>
              ),
            )}
          </select>
          <select
            aria-label="Sort sources"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
          >
            <option>Relevance</option>
            <option>Newest</option>
            <option>Oldest</option>
          </select>
        </div>
        <div className="result-count">
          <span>
            {list.length} demonstration reference{list.length !== 1 ? "s" : ""}
          </span>
          <span>Not live research</span>
        </div>
        {tab === "Evidence" && (
          <div className="inline-note">
            Evidence quality is descriptive: first-party references, available
            context and conflicts. No numeric truth score is assigned.
          </div>
        )}
        {list.length ? (
          sourceRows(list)
        ) : (
          <Empty
            title="No matching references"
            action={
              <Button
                variant="secondary"
                onClick={() => {
                  setSearchFilter("");
                  setTypeFilter("All types");
                  setDateFrom("");
                  setDateTo("");
                }}
              >
                Clear filters
              </Button>
            }
          >
            Try another source type, phrase or date range.
          </Empty>
        )}
      </>
    );
  }

  function mainContent() {
    if (liveContent) return liveContent(screen);
    if (
      publicSearch &&
      !demo &&
      screen === "results" &&
      liveSearchResult
    )
      return (
        <section className="public-search-results" id="main-content">
          <div className="eyebrow">LIVE SEARCH · ENGLISH WIKIPEDIA</div>
          <div className="public-search-heading">
            <div>
              <h1>Results for “{liveSearchResult.query}”</h1>
              <p>
                {liveSearchResult.results.length} article matches · retrieved{" "}
                {new Date(liveSearchResult.retrieved_at).toLocaleString()}
              </p>
            </div>
            <Button variant="secondary" onClick={() => go("home")}>
              New search
            </Button>
          </div>
          <p className="public-search-scope">
            These are live English Wikipedia matches and article extracts, not
            an AI-written answer. Open each source to verify details.
          </p>
          {liveSearchResult.results.length ? (
            liveSearchResult.results.map((result, index) => (
              <article className="public-search-result" key={result.id}>
                <div className="eyebrow">SOURCE {index + 1} · WIKIPEDIA</div>
                <h2>
                  <a href={result.url} target="_blank" rel="noreferrer">
                    {result.title}
                  </a>
                </h2>
                <p>{result.extract}</p>
                <a href={result.url} target="_blank" rel="noreferrer">
                  Open source <ExternalLink size={13} />
                </a>
              </article>
            ))
          ) : (
            <Empty title="No matching articles">
              Try a different phrase or a more specific topic.
            </Empty>
          )}
        </section>
      );
    if (screen === "home")
      return (
        <div className="home">
          <div className="home-topline">
            <span>
              <Compass size={14} />
              YOUR NEXT QUESTION STARTS HERE
            </span>
            <span className="mono">RESEARCH / DISCOVER / UNDERSTAND</span>
          </div>
          <section className="hero">
            <div className="hero-emblem">
              <Aperture size={32} strokeWidth={1.25} />
            </div>
            <div className="eyebrow">UNIVERSAL RESEARCH & INTELLIGENCE</div>
            <h1>
              Beyond the search.
              <br />
              <span>Into the evidence.</span>
            </h1>
            <p>
              One workspace to explore ideas, trace connections,
              <br className="desktop-label" /> and turn information into
              understanding.
            </p>
            {composer()}
            <div className="composer-footnote">
              <span>
                <LockKeyhole size={12} />
                {publicSearch && !demo
                ? "Live Wikipedia search · no AI synthesis"
                  : "Local prototype · no live research"}
              </span>
              <span>
                Enter to investigate <kbd>↵</kbd>
              </span>
            </div>
            {publicSearch && !demo ? (
              <p className="inline-note">
                Queries are sent to the English Wikipedia API. Don’t enter
                private or sensitive information.
              </p>
            ) : (
              <div className="quick-modes">
              {[
                { label: "Deep research", value: modes[1], icon: Telescope },
                {
                  label: "Explore a company",
                  value: modes[4],
                  icon: LayoutDashboard,
                },
                { label: "Analyze an image", value: modes[3], icon: ImageIcon },
                { label: "Trace a protocol", value: modes[5], icon: Wallet },
              ].map((m) => (
                <button
                  key={m.label}
                  onClick={() => {
                    setMode(m.value);
                    if (m.value === modes[3]) go("image");
                    else composerRef.current?.focus();
                  }}
                >
                  <m.icon size={14} />
                  {m.label}
                </button>
              ))}
              </div>
            )}
          </section>
          <section className="home-lower">
            <div className="section-heading">
              <h2>Pick up a thread</h2>
              <span className="micro">A CASE FOR INTERFACE EXPLORATION</span>
            </div>
            {demo ? (
              <button className="recent-case" onClick={() => go("workspace")}>
                <div className="case-art">
                  <Network size={27} />
                </div>
                <div>
                  <div className="recent-case-title">
                    The open research infrastructure landscape
                    <ChevronRight size={16} />
                  </div>
                  <p>
                    Discovery, provenance, and the shape of connected knowledge.
                  </p>
                  <span className="case-meta">
                    DEMONSTRATION CASE<span>6 references</span>
                    <span>1 counterpoint</span>
                  </span>
                </div>
              </button>
            ) : (
              <p className="inline-note">
                {publicSearch
                  ? "Searches use the public English Wikipedia index and are not stored by Lattice. Do not enter private information."
                  : "Your investigations will appear here. No production research has been created."}
              </p>
            )}
            <div className="source-status-row">
              <span>Source readiness</span>
              <div>
                <Globe2 size={15} />
                <Network size={15} />
                <BookOpen size={15} />
                <Radio size={15} />
                <span>
                  {publicSearch && !demo
                    ? "Wikipedia live search"
                    : "0 verified connectors"}
                </span>
              </div>
              <button
                onClick={() => {
                  setAdvanced(true);
                  composerRef.current?.focus();
                }}
              >
                Inspect sources
                <ChevronRight size={14} />
              </button>
            </div>
          </section>
          <footer className="home-footer">
            <span>Built around evidence. Designed for inquiry.</span>
            <span>LATTICE / INTERFACE STUDY 01</span>
          </footer>
        </div>
      );
    if (["workspace", "results", "graph", "report"].includes(screen))
      return (
        <div className="investigation">
          <div className="investigation-heading">
            <div className="breadcrumb">
              <button onClick={() => go("home")}>Research</button>
              <ChevronRight size={13} />
              <span>Investigation</span>
            </div>
            <div className="title-actions">
              <h1>{demo ? caseTitle : "New investigation"}</h1>
              <div>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Save demonstration investigation"
                  disabled={!demo}
                  onClick={() => setSaved((v) => !v)}
                >
                  <Bookmark size={17} fill={saved ? "currentColor" : "none"} />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Focus research view"
                  onClick={() => setFocus((v) => !v)}
                >
                  <Maximize2 size={17} />
                </Button>
              </div>
            </div>
            <div className="investigation-meta">
              <Badge tone="cyan">
                {demo ? "Demonstration" : "Production preview"}
              </Badge>
              <span>
                <Globe2 size={13} />
                {mode}
              </span>
              <span>
                <Clock3 size={13} />
                {demo ? "Fixed fictional case" : "Not started"}
              </span>
            </div>
            {query && (
              <p className="submitted-query">
                Your input: {query}{" "}
                <span>
                  {demo
                    ? "The demonstration below is a fixed fictional case, not an answer to this input."
                    : "No research has been executed for this input."}
                </span>
              </p>
            )}
          </div>
          <div
            className="view-tabs"
            role="navigation"
            aria-label="Investigation views"
          >
            {tabs.map((t) => (
              <button
                key={t}
                className={
                  (
                    screen === "graph"
                      ? t === "Graph"
                      : screen === "report"
                        ? t === "Report"
                        : tab === t
                  )
                    ? "active"
                    : ""
                }
                onClick={() => {
                  setTab(t);
                  if (screen === "graph" || screen === "report") {
                    go("workspace");
                  }
                }}
              >
                {t === "Graph" && <Network size={14} />} {t}
              </button>
            ))}
          </div>
          <div className="investigation-body">
            {screen === "graph" ? (
              demo ? (
                <Graph
                  onSelect={pickEntity}
                  onEvidence={(id) =>
                    pickSource(sources.find((s) => s.id === id)!)
                  }
                  reducedMotion={motionReduced}
                />
              ) : (
                resultsView()
              )
            ) : screen === "report" ? (
              demo ? (
                report()
              ) : (
                resultsView()
              )
            ) : (
              resultsView()
            )}
          </div>
          <div className="followup-composer">{composer(true)}</div>
        </div>
      );
    if (screen === "execution")
      return (
        <div className="execution-page">
          <div className="eyebrow">INVESTIGATION / EXECUTION</div>
          <div className="section-heading">
            <h1>Following the threads.</h1>
            <Badge tone="cyan">
              {demo ? "Demo event replay" : "No live events"}
            </Badge>
          </div>
          <p className="page-intro">{query || caseTitle}</p>
          {!demo ? (
            <Empty title="No execution service connected">
              Production progress will be driven by durable backend events. No
              events are simulated in this view.
            </Empty>
          ) : (
            <>
              <div className="execution-summary">
                <div className="execution-orbit">
                  <Aperture size={32} />
                </div>
                <div>
                  <span className="eyebrow">
                    {runState.replaceAll("_", " ")}
                  </span>
                  <h2>
                    {runState === "completed"
                      ? "Evidence ready for review"
                      : runState === "cancelled"
                        ? "Demonstration cancelled"
                        : runState === "waiting_quota"
                          ? "Waiting for eligible free capacity"
                          : runState === "failed"
                            ? "Connector unavailable"
                            : runState === "partial"
                              ? "Partial demonstration results"
                              : "An inspectable research process"}
                  </h2>
                  <p>
                    Simulated fixture time{" "}
                    <code>{step >= 0 ? trace[step].time : "00:00"}</code> ·{" "}
                    {step >= 0 ? trace[step].ids.length : 0} demonstration
                    references
                  </p>
                </div>
              </div>
              <div className="execution-controls">
                <Button
                  variant="secondary"
                  disabled={
                    step >= trace.length - 1 || runState === "cancelled"
                  }
                  onClick={() => {
                    setStep((v) => Math.min(v + 1, trace.length - 1));
                    setRunState(null);
                    setReplay(false);
                  }}
                >
                  <Plus size={14} />
                  Next demo event
                </Button>
                <Button
                  variant="ghost"
                  disabled={motionReduced || step >= trace.length - 1}
                  onClick={() => {
                    setRunState(null);
                    setReplay((v) => !v);
                  }}
                >
                  {replay ? <Pause size={14} /> : <Play size={14} />}{" "}
                  {replay ? "Pause" : "Replay"}
                </Button>
                <Button
                  variant="ghost"
                  onClick={() => {
                    setReplay(false);
                    setRunState("cancelled");
                  }}
                >
                  <Square size={13} />
                  Cancel
                </Button>
                <Button
                  variant="ghost"
                  aria-label="Restart demonstration"
                  onClick={() => {
                    setStep(-1);
                    setRunState("idle");
                    setReplay(false);
                  }}
                >
                  <RotateCcw size={15} />
                </Button>
                <select
                  aria-label="Preview research state"
                  value={runState}
                  onChange={(e) => {
                    setReplay(false);
                    setRunState(e.target.value);
                  }}
                >
                  {[
                    "idle",
                    "planning",
                    "searching",
                    "extracting",
                    "analyzing",
                    "writing",
                    "completed",
                    "waiting_quota",
                    "partial",
                    "failed",
                    "cancelled",
                  ].map((s) => (
                    <option key={s} value={s}>
                      {s.replaceAll("_", " ")}
                    </option>
                  ))}
                </select>
              </div>
              {["waiting_quota", "partial", "failed", "cancelled"].includes(
                runState,
              ) && (
                <div className="inline-note">
                  {runState === "waiting_quota"
                    ? "Demonstration state: no paid fallback is permitted. Collected fixture evidence remains inspectable."
                    : `Demonstration ${runState} state. This is not a live operational incident.`}
                </div>
              )}
              <div
                className="execution-log"
                role="log"
                aria-label="Demonstration research events"
              >
                {trace.map((event, i) => (
                  <div
                    key={event.stage}
                    className={`trace-row ${i <= step ? "revealed" : "pending"}`}
                  >
                    <div className="trace-track">
                      <span>
                        {i <= step ? <Check size={13} /> : <Minus size={12} />}
                      </span>
                    </div>
                    <div>
                      <span className="trace-stage">{event.stage}</span>
                      <h3>{event.title}</h3>
                      <p>
                        {i <= step
                          ? event.detail
                          : "Awaiting demonstration event"}
                      </p>
                      {i <= step && event.ids.length > 0 && (
                        <div className="trace-sources">
                          {event.ids.map((id) => (
                            <button
                              key={id}
                              onClick={() =>
                                pickSource(sources.find((s) => s.id === id)!)
                              }
                            >
                              {id}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                    <time>{i <= step ? event.time : "—"}</time>
                  </div>
                ))}
              </div>
              <div className="execution-bottom">
                <span>
                  <ShieldCheck size={15} />
                  No real connector or model was called.
                </span>
                <Button
                  onClick={() => {
                    setTab("Sources");
                    go("results");
                  }}
                >
                  Inspect demonstration results
                  <ChevronRight size={15} />
                </Button>
              </div>
            </>
          )}
        </div>
      );
    if (screen === "image")
      return <ImageWorkbench key={String(demo)} allowDemo={demo} />;
    if (["history", "saved", "collections"].includes(screen))
      return (
        <div className="standard-page">
          <div className="eyebrow">YOUR RESEARCH LIBRARY</div>
          <div className="section-heading">
            <h1>{screenNames[screen]}</h1>
            {screen === "collections" && (
              <Button
                variant="secondary"
                onClick={() => {
                  setCollection((v) => !v);
                  setMessage(
                    collection
                      ? "Demo collection removed."
                      : "Demo collection created for this session.",
                  );
                }}
              >
                <Plus size={15} />
                {collection ? "Remove collection" : "New demo collection"}
              </Button>
            )}
          </div>
          <p className="page-intro">
            {screen === "history"
              ? "Return to a question. Keep the context."
              : screen === "saved"
                ? "The investigations you want to keep close."
                : "Give related investigations a shared context."}
          </p>
          <div className="library-search">
            <Search size={16} />
            <input
              aria-label="Search research history"
              placeholder="Search investigations…"
              value={historyFilter}
              onChange={(e) => setHistoryFilter(e.target.value)}
            />
          </div>
          {demo &&
          (screen === "history" ||
            (screen === "saved" && saved) ||
            (screen === "collections" && collection)) &&
          caseTitle.toLowerCase().includes(historyFilter.toLowerCase()) ? (
            <div className="library-list">
              <div className="library-label">
                {screen === "collections"
                  ? "RESEARCH INFRASTRUCTURE / DEMO COLLECTION"
                  : "DEMONSTRATION INVESTIGATIONS"}
              </div>
              <div className="library-row">
                <button
                  onClick={() => {
                    setTab("Overview");
                    go("workspace");
                  }}
                >
                  <FileSearch size={22} />
                  <span>
                    <strong>{caseTitle}</strong>
                    <small>
                      Fictional case · 6 reference records · No live research
                    </small>
                  </span>
                </button>
                <Badge tone="cyan">Demonstration</Badge>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={
                    saved
                      ? "Unsave demonstration report"
                      : "Save demonstration report"
                  }
                  onClick={() => setSaved((v) => !v)}
                >
                  {saved ? <Trash2 size={16} /> : <Bookmark size={16} />}
                </Button>
              </div>
            </div>
          ) : (
            <Empty
              icon={screen === "collections" ? FolderClosed : Bookmark}
              title={
                historyFilter
                  ? "No matching investigations"
                  : screen === "saved"
                    ? "Keep a useful thread"
                    : "A clean research slate"
              }
              action={
                <Button variant="secondary" onClick={() => go("home")}>
                  New investigation
                </Button>
              }
            >
              {historyFilter
                ? "Try a different phrase."
                : "No records in this view. Demo records stay separate from production research."}
            </Empty>
          )}
        </div>
      );
    if (screen === "monitoring")
      return (
        <div className="standard-page">
          <div className="eyebrow">STAY WITH THE STORY</div>
          <h1>Monitoring</h1>
          <Empty
            icon={Radio}
            title="A signal needs a connected source"
            action={
              <Button variant="secondary" onClick={() => go("providers")}>
                Inspect infrastructure
              </Button>
            }
          >
            Scheduled research is not connected in this frontend phase. No
            background searches, keyword alerts or monitoring jobs are running.
          </Empty>
        </div>
      );
    if (screen === "providers")
      return (
        <div className="standard-page provider-page">
          <div className="eyebrow">AI INFRASTRUCTURE</div>
          <div className="section-heading">
            <h1>Intelligence, within limits.</h1>
            <Badge tone="cyan">
              <LockKeyhole size={12} />
              Zero-cost mode
            </Badge>
          </div>
          <p className="page-intro">
            Know what powers your research. Keep the boundaries explicit.
          </p>
          <div className="infrastructure-status">
            <div>
              <ShieldCheck size={22} />
              <span>
                <strong>No providers connected</strong>
                <small>
                  Health, model availability, limits and token usage are
                  unknown.
                </small>
              </span>
            </div>
            <span className="mono">0 VERIFIED MODELS</span>
          </div>
          <div className="settings-section">
            <div className="section-heading">
              <h2>Provider registry</h2>
              <span className="micro">PLANNING STATUS / NOT LIVE HEALTH</span>
            </div>
            {providerRecords.map((p) => (
              <div className="provider-row" key={p.name}>
                <span className="provider-monogram">{p.initial}</span>
                <div>
                  <h3>{p.name}</h3>
                  <p>{p.reason}</p>
                </div>
                <Badge tone={p.tier === "Free candidate" ? "cyan" : "neutral"}>
                  {p.tier}
                </Badge>
                <span className="provider-health">Not connected</span>
              </div>
            ))}
          </div>
          <div className="settings-section">
            <h2>Research budget</h2>
            <p>
              Local configuration preview. No tokens have been consumed or
              reserved.
            </p>
            <div className="budget-fields">
              {(
                [
                  { key: "calls", label: "Maximum model calls", max: 24 },
                  { key: "pages", label: "Maximum source pages", max: 30 },
                  { key: "tokens", label: "Input token ceiling", max: 120000 },
                ] as const
              ).map((b) => (
                <label key={b.key}>
                  {b.label}
                  <input
                    type="number"
                    min={1}
                    max={b.max}
                    value={budgets[b.key]}
                    onChange={(e) =>
                      setBudgets((v) => ({
                        ...v,
                        [b.key]: Math.max(
                          1,
                          Math.min(b.max, Number(e.target.value) || 1),
                        ),
                      }))
                    }
                  />
                </label>
              ))}
            </div>
            <div className="policy-row">
              <LockKeyhole size={16} />
              <div>
                <strong>Paid inference is never selected automatically</strong>
                <p>
                  Unknown pricing or entitlement blocks a route. No account is
                  verified in this prototype.
                </p>
              </div>
              <Badge>Locked on</Badge>
            </div>
          </div>
          <div className="settings-section">
            <h2>Fallback priority</h2>
            <p>
              Review the intended order. All routes remain disabled until
              independently verified.
            </p>
            <div className="priority-list">
              {priority.map((p, i) => (
                <div key={p}>
                  <code>{i + 1}</code>
                  <span>{p}</span>
                  <Button
                    variant="ghost"
                    size="small"
                    disabled={i === 0}
                    onClick={() =>
                      setPriority((v) => {
                        const n = [...v];
                        [n[i - 1], n[i]] = [n[i], n[i - 1]];
                        return n;
                      })
                    }
                  >
                    Move earlier
                  </Button>
                </div>
              ))}
            </div>
          </div>
          <div className="settings-section">
            <h2>Bring your own key</h2>
            <p>
              Key entry is unavailable until an authenticated, encrypted
              server-side credential endpoint exists. Do not paste secrets into
              this prototype.
            </p>
            <Button variant="secondary" disabled>
              <LockKeyhole size={15} />
              Server endpoint required
            </Button>
          </div>
          <div className="settings-section">
            <h2>Usage dashboard</h2>
            <div className="usage-empty">
              <span>
                Tokens used<strong>Unknown</strong>
              </span>
              <span>
                Provider health<strong>Not checked</strong>
              </span>
              <span>
                Rate limits<strong>Not verified</strong>
              </span>
              <span>
                Paid fallback<strong>Disabled</strong>
              </span>
            </div>
          </div>
        </div>
      );
    return (
      <div className="standard-page">
        <div className="eyebrow">MAKE ROOM FOR YOUR PROCESS</div>
        <h1>Workspace settings</h1>
        <p className="page-intro">
          A quieter workspace. A clearer line of inquiry.
        </p>
        <div className="settings-section">
          <h2>Appearance</h2>
          <div className="preference-row">
            <div>
              <strong>Color theme</strong>
              <p>Choose the surface that suits your environment.</p>
            </div>
            <div className="segmented">
              <button
                className={theme === "dark" ? "active" : ""}
                onClick={() => setTheme("dark")}
              >
                <Moon size={15} />
                Dark
              </button>
              <button
                className={theme === "light" ? "active" : ""}
                onClick={() => setTheme("light")}
              >
                <Sun size={15} />
                Light
              </button>
            </div>
          </div>
          <div className="preference-row">
            <div>
              <strong>Information density</strong>
              <p>Adjust spacing in source lists and metadata.</p>
            </div>
            <select
              aria-label="Information density"
              value={density}
              onChange={(e) => setDensity(e.target.value)}
            >
              <option>Comfortable</option>
              <option>Compact</option>
            </select>
          </div>
          <div className="preference-row">
            <div>
              <strong>Reduce motion</strong>
              <p>
                Disable decorative transitions and automatic event replay.
                System preferences are also respected.
              </p>
            </div>
            <input
              type="checkbox"
              aria-label="Reduce motion"
              checked={reduced}
              onChange={(e) => {
                setReduced(e.target.checked);
                if (e.target.checked) setReplay(false);
              }}
            />
          </div>
        </div>
        <div className="settings-section">
          <h2>Data and privacy</h2>
          <p>
            Only appearance preferences are saved locally. Questions,
            attachments, fictional saved items and provider configuration stay
            in session memory. No research service receives your inputs.
          </p>
          <div className="preference-row">
            <div>
              <strong>Demonstration workspace</strong>
              <p>Switch off to inspect empty production states.</p>
            </div>
            <input
              type="checkbox"
              aria-label="Demonstration workspace"
              checked={demo}
              onChange={(e) => {
                setDemo(e.target.checked);
                setSelectedSource(null);
                setSelectedEntity(null);
                setReplay(false);
              }}
            />
          </div>
          <div className="settings-actions">
            <Button onClick={savePrefs}>Save preferences</Button>
            <Button
              variant="secondary"
              onClick={() => {
                localStorage.removeItem("lattice.preferences.v1");
                setTheme("dark");
                setDensity("Comfortable");
                setReduced(false);
                setMessage("Appearance preferences reset.");
              }}
            >
              <RotateCcw size={15} />
              Reset preferences
            </Button>
          </div>
        </div>
        <div className="settings-section">
          <h2>About this interface</h2>
          <p>
            Lattice / Universal Research & Intelligence Engine
            <br />
            Phase 2 — frontend design prototype. Backend integrations await
            design approval.
          </p>
        </div>
      </div>
    );
  }

  const center = (
    <main
      ref={mainRef}
      id="main-content"
      className="main-content"
      tabIndex={-1}
    >
      {notice}
      {mainContent()}
    </main>
  );
  return (
    <div className={`app ${focus ? "focus-mode" : ""}`}>
      <a href="#main-content" className="skip-link">
        Skip to research workspace
      </a>
      <input
        ref={fileInput}
        type="file"
        className="sr-only"
        aria-label="Local research attachments"
        multiple
        accept="image/png,image/jpeg,image/webp,application/pdf,text/plain"
        onChange={(e) => {
          addFiles(e.target.files);
          e.target.value = "";
        }}
      />
      <header className="app-header">
        <div className="brand-group">
          <Button
            variant="ghost"
            size="icon"
            className="mobile-menu"
            aria-label="Open navigation"
            onClick={() => navDialog.current?.showModal()}
          >
            <Menu size={19} />
          </Button>
          <button
            className="brand"
            onClick={() => go("home")}
            aria-label="Lattice home"
          >
            <Aperture size={25} strokeWidth={1.5} />
            <span>LATTICE</span>
          </button>
          <span className="brand-divider" />
          <span className="brand-subtitle">RESEARCH & INTELLIGENCE</span>
        </div>
        <div className="header-actions">
          <Badge tone="cyan">
            {liveContent
              ? "PRIVATE WORKSPACE"
              : publicSearch && !demo
                ? "LIVE SEARCH"
                : "INTERFACE PREVIEW"}
          </Badge>
          {!liveContent && (
            <a className="btn btn-secondary" href="/account/">
              Sign in
            </a>
          )}
          <button
            className="command-trigger"
            aria-label="Open command palette"
            onClick={() => setCommandOpen(true)}
          >
            <Search size={14} />
            <span>Quick command</span>
            <kbd>⌘ K</kbd>
          </button>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Toggle color theme"
            onClick={() => setTheme((v) => (v === "dark" ? "light" : "dark"))}
          >
            {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
          </Button>
        </div>
      </header>
      <div className="demo-banner">
        <span>
          <span className="demo-lozenge" />
          {liveContent
            ? "Private research workspace"
            : publicSearch && !demo
              ? "Live Wikipedia search"
            : demo
              ? "Demonstration workspace"
              : "Production preview · no backend connected"}
          <span className="demo-banner-detail">
            {liveContent
              ? "Owned sources · AI requires verified free-only access. Public collection is unavailable."
              : publicSearch && !demo
                ? "Search queries go to English Wikipedia. Results are live article matches, not AI-generated research."
              : demo
                ? "Synthetic case material. No live searches or AI calls."
                : "No results, metrics or progress are simulated."}
          </span>
        </span>
        {!liveContent && (
          <button
            onClick={() => {
              setDemo((v) => !v);
              setLiveSearchResult(null);
              setAttachments([]);
              setScreen("home");
              location.hash = "home";
              setSelectedSource(null);
              setSelectedEntity(null);
              setReplay(false);
            }}
          >
            {demo
              ? publicSearch
                ? "Use live search"
                : "View empty production state"
              : "Explore demonstration"}
            <ChevronRight size={13} />
          </button>
        )}
      </div>
      <div className="shell-toolbar">
        <span className="micro">{screenNames[screen]}</span>
        <div>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Toggle navigation panel"
            onClick={() => setLeftVisible((v) => !v)}
          >
            <PanelLeftClose size={15} />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Toggle evidence panel"
            onClick={() => {
              if (window.matchMedia("(max-width: 1000px)").matches)
                evidenceDialog.current?.showModal();
              else setRightVisible((v) => !v);
            }}
          >
            <PanelRightClose size={15} />
          </Button>
          {focus && (
            <Button
              variant="ghost"
              size="small"
              onClick={() => setFocus(false)}
            >
              Exit focus view
            </Button>
          )}
        </div>
      </div>
      {!mobile ? (
        <div className="desktop-shell">
          <Group orientation="horizontal" id="research-panels">
            {leftVisible && !focus && (
              <>
                <Panel
                  id="navigation"
                  defaultSize="18%"
                  minSize="185px"
                  maxSize="28%"
                >
                  {sidebar}
                </Panel>
                <Separator
                  className="resize-handle"
                  aria-label="Resize navigation panel"
                />
              </>
            )}
            <Panel id="workspace" defaultSize="60%" minSize="360px">
              {center}
            </Panel>
            {rightVisible && !focus && (
              <>
                <Separator
                  className="resize-handle inspector-splitter"
                  aria-label="Resize evidence panel"
                />
                <Panel
                  id="evidence"
                  defaultSize="22%"
                  minSize="250px"
                  maxSize="40%"
                  className="desktop-inspector"
                >
                  {inspector}
                </Panel>
              </>
            )}
          </Group>
        </div>
      ) : (
        <div className="mobile-shell">{center}</div>
      )}
      <dialog ref={navDialog} className="navigation-dialog">
        <Button
          variant="ghost"
          size="icon"
          className="drawer-close"
          aria-label="Close navigation"
          onClick={() => navDialog.current?.close()}
        >
          <X size={18} />
        </Button>
        {sidebar}
      </dialog>
      <dialog ref={evidenceDialog} className="evidence-dialog">
        {inspector}
      </dialog>
      <Command.Dialog
        open={commandOpen}
        onOpenChange={setCommandOpen}
        label="Global command menu"
      >
        <div className="command-input-row">
          <Search size={19} />
          <Command.Input placeholder="Where do you want to go?" />
          <Button
            variant="ghost"
            size="small"
            aria-label="Close command palette"
            onClick={() => setCommandOpen(false)}
          >
            Esc
          </Button>
        </div>
        <Command.List>
          <Command.Empty>
            {liveMode
              ? "No matching commands."
              : "No matching commands or demonstration reports."}
          </Command.Empty>
          <Command.Group heading="WORKSPACE">
            {(Object.keys(screenNames) as Screen[]).map((s) => (
              <Command.Item key={s} onSelect={() => go(s)}>
                <Compass size={16} />
                {screenNames[s]}
                <ChevronRight size={14} />
              </Command.Item>
            ))}
          </Command.Group>
          <Command.Group heading="RESEARCH MODES">
            {modes.map((m) => (
              <Command.Item
                key={m}
                disabled={liveMode && m !== modes[0]}
                onSelect={() => {
                  setMode(m);
                  go(m === modes[3] ? "image" : "home");
                }}
              >
                <Globe2 size={16} />
                {m}
                {liveMode && m !== modes[0] && " · unavailable"}
              </Command.Item>
            ))}
          </Command.Group>
          <Command.Group heading="PREFERENCES">
            <Command.Item
              onSelect={() => {
                setTheme((v) => (v === "dark" ? "light" : "dark"));
                setCommandOpen(false);
              }}
            >
              <Sun size={16} />
              Change theme
            </Command.Item>
            <Command.Item
              disabled={liveMode}
              onSelect={() => {
                setAdvanced(true);
                go("home");
              }}
            >
              <Filter size={16} />
              {liveMode
                ? "Platform selection unavailable · uploads only"
                : "Select platforms"}
            </Command.Item>
          </Command.Group>
          {demo && (
            <Command.Group heading="DEMONSTRATION REPORTS">
              <Command.Item onSelect={() => go("report")}>
                <FileText size={16} />
                {caseTitle}
              </Command.Item>
            </Command.Group>
          )}
        </Command.List>
        <div className="command-footer">
          <span>↑ ↓ Navigate</span>
          <span>Enter Select</span>
          <span>Esc Close</span>
        </div>
      </Command.Dialog>
    </div>
  );
}

function ImageWorkbench({ allowDemo }: { allowDemo: boolean }) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [sample, setSample] = useState(false);
  const [error, setError] = useState("");
  const [active, setActive] = useState("Overview");
  const [dimensions, setDimensions] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const objectUrl = useRef("");
  useEffect(
    () => () => {
      if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
    },
    [],
  );
  function receive(files: FileList | null) {
    const f = files?.[0];
    if (!f) return;
    if (
      !["image/png", "image/jpeg", "image/webp"].includes(f.type) ||
      f.size > 10 * 1024 * 1024
    ) {
      setError("Choose a PNG, JPEG or WebP image under 10 MB.");
      return;
    }
    if (objectUrl.current) URL.revokeObjectURL(objectUrl.current);
    objectUrl.current = URL.createObjectURL(f);
    setPreview(objectUrl.current);
    setFile(f);
    setSample(false);
    setDimensions("");
    setError("");
  }
  const hasImage = sample || Boolean(file);
  return (
    <div className="image-workbench standard-page">
      <div className="eyebrow">IMAGE INTELLIGENCE</div>
      <div className="section-heading">
        <h1>Look closer.</h1>
        <Badge>{sample ? "Demonstration image" : "Local preview only"}</Badge>
      </div>
      <p className="page-intro">
        An image is a starting point. Evidence gives it context.
      </p>
      <input
        className="sr-only"
        type="file"
        ref={input}
        accept="image/png,image/jpeg,image/webp"
        aria-label="Upload image for local preview"
        onChange={(e) => {
          receive(e.target.files);
          e.target.value = "";
        }}
      />
      {error && (
        <div role="alert" className="notice">
          {error}
        </div>
      )}
      <div className={`image-layout ${hasImage ? "has-image" : ""}`}>
        <div
          className="image-preview"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            receive(e.dataTransfer.files);
          }}
        >
          {hasImage ? (
            <>
              <div className="image-preview-toolbar">
                <span>{sample ? "lattice-field-note.svg" : file?.name}</span>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Remove image"
                  onClick={() => {
                    if (objectUrl.current)
                      URL.revokeObjectURL(objectUrl.current);
                    objectUrl.current = "";
                    setFile(null);
                    setPreview("");
                    setSample(false);
                    setDimensions("");
                  }}
                >
                  <X size={16} />
                </Button>
              </div>
              {/* Local blob or owned sample only; no external image requests. */}
              <Image
                unoptimized
                width={900}
                height={1120}
                src={
                  sample
                    ? "/demo-field-note.svg"
                    : preview || "/demo-field-note.svg"
                }
                alt={
                  sample
                    ? "Owned demonstration illustration: Lattice research field note with geometric mountain and evidence grid"
                    : "Uploaded image, local preview only"
                }
                onLoad={(e) =>
                  setDimensions(
                    `${e.currentTarget.naturalWidth} × ${e.currentTarget.naturalHeight}`,
                  )
                }
              />
              <div className="image-preview-footer">
                <span>{dimensions || "Reading local dimensions"}</span>
                <span>
                  {sample
                    ? "Owned SVG illustration"
                    : `${((file?.size || 0) / 1024).toFixed(1)} KB`}
                </span>
              </div>
            </>
          ) : (
            <div className="upload-prompt">
              <div className="upload-grid-icon">
                <ImageIcon size={31} strokeWidth={1} />
              </div>
              <h2>Bring an image into focus.</h2>
              <p>
                Drop a file here, or choose one from your device.
                <br />
                PNG, JPG or WebP · up to 10 MB
              </p>
              <Button onClick={() => input.current?.click()}>
                <Upload size={16} />
                Choose image
              </Button>
              <button
                className="text-button"
                disabled={!allowDemo}
                onClick={() => {
                  setSample(true);
                  setDimensions("");
                }}
              >
                Explore the demonstration image
              </button>
              <small>
                Files stay in this browser session. No upload service is
                connected.
              </small>
            </div>
          )}
        </div>
        <div className="image-evidence">
          <div className="view-tabs">
            {["Overview", "OCR", "Objects", "Metadata", "Sources"].map((t) => (
              <button
                key={t}
                className={active === t ? "active" : ""}
                onClick={() => setActive(t)}
              >
                {t}
              </button>
            ))}
          </div>
          {!hasImage ? (
            <div className="image-evidence-empty">
              <FileSearch size={25} />
              <h3>Context will appear here</h3>
              <p>
                Select an image to review available local metadata and
                capability status.
              </p>
            </div>
          ) : active === "Metadata" ? (
            <div className="image-info">
              <h3>Available local metadata</h3>
              <div className="metadata-list">
                <div>
                  <span>Filename</span>
                  <span>{sample ? "demo-field-note.svg" : file?.name}</span>
                </div>
                <div>
                  <span>Type</span>
                  <span>{sample ? "image/svg+xml" : file?.type}</span>
                </div>
                <div>
                  <span>Dimensions</span>
                  <span>{dimensions || "—"}</span>
                </div>
                <div>
                  <span>Bytes</span>
                  <span>{sample ? "Owned local asset" : file?.size}</span>
                </div>
                <div>
                  <span>EXIF / location</span>
                  <span>Not extracted</span>
                </div>
              </div>
            </div>
          ) : sample && active === "OCR" ? (
            <div className="image-info">
              <Badge tone="cyan">Prewritten demonstration</Badge>
              <h3>Illustrative text layer</h3>
              <blockquote>
                LATTICE
                <br />
                FIELD NOTES / RESEARCH IN CONTEXT
              </blockquote>
              <p>
                This text was authored with the sample illustration. No OCR
                engine was called.
              </p>
            </div>
          ) : sample && active === "Sources" ? (
            <div className="image-info">
              <Badge>Owned illustration</Badge>
              <h3>Source provenance</h3>
              <p>
                Created as an SVG asset for this prototype. No reverse image
                search, related-image discovery or external source matching has
                been performed.
              </p>
            </div>
          ) : (
            <div className="image-info">
              <h3>
                {active === "Objects"
                  ? "Detection is not connected"
                  : "Capability readiness"}
              </h3>
              {[
                "OCR text extraction",
                "Object and logo detection",
                "Landmark analysis",
                "Reverse image search",
                "Related public images",
              ].map((c) => (
                <div className="capability-row" key={c}>
                  <span>{c}</span>
                  <Badge>Not connected</Badge>
                </div>
              ))}
              <p>
                Local preview does not imply image analysis. Unknown-person
                facial identification is not supported.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
