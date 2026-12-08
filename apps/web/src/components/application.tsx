"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  QueryClient,
  QueryClientProvider,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import {
  Activity,
  Aperture,
  Bookmark,
  Check,
  FileSearch,
  LockKeyhole,
  Plus,
  Search,
  ShieldCheck,
  Upload,
} from "lucide-react";
import IntelligenceApp from "./intelligence-app";
import { Button } from "./ui/button";
import {
  api,
  ApiError,
  finished,
  uploadFile,
  type Connector,
  type Evidence,
  type Investigation,
  type Job,
  type Preferences,
  type ResearchEvent,
  type Session,
  type StoredFile,
} from "@/lib/api";

export default function Application() {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            retry: (n, e) =>
              !(e instanceof ApiError && e.status < 500) && n < 2,
            refetchOnWindowFocus: true,
          },
          mutations: { retry: false },
        },
      }),
  );
  return (
    <QueryClientProvider client={client}>
      <Gate />
    </QueryClientProvider>
  );
}

function Gate() {
  const cache = useQueryClient();
  const [active, setActive] = useState<Investigation | null>(null);
  const [focusedEvidence, setFocusedEvidence] = useState<Evidence | null>(null);
  const session = useQuery({
    queryKey: ["session"],
    queryFn: () => api<Session>("/session"),
    retry: false,
    refetchInterval: 60000,
  });
  if (session.isPending)
    return (
      <div className="auth-page">
        <Activity className="spin" />
        <p>Restoring your private workspace…</p>
      </div>
    );
  if (
    !session.data ||
    (session.error instanceof ApiError && session.error.status === 401)
  )
    return (
      <AuthForm
        unavailable={
          session.error &&
          !(session.error instanceof ApiError && session.error.status === 401)
            ? session.error.message
            : undefined
        }
        onSuccess={() => {
          setActive(null);
          setFocusedEvidence(null);
          cache.removeQueries({
            predicate: (q) => q.queryKey[0] !== "session",
          });
          return cache.invalidateQueries({ queryKey: ["session"] });
        }}
      />
    );
  return (
    <IntelligenceApp
      accountName={session.data.profile.display_name}
      livePreferences={session.data.profile.preferences}
      liveInspector={
        focusedEvidence && (
          <article className="live-evidence">
            <div className="eyebrow">UPLOADED SOURCE</div>
            <h2>Evidence details</h2>
            <span className="badge">{focusedEvidence.verification_status}</span>
            <p>{focusedEvidence.content}</p>
            <small>
              Retrieved{" "}
              {new Date(focusedEvidence.retrieved_at).toLocaleString()}
            </small>
            <code>SHA-256 {focusedEvidence.content_hash}</code>
            <small>Original upload: {focusedEvidence.provenance.file_id}</small>
            <p>Author and publication date are unavailable.</p>
          </article>
        )
      }
      liveContent={(screen) => (
        <Workspace
          key={session.data.profile.id}
          screen={screen}
          session={session.data}
          active={active}
          setActive={(value) => {
            setActive(value);
            setFocusedEvidence(null);
          }}
          onInspect={setFocusedEvidence}
        />
      )}
    />
  );
}

export function AuthForm({
  onSuccess,
  unavailable,
}: {
  onSuccess: () => void;
  unavailable?: string;
}) {
  const [signup, setSignup] = useState(false);
  const [notice, setNotice] = useState("");
  const mutation = useMutation({
    mutationFn: (data: {
      email: string;
      password: string;
      display_name: string;
    }) =>
      api<{ authenticated?: boolean; email_confirmation_required?: boolean }>(
        signup ? "/auth/signup" : "/auth/login",
        { method: "POST", body: JSON.stringify(data) },
      ),
    onSuccess: (data) => {
      if (data.email_confirmation_required)
        setNotice("Check your email to confirm your account, then sign in.");
      else onSuccess();
    },
  });
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setNotice("");
    const form = new FormData(e.currentTarget);
    mutation.mutate({
      email: String(form.get("email")),
      password: String(form.get("password")),
      display_name: String(form.get("display_name") || "Researcher"),
    });
  }
  return (
    <main className="auth-page">
      <Link className="brand" href="/">
        <Aperture size={28} /> LATTICE
      </Link>
      <section className="auth-card">
        <div className="eyebrow">PRIVATE RESEARCH WORKSPACE</div>
        <h1>{signup ? "Start with a question." : "Return to the evidence."}</h1>
        <p>Sign in to your personal research environment.</p>
        <form onSubmit={submit}>
          {signup && (
            <label>
              Display name
              <input
                name="display_name"
                required
                maxLength={100}
                autoComplete="name"
              />
            </label>
          )}
          <label>
            Email
            <input name="email" type="email" required autoComplete="email" />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              required
              minLength={12}
              maxLength={128}
              autoComplete={signup ? "new-password" : "current-password"}
            />
          </label>
          <small>Use at least 12 characters.</small>
          <Button type="submit" disabled={mutation.isPending}>
            {mutation.isPending
              ? "Connecting…"
              : signup
                ? "Create account"
                : "Sign in"}
          </Button>
        </form>
        {(mutation.error || unavailable) && (
          <p role="alert" className="live-error">
            {mutation.error?.message || unavailable}
          </p>
        )}
        {notice && <p role="status">{notice}</p>}
        <Button
          variant="ghost"
          onClick={() => {
            setSignup(!signup);
            mutation.reset();
          }}
        >
          {signup
            ? "Already have an account? Sign in"
            : "Create a private account"}
        </Button>
        <div className="auth-note">
          <LockKeyhole size={14} /> Email sign-in · your personal research
          workspace.
        </div>
        <a href="/demo/">Explore the labeled interface demonstration</a>
      </section>
    </main>
  );
}

function Workspace({
  screen,
  session,
  active,
  setActive,
  onInspect,
}: {
  screen: string;
  session: Session;
  active: Investigation | null;
  setActive: (value: Investigation | null) => void;
  onInspect: (value: Evidence) => void;
}) {
  const cache = useQueryClient();
  const workspace = session.workspaces[0]?.id;
  const [query, setQuery] = useState("");
  const [fileIds, setFileIds] = useState<string[]>([]);
  const [progress, setProgress] = useState<number | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [prefs, setPrefs] = useState<Preferences>(session.profile.preferences);
  const [name, setName] = useState(session.profile.display_name);
  const history = useQuery({
    queryKey: ["investigations"],
    queryFn: () => api<Investigation[]>("/investigations"),
    refetchInterval: 5000,
  });
  const files = useQuery({
    queryKey: ["files"],
    queryFn: () => api<StoredFile[]>("/files"),
  });
  const connectors = useQuery({
    queryKey: ["connectors"],
    queryFn: () => api<Connector[]>("/connectors"),
  });
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => api<{ status: string; auth_mode: string }>("/health"),
    refetchInterval: 60000,
  });
  const job = useQuery({
    queryKey: ["job", active?.job.id],
    queryFn: () => api<Job>(`/jobs/${active!.job.id}`),
    enabled: !!active,
    refetchInterval: (q) => (finished(q.state.data?.status) ? false : 1500),
  });
  // Fetch full bounded history on reconnect; sequence IDs deduplicate and server cursors support large streams.
  const events = useQuery({
    queryKey: ["events", active?.job.id, job.data?.status],
    queryFn: async () => {
      let cursor = 0;
      const rows: ResearchEvent[] = [];
      for (let page = 0; page < 20; page++) {
        const data = await api<{
          events: ResearchEvent[];
          cursor: number;
          has_more: boolean;
        }>(`/jobs/${active!.job.id}/events?after=${cursor}&limit=200`);
        rows.push(...data.events);
        cursor = data.cursor;
        if (!data.has_more) break;
      }
      return rows;
    },
    enabled: !!active,
    refetchInterval: finished(job.data?.status) ? false : 1500,
  });
  const evidence = useQuery({
    queryKey: ["evidence", active?.id, job.data?.status],
    queryFn: () =>
      api<Evidence[]>(`/evidence?limit=100&job_id=${active!.job.id}`),
    enabled: !!active,
    refetchInterval: finished(job.data?.status) ? false : 3000,
  });
  const reports = useQuery({
    queryKey: ["reports", active?.id, job.data?.status],
    queryFn: () =>
      api<
        {
          id: string;
          body: {
            evidence_ids: string[];
            limitations: string[];
            synthesis: null;
          };
        }[]
      >(`/reports?investigation_id=${active!.id}`),
    enabled: !!active && finished(job.data?.status),
  });
  const create = useMutation({
    mutationFn: () =>
      api<{ investigation: Omit<Investigation, "job">; job: Job }>(
        "/investigations",
        {
          method: "POST",
          headers: { "Idempotency-Key": crypto.randomUUID() },
          body: JSON.stringify({
            workspace_id: workspace,
            title: query.slice(0, 200) || "Uploaded evidence",
            request: {
              inputs: [
                ...(query.trim()
                  ? [{ kind: "text", value: query.trim() }]
                  : []),
                ...fileIds.map((id) => ({
                  kind: files.data
                    ?.find((f) => f.id === id)
                    ?.mime_type.startsWith("image/")
                    ? "image"
                    : "document",
                  file_id: id,
                })),
              ],
              platforms: ["uploads"],
            },
          }),
        },
        session.csrf_token,
      ),
    onSuccess: (data) => {
      setActive({ ...data.investigation, job: data.job });
      setNotice("Research queued. Waiting for the research service.");
      void cache.invalidateQueries({ queryKey: ["investigations"] });
      location.hash = "execution";
    },
  });
  async function mutate(path: string, method: string, body?: unknown) {
    setError("");
    try {
      await api(
        path,
        {
          method,
          ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
        },
        session.csrf_token,
      );
      await cache.invalidateQueries();
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    }
  }
  useEffect(() => {
    document.documentElement.dataset.theme = prefs.theme || "dark";
    document.documentElement.dataset.density = prefs.density || "Comfortable";
    document.documentElement.dataset.reduced = String(
      prefs.reduced_motion || false,
    );
  }, [prefs]);
  async function upload(file?: File) {
    if (!file) return;
    setProgress(0);
    setError("");
    try {
      const result = await uploadFile(
        file,
        workspace,
        session.csrf_token,
        setProgress,
      );
      setFileIds((ids) => [...ids, result.id]);
      await cache.invalidateQueries({ queryKey: ["files"] });
      setNotice("Upload stored privately. Select it as research evidence.");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setProgress(null);
    }
  }
  const shownEvidenceIds = new Set(
    (events.data || [])
      .filter((e) => e.event_type === "source_extracted")
      .map((e) => e.payload.evidence_id),
  );
  const selectedEvidence =
    evidence.data?.filter((e) => shownEvidenceIds.has(e.id)) || [];
  const status = job.data || active?.job;
  const historyScreen = ["history", "saved", "collections"].includes(screen);
  const workScreen = [
    "workspace",
    "execution",
    "results",
    "report",
    "graph",
  ].includes(screen);
  return (
    <div className="live-workspace">
      {(error ||
        create.error ||
        history.error ||
        job.error ||
        events.error) && (
        <div role="alert" className="live-error">
          {error ||
            create.error?.message ||
            history.error?.message ||
            job.error?.message ||
            events.error?.message}
        </div>
      )}
      {notice && (
        <div role="status" className="live-notice">
          {notice}
        </div>
      )}
      {screen === "home" && (
        <div className="home">
          <div className="home-topline">
            <span>
              <ShieldCheck size={14} /> YOUR PRIVATE RESEARCH ENVIRONMENT
            </span>
            <span className="mono">
              {health.data?.status === "ok"
                ? "API CONNECTED"
                : "CHECKING CONNECTION"}
            </span>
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
              Start with your own sources.
              <br />
              Trace every finding to its original evidence.
            </p>
            <form
              className="composer live-composer"
              onSubmit={(e) => {
                e.preventDefault();
                create.mutate();
              }}
            >
              <label className="sr-only" htmlFor="research-query">
                Research question
              </label>
              <textarea
                id="research-query"
                placeholder="Ask a question about your uploaded evidence…"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                maxLength={4000}
              />
              <div className="composer-bottom">
                <span className="badge badge-cyan">OWNED UPLOADS</span>
                <Button
                  type="submit"
                  disabled={
                    create.isPending ||
                    (!query.trim() && !fileIds.length) ||
                    fileIds.length > 19
                  }
                >
                  <Search size={15} />
                  {create.isPending ? "Creating…" : "Start research"}
                </Button>
              </div>
            </form>
            <p className="composer-footnote">
              No AI calls. Public search, OCR and PDF text extraction are
              unavailable in this phase.
            </p>
          </section>
          <FilePanel
            files={files.data || []}
            selected={fileIds}
            setSelected={setFileIds}
            upload={upload}
            progress={progress}
            remove={async (id) => {
              if (await mutate(`/files/${id}`, "DELETE"))
                setFileIds((ids) => ids.filter((value) => value !== id));
            }}
            download={async (id) => {
              try {
                const result = await api<{ url: string }>(
                  `/files/${id}/access`,
                  { method: "POST" },
                  session.csrf_token,
                );
                window.location.assign(result.url);
              } catch (e) {
                setError((e as Error).message);
              }
            }}
          />
        </div>
      )}
      {historyScreen && (
        <section>
          <div className="page-heading">
            <div>
              <div className="eyebrow">PRIVATE WORKSPACE</div>
              <h1>
                {screen === "saved"
                  ? "Saved investigations"
                  : screen === "collections"
                    ? "Collections"
                    : "Research history"}
              </h1>
            </div>
          </div>
          {screen === "collections" ? (
            <Collections session={session} />
          ) : (
            <div className="live-list">
              {history.isPending && <p>Loading investigations…</p>}
              {history.data
                ?.filter((i) => screen !== "saved" || i.saved)
                .map((i) => (
                  <article className="live-row" key={i.id}>
                    <button
                      onClick={() => {
                        setActive(i);
                        location.hash = "workspace";
                      }}
                    >
                      <FileSearch size={18} />
                      <span>
                        {i.title}
                        <small>
                          {new Date(i.created_at).toLocaleString()} ·{" "}
                          {i.job.status.replaceAll("_", " ")}
                        </small>
                      </span>
                    </button>
                    <Button
                      variant="ghost"
                      aria-label={
                        i.saved ? "Unsave investigation" : "Save investigation"
                      }
                      onClick={() =>
                        mutate(`/investigations/${i.id}`, "PATCH", {
                          saved: !i.saved,
                        })
                      }
                    >
                      <Bookmark
                        size={16}
                        fill={i.saved ? "currentColor" : "none"}
                      />
                    </Button>
                  </article>
                ))}
              {!history.isPending &&
                !history.data?.some((i) => screen !== "saved" || i.saved) && (
                  <p className="empty-state">
                    No investigations yet. Create one from your own sources.
                  </p>
                )}
            </div>
          )}
        </section>
      )}
      {workScreen && (
        <section>
          <div className="page-heading">
            <div>
              <div className="eyebrow">INVESTIGATION</div>
              <h1>{active?.title || "Investigation workspace"}</h1>
            </div>
            {active && (
              <Button
                variant="secondary"
                onClick={() =>
                  mutate(`/investigations/${active.id}`, "PATCH", {
                    saved: !history.data?.find((i) => i.id === active.id)
                      ?.saved,
                  })
                }
              >
                <Bookmark size={15} />
                Save investigation
              </Button>
            )}
          </div>
          {!active ? (
            <div className="empty-state">
              <FileSearch size={28} />
              <h2>Select an investigation</h2>
              <p>Open research history or start with a question.</p>
              <Button
                onClick={() => {
                  location.hash = "history";
                }}
              >
                Open history
              </Button>
            </div>
          ) : (
            <>
              <div className="live-status">
                <Activity size={18} />
                <strong data-testid="job-status">
                  {status?.status.replaceAll("_", " ")}
                </strong>
                <span>{status?.stage.replaceAll("_", " ")}</span>
                {!finished(status?.status) && (
                  <Button
                    variant="danger"
                    size="small"
                    onClick={() =>
                      mutate(`/jobs/${active.job.id}/cancel`, "POST")
                    }
                  >
                    Cancel research
                  </Button>
                )}
                {status?.status === "failed" && (
                  <Button
                    onClick={() =>
                      mutate(`/jobs/${active.job.id}/retry`, "POST")
                    }
                  >
                    Retry research
                  </Button>
                )}
                <Button
                  variant="ghost"
                  onClick={() => {
                    void cache.invalidateQueries();
                  }}
                >
                  Refresh
                </Button>
              </div>
              <nav className="live-tabs">
                <a href="#execution">Execution</a>
                <a href="#results">Evidence</a>
                <a href="#report">Report</a>
                <a href="#graph">Graph</a>
              </nav>
              {status?.error_code && (
                <p role="alert">Research stopped: {status.error_code}</p>
              )}
              {screen === "graph" ? (
                <div className="empty-state">
                  <h2>Entity extraction unavailable</h2>
                  <p>
                    No inferred entities or relationships are generated in Phase
                    3.
                  </p>
                </div>
              ) : screen === "report" ? (
                <div className="live-card">
                  <h2>Evidence manifest</h2>
                  <p>
                    Deterministic index of collected evidence. Generative
                    synthesis is unavailable.
                  </p>
                  {reports.data?.map((r) => (
                    <div key={r.id}>
                      <p>{r.body.evidence_ids.length} evidence records</p>
                      <ul>
                        {r.body.limitations.map((s, i) => (
                          <li key={i}>{s}</li>
                        ))}
                      </ul>
                      <Button
                        onClick={() => {
                          const url = URL.createObjectURL(
                            new Blob([JSON.stringify(r, null, 2)], {
                              type: "application/json",
                            }),
                          );
                          const a = document.createElement("a");
                          a.href = url;
                          a.download = "evidence-manifest.json";
                          a.click();
                          URL.revokeObjectURL(url);
                        }}
                      >
                        Export manifest
                      </Button>
                    </div>
                  ))}
                  {!reports.data?.length && <p>No report is available yet.</p>}
                </div>
              ) : (
                <div className="live-grid">
                  <section className="live-card">
                    <h2>Research events</h2>
                    <p>
                      Recorded research activity · updates resume when you
                      reconnect.
                    </p>
                    <ol className="live-events">
                      {events.data?.map((e) => (
                        <li key={e.id}>
                          <span className="mono">
                            {String(e.sequence).padStart(2, "0")}
                          </span>
                          <div>
                            <strong>{e.event_type.replaceAll("_", " ")}</strong>
                            <small>
                              {new Date(e.created_at).toLocaleTimeString()}
                            </small>
                          </div>
                          <Check size={14} />
                        </li>
                      ))}
                    </ol>
                    {events.isError && (
                      <p>
                        Connection interrupted. Retrying; committed events
                        remain available.
                      </p>
                    )}
                  </section>
                  <section className="live-card">
                    <h2>Source evidence</h2>
                    {selectedEvidence.map((e) => (
                      <article className="live-evidence" key={e.id}>
                        <span className="badge">{e.verification_status}</span>
                        <p>{e.content}</p>
                        <small>
                          Retrieved {new Date(e.retrieved_at).toLocaleString()}
                        </small>
                        <code>SHA-256 {e.content_hash}</code>
                        <small>Original upload: {e.provenance.file_id}</small>
                        <Button
                          variant="ghost"
                          size="small"
                          onClick={() => onInspect(e)}
                        >
                          Inspect source
                        </Button>
                      </article>
                    ))}
                    {!selectedEvidence.length && (
                      <p>No extracted evidence is available.</p>
                    )}
                  </section>
                </div>
              )}
              {!!status?.limitations.length && (
                <div className="live-card">
                  <h3>Capability limitations</h3>
                  <ul>
                    {status.limitations.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}
        </section>
      )}
      {screen === "settings" && (
        <section className="live-card">
          <div className="eyebrow">ACCOUNT & WORKSPACE</div>
          <h1>Workspace settings</h1>
          <p>{session.profile.email}</p>
          <form
            className="live-settings"
            onSubmit={async (e) => {
              e.preventDefault();
              if (!(await mutate("/profile", "PATCH", { display_name: name })))
                return;
              const saved = await mutate("/settings", "PUT", {
                theme: prefs.theme || "dark",
                density: prefs.density || "Comfortable",
                reduced_motion: prefs.reduced_motion || false,
                language: prefs.language || "en",
              });
              if (saved) setNotice("Settings saved to your private profile.");
            }}
          >
            <label>
              Display name
              <input
                required
                maxLength={100}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label>
              Theme
              <select
                value={prefs.theme || "dark"}
                onChange={(e) =>
                  setPrefs({
                    ...prefs,
                    theme: e.target.value as "dark" | "light",
                  })
                }
              >
                <option value="dark">Dark</option>
                <option value="light">Light</option>
              </select>
            </label>
            <label>
              Density
              <select
                value={prefs.density || "Comfortable"}
                onChange={(e) =>
                  setPrefs({
                    ...prefs,
                    density: e.target.value as "Comfortable" | "Compact",
                  })
                }
              >
                <option>Comfortable</option>
                <option>Compact</option>
              </select>
            </label>
            <label className="live-check">
              <input
                type="checkbox"
                checked={prefs.reduced_motion || false}
                onChange={(e) =>
                  setPrefs({ ...prefs, reduced_motion: e.target.checked })
                }
              />
              Reduce motion
            </label>
            <Button type="submit">Save settings</Button>
          </form>
          <Button
            variant="ghost"
            onClick={async () => {
              if (await mutate("/auth/logout", "POST")) {
                cache.clear();
                location.reload();
              }
            }}
          >
            Sign out
          </Button>
        </section>
      )}
      {screen === "providers" && (
        <section>
          <div className="page-heading">
            <div>
              <div className="eyebrow">CONNECTOR & PROVIDER REGISTRY</div>
              <h1>Research infrastructure</h1>
            </div>
          </div>
          <div className="live-card">
            <ShieldCheck />
            <h2>Zero-cost mode enforced</h2>
            <p>
              AI models are unavailable. Research uses your own source files. No
              inference charges are incurred.
            </p>
          </div>
          {connectors.data?.map((c) => (
            <article className="live-card" key={c.id}>
              <h2>
                {c.id} <span className="badge">{c.availability}</span>
              </h2>
              <p>{c.operations.join(" · ") || "No operations enabled"}</p>
              <ul>
                {c.limitations.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </article>
          ))}
        </section>
      )}
      {["monitoring", "image"].includes(screen) && (
        <div className="empty-state">
          <FileSearch size={28} />
          <h2>
            {screen === "image" ? "Image intelligence" : "Scheduled monitoring"}{" "}
            unavailable
          </h2>
          <p>
            {screen === "image"
              ? "Images can be privately uploaded. OCR, recognition and reverse image collection await future integration."
              : "No scheduled collection runs in Phase 3."}
          </p>
          <Button
            onClick={() => {
              location.hash = "home";
            }}
          >
            Return to research
          </Button>
        </div>
      )}
    </div>
  );
}

function FilePanel({
  files,
  selected,
  setSelected,
  upload,
  progress,
  remove,
  download,
}: {
  files: StoredFile[];
  selected: string[];
  setSelected: (value: string[]) => void;
  upload: (file?: File) => void;
  progress: number | null;
  remove: (id: string) => void;
  download: (id: string) => void;
}) {
  return (
    <section className="live-card">
      <div className="live-section-heading">
        <h2>Private source library</h2>
        <label className="btn btn-secondary">
          <Upload size={15} />
          Upload source
          <input
            className="sr-only"
            type="file"
            aria-label="Upload source"
            accept=".txt,.csv,.json,.pdf,.png,.jpg,.jpeg,.webp"
            disabled={progress !== null}
            onChange={(e) => {
              void upload(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
        </label>
      </div>
      <p>
        Up to 10 MiB · UTF-8 text, CSV, JSON, PDF and images · 30-day retention
      </p>
      {progress !== null && (
        <div role="status">
          <progress value={progress} max={100} />
          <span>
            {progress}% transferred
            {progress === 100 ? " · validating and storing…" : ""}
          </span>
        </div>
      )}
      {files.map((f) => (
        <div className="live-row" key={f.id}>
          <label className="live-check">
            <input
              type="checkbox"
              checked={selected.includes(f.id)}
              disabled={f.state !== "ready"}
              onChange={(e) =>
                setSelected(
                  e.target.checked
                    ? [...selected, f.id]
                    : selected.filter((id) => id !== f.id),
                )
              }
            />
            <span>
              {f.filename}
              <small>
                {f.size_bytes.toLocaleString()} bytes · {f.state}
              </small>
            </span>
          </label>
          <div>
            <Button variant="ghost" size="small" onClick={() => download(f.id)}>
              Download
            </Button>
            <Button variant="ghost" size="small" onClick={() => remove(f.id)}>
              Delete
            </Button>
          </div>
        </div>
      ))}
      {!files.length && (
        <p>No files uploaded. Add a source to begin evidence extraction.</p>
      )}
    </section>
  );
}

function Collections({ session }: { session: Session }) {
  const cache = useQueryClient();
  const [name, setName] = useState("");
  const rows = useQuery({
    queryKey: ["collections"],
    queryFn: () => api<{ id: string; name: string }[]>("/collections"),
  });
  const create = useMutation({
    mutationFn: () =>
      api(
        "/collections",
        {
          method: "POST",
          body: JSON.stringify({
            workspace_id: session.workspaces[0].id,
            name,
          }),
        },
        session.csrf_token,
      ),
    onSuccess: () => {
      setName("");
      void cache.invalidateQueries({ queryKey: ["collections"] });
    },
  });
  return (
    <div className="live-card">
      <form
        className="live-inline"
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
      >
        <label>
          Collection name
          <input
            required
            maxLength={120}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <Button type="submit" disabled={create.isPending}>
          <Plus size={15} />
          Create collection
        </Button>
      </form>
      {create.error && <p role="alert">{create.error.message}</p>}
      {rows.data?.map((r) => (
        <div className="live-row" key={r.id}>
          {r.name}
        </div>
      ))}
      <p>
        Adding investigations to collections is unavailable. Use Saved research
        to keep investigations.
      </p>
    </div>
  );
}
