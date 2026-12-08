"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  KeyRound,
  ShieldCheck,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { api, type Investigation, type Session } from "@/lib/api";
import { Button } from "./ui/button";

type Preferences = {
  enabled: boolean;
  priority: number;
  model_ids: string[];
  data_consent: boolean;
  key_source: "byok" | "application";
  zero_cost: true;
};
type Provider = {
  id: string;
  name: string;
  cost_status: string;
  limitation: string;
  configured: boolean;
  suffix: string | null;
  application_capacity_configured: boolean;
  status: string;
  tested_at: string | null;
  configuration: Preferences;
};
type Model = {
  id: string;
  provider: string;
  display_name: string;
  family: string | null;
  context_window: number | null;
  max_output_tokens: number | null;
  capabilities: Record<string, boolean | null>;
  pricing: Record<string, string | null>;
  free_status: string;
  blocked_reason: string | null;
  last_verification_at: string | null;
};
type Attempt = {
  id: string;
  provider: string;
  model: string;
  status: string;
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
  usage_source: string;
  reserved_input_estimate: number;
  reserved_output_limit: number;
  latency_ms: number | null;
  error_category: string | null;
};
type Catalog = {
  providers: Provider[];
  models: Model[];
  usage: Attempt[];
  zero_cost: true;
};
type AITask = {
  id: string;
  task: string;
  job_id: string;
  status: string;
  result: Record<string, unknown> | null;
  error_code: string | null;
  cache_hit: boolean;
  created_at: string;
  attempts?: Attempt[];
};
type Budget = {
  model_calls: number;
  total_tokens: number;
  max_output_tokens: number;
  max_attempts: number;
  reasoning_iterations: number;
  timeout_seconds: number;
  fallback_enabled: boolean;
  cache_ttl_seconds: number;
  zero_cost: true;
};
const done = (status: string) =>
  ["succeeded", "failed", "cancelled", "unavailable"].includes(status);
const unknown = (value: number | null | undefined) =>
  value == null ? "Unknown" : value.toLocaleString();
const tasks = [
  "query_understanding",
  "search_queries",
  "research_plan",
  "keywords",
  "entities",
  "classification",
  "relevance",
  "summarization",
  "comparison",
  "contradictions",
  "document_analysis",
  "reasoning",
  "report",
  "embedding",
];

export default function AIControlCenter({ session }: { session: Session }) {
  const workspace = session.workspaces[0].id;
  const cache = useQueryClient();
  const [selected, setSelected] = useState("gemini");
  const [job, setJob] = useState("");
  const [active, setActive] = useState<string | null>(null);
  const catalog = useQuery({
    queryKey: ["ai-catalog", workspace],
    queryFn: () => api<Catalog>(`/ai/providers?workspace_id=${workspace}`),
    refetchInterval: 15000,
  });
  const history = useQuery({
    queryKey: ["investigations"],
    queryFn: () => api<Investigation[]>("/investigations"),
  });
  const requests = useQuery({
    queryKey: ["ai-requests", workspace],
    queryFn: () => api<AITask[]>(`/ai/requests?workspace_id=${workspace}`),
    refetchInterval: (q) =>
      q.state.data?.some((t) => !done(t.status)) ? 1500 : 15000,
  });
  const selectedJob =
    job ||
    history.data?.find((i) => i.job.status !== "cancelled")?.job.id ||
    "";
  const provider = catalog.data?.providers.find((p) => p.id === selected);
  return (
    <section className="ai-control">
      <div className="page-heading">
        <div>
          <div className="eyebrow">AI INFRASTRUCTURE</div>
          <h1>Provider control center</h1>
          <p>Choose your models. Keep your evidence and budgets in control.</p>
        </div>
        <Button
          variant="ghost"
          aria-label="Refresh provider status"
          onClick={() =>
            void cache.invalidateQueries({ queryKey: ["ai-catalog"] })
          }
        >
          <RefreshCw size={16} />
        </Button>
      </div>
      <div className="live-card ai-policy">
        <ShieldCheck />
        <div>
          <h2>Zero-cost mode is enforced</h2>
          <p>
            Only exact models approved for a verified free-only account can run.
            Paid and unknown-cost routes stay blocked. Model discovery and
            connection tests do not run inference.
          </p>
          <span className="badge badge-cyan">NO PAID FALLBACK</span>
        </div>
      </div>
      {catalog.error && (
        <p role="alert" className="live-error">
          {catalog.error.message}
        </p>
      )}
      {catalog.isPending ? (
        <p>Loading provider registry…</p>
      ) : (
        <>
          <div className="ai-provider-tabs" aria-label="AI providers">
            {catalog.data?.providers.map((p) => (
              <button
                key={p.id}
                className={p.id === selected ? "active" : ""}
                onClick={() => setSelected(p.id)}
              >
                <span>{p.name}</span>
                <small>{p.status.replaceAll("_", " ")}</small>
              </button>
            ))}
          </div>
          {provider && (
            <ProviderPanel
              key={provider.id}
              provider={provider}
              models={
                catalog.data?.models.filter((m) => m.provider === selected) ||
                []
              }
              workspace={workspace}
              csrf={session.csrf_token}
            />
          )}
        </>
      )}
      <section className="live-card">
        <h2>Research AI budget</h2>
        <label className="ai-field">
          Investigation
          <select
            aria-label="AI investigation"
            value={selectedJob}
            onChange={(e) => setJob(e.target.value)}
          >
            <option value="" disabled>
              Select an investigation
            </option>
            {history.data
              ?.filter((i) => i.job.status !== "cancelled")
              .map((i) => (
                <option key={i.job.id} value={i.job.id}>
                  {i.title}
                </option>
              ))}
          </select>
        </label>
        {selectedJob ? (
          <BudgetPanel
            key={selectedJob}
            job={selectedJob}
            csrf={session.csrf_token}
          />
        ) : (
          <p>
            Create an investigation first. Upload research works without AI
            credentials.
          </p>
        )}
      </section>
      {selectedJob && (
        <TaskPanel
          job={selectedJob}
          workspace={workspace}
          csrf={session.csrf_token}
          onCreated={setActive}
        />
      )}
      <section className="live-card">
        <h2>Recent AI requests</h2>
        {requests.error && <p role="alert">{requests.error.message}</p>}
        {!requests.data?.length && <p>No AI requests have been made.</p>}
        {requests.data?.map((r) => (
          <div className="live-row" key={r.id}>
            <button onClick={() => setActive(r.id)}>
              <Activity size={16} />
              <span>
                {r.task.replaceAll("_", " ")}
                <small>
                  {new Date(r.created_at).toLocaleString()} · {r.status}
                  {r.cache_hit ? " · cache hit" : ""}
                </small>
              </span>
            </button>
            {r.error_code && <span className="badge">{r.error_code}</span>}
          </div>
        ))}
      </section>
      {active && (
        <RequestPanel
          key={active}
          identifier={active}
          csrf={session.csrf_token}
        />
      )}
      <section className="live-card">
        <h2>Observed usage and diagnostics</h2>
        <UsageSummary workspace={workspace} />
        <p>
          Remote remaining quota: <strong>Unknown</strong>. Reservations are
          conservative local limits, not provider-reported consumption. Latency
          is shown only after an actual attempt.
        </p>
        <div className="ai-table-wrap">
          <table className="ai-table">
            <thead>
              <tr>
                <th>Provider / model</th>
                <th>Input</th>
                <th>Output</th>
                <th>Total</th>
                <th>Usage source</th>
                <th>Latency</th>
                <th>Outcome</th>
              </tr>
            </thead>
            <tbody>
              {catalog.data?.usage.map((a) => (
                <tr key={a.id}>
                  <td>
                    {a.provider}
                    <small>{a.model}</small>
                  </td>
                  <td>{unknown(a.input_tokens)}</td>
                  <td>{unknown(a.output_tokens)}</td>
                  <td>{unknown(a.total_tokens)}</td>
                  <td>
                    {a.usage_source}
                    <small>
                      Reserved ≤
                      {(
                        a.reserved_input_estimate + a.reserved_output_limit
                      ).toLocaleString()}{" "}
                      tokens
                    </small>
                  </td>
                  <td>
                    {a.latency_ms == null ? "Unknown" : `${a.latency_ms} ms`}
                  </td>
                  <td>{a.error_category || a.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!catalog.data?.usage.length && (
          <p>
            No recorded inference attempts. No usage or latency is simulated.
          </p>
        )}
      </section>
    </section>
  );
}

function UsageSummary({ workspace }: { workspace: string }) {
  const [period, setPeriod] = useState("day");
  const usage = useQuery({
    queryKey: ["ai-usage", workspace, period],
    queryFn: () =>
      api<{
        totals: {
          calls: number;
          reported_input_tokens: number | null;
          reported_output_tokens: number | null;
          reported_total_tokens: number | null;
          conservative_tokens_charged: number;
          unknown_usage_attempts: number;
          cache_hits: number;
          rate_limit_events: number;
        };
      }>(`/ai/usage?workspace_id=${workspace}&period=${period}`),
    refetchInterval: 15000,
  });
  return (
    <div>
      <label className="ai-field">
        Usage period
        <select
          aria-label="Usage period"
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
        >
          <option value="day">Today (UTC)</option>
          <option value="month">This month (UTC)</option>
        </select>
      </label>
      {usage.error && <p role="alert">{usage.error.message}</p>}
      {usage.data && (
        <div className="ai-capabilities">
          <span>{usage.data.totals.calls} attempts</span>
          <span>
            {unknown(usage.data.totals.reported_total_tokens)} reported total
            tokens
          </span>
          <span>
            {usage.data.totals.conservative_tokens_charged.toLocaleString()}{" "}
            conservatively charged tokens
          </span>
          <span>{usage.data.totals.cache_hits} cache hits</span>
          <span>
            {usage.data.totals.unknown_usage_attempts} attempts with unreported
            usage
          </span>
          <span>{usage.data.totals.rate_limit_events} rate limits</span>
        </div>
      )}
    </div>
  );
}

function ProviderPanel({
  provider,
  models,
  workspace,
  csrf,
}: {
  provider: Provider;
  models: Model[];
  workspace: string;
  csrf: string;
}) {
  const cache = useQueryClient();
  const [key, setKey] = useState("");
  const [account, setAccount] = useState("");
  const [config, setConfig] = useState(provider.configuration);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  async function perform(work: () => Promise<unknown>, message: string) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await work();
      setNotice(message);
      await cache.invalidateQueries({ queryKey: ["ai-catalog"] });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  function save(e: FormEvent) {
    e.preventDefault();
    const value = key;
    setKey("");
    void perform(
      () =>
        api(
          `/ai/providers/${provider.id}/credentials?workspace_id=${workspace}`,
          {
            method: "PUT",
            body: JSON.stringify({
              api_key: value,
              ...(account ? { account_id: account } : {}),
            }),
          },
          csrf,
        ),
      "Credential encrypted and saved. Test the connection to discover models.",
    );
  }
  return (
    <article className="live-card">
      <div className="live-section-heading">
        <h2>{provider.name}</h2>
        <span className="badge">
          {provider.cost_status.replaceAll("_", " ")}
        </span>
      </div>
      <p>{provider.limitation}</p>
      <p>
        Connection: <strong>{provider.status.replaceAll("_", " ")}</strong> ·
        Remaining remote quota: <strong>Unknown</strong>
      </p>
      {provider.tested_at && (
        <small>
          Last metadata test {new Date(provider.tested_at).toLocaleString()}
        </small>
      )}
      {provider.status !== "retired" && (
        <>
          <form className="ai-key-form" onSubmit={save}>
            <label>
              API key{" "}
              {provider.configured && (
                <small>Saved · ending {provider.suffix}</small>
              )}
              <input
                aria-label={`${provider.name} API key`}
                type="password"
                autoComplete="new-password"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                minLength={8}
                maxLength={4096}
                placeholder={
                  provider.configured
                    ? "Enter a replacement key"
                    : "Your own provider key"
                }
                required
              />
            </label>
            {provider.id === "cloudflare" && (
              <label>
                Cloudflare account ID
                <input
                  value={account}
                  onChange={(e) => setAccount(e.target.value)}
                  pattern="[a-f0-9]{32}"
                  required
                  maxLength={32}
                />
              </label>
            )}
            <Button type="submit" disabled={busy}>
              <KeyRound size={15} />
              Save credential
            </Button>
          </form>
          <div className="ai-actions">
            <Button
              variant="secondary"
              disabled={
                busy ||
                (!provider.configured &&
                  !provider.application_capacity_configured)
              }
              onClick={() =>
                void perform(
                  () =>
                    api(
                      `/ai/providers/${provider.id}/test?workspace_id=${workspace}&key_source=${config.key_source}`,
                      { method: "POST" },
                      csrf,
                    ),
                  "Catalog connection verified. Inference remains unverified until a permitted task succeeds.",
                )
              }
            >
              Test connection & discover
            </Button>
            <Button
              variant="ghost"
              disabled={busy || !provider.configured}
              onClick={() =>
                void perform(
                  () =>
                    api(
                      `/ai/providers/${provider.id}/credentials?workspace_id=${workspace}`,
                      { method: "DELETE" },
                      csrf,
                    ),
                  "Credential removed. New requests cannot use it.",
                )
              }
            >
              <Trash2 size={14} />
              Remove credential
            </Button>
          </div>
          <form
            className="ai-preferences"
            onSubmit={(e) => {
              e.preventDefault();
              void perform(
                () =>
                  api(
                    `/ai/providers/${provider.id}/configuration?workspace_id=${workspace}`,
                    { method: "PUT", body: JSON.stringify(config) },
                    csrf,
                  ),
                "Provider preferences saved.",
              );
            }}
          >
            <div className="ai-form-grid">
              <label>
                Credential source
                <select
                  value={config.key_source}
                  onChange={(e) =>
                    setConfig({
                      ...config,
                      key_source: e.target.value as "byok" | "application",
                    })
                  }
                >
                  <option value="byok">My own API key</option>
                  <option
                    value="application"
                    disabled={!provider.application_capacity_configured}
                  >
                    Application-owned capacity
                    {provider.application_capacity_configured
                      ? ""
                      : " · unconfigured"}
                  </option>
                </select>
              </label>
              <label>
                Fallback priority
                <input
                  aria-label="Fallback priority"
                  type="number"
                  min={0}
                  max={20}
                  value={config.priority}
                  onChange={(e) =>
                    setConfig({ ...config, priority: Number(e.target.value) })
                  }
                />
              </label>
            </div>
            <label className="live-check">
              <input
                type="checkbox"
                checked={config.data_consent}
                onChange={(e) =>
                  setConfig({ ...config, data_consent: e.target.checked })
                }
              />
              I approve sending selected research to this provider after
              reviewing its data policy.
            </label>
            <label className="live-check">
              <input
                type="checkbox"
                checked={config.enabled}
                onChange={(e) =>
                  setConfig({ ...config, enabled: e.target.checked })
                }
              />
              Enable this provider for eligible AI tasks
            </label>
            <h3>Discovered models</h3>
            {!models.length && (
              <p>
                No models discovered. Configure a key and test the connection.
                Model names and capabilities are never invented.
              </p>
            )}
            <div className="ai-model-list">
              {models.map((m) => (
                <label className="ai-model" key={m.id}>
                  <input
                    type="checkbox"
                    checked={config.model_ids.includes(m.id)}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        model_ids: e.target.checked
                          ? [...config.model_ids, m.id]
                          : config.model_ids.filter((id) => id !== m.id),
                      })
                    }
                  />
                  <span>
                    <strong>{m.display_name}</strong>
                    <code>{m.id}</code>
                    <small>
                      Family: {m.family || "Unknown"} · Context:{" "}
                      {unknown(m.context_window)} · Output limit:{" "}
                      {unknown(m.max_output_tokens)}
                    </small>
                    <span className="ai-capabilities">
                      {[
                        "text",
                        "streaming",
                        "structured_output",
                        "tools",
                        "reasoning",
                        "vision",
                        "embeddings",
                      ].map((c) => (
                        <span key={c}>
                          {c.replaceAll("_", " ")}:{" "}
                          {m.capabilities[c] === true
                            ? "Yes"
                            : m.capabilities[c] === false
                              ? "No"
                              : "Unknown"}
                        </span>
                      ))}
                    </span>
                    <small>
                      Free access: {m.free_status} ·{" "}
                      {m.blocked_reason || "Server approval is current"}
                    </small>
                    <small>
                      Last free-only verification:{" "}
                      {m.last_verification_at
                        ? new Date(m.last_verification_at).toLocaleString()
                        : "Unknown"}
                    </small>
                  </span>
                </label>
              ))}
            </div>
            <p>
              A deployment owner must verify this exact model and account’s
              free-only access before inference can run. Selecting a model does
              not approve billing.
            </p>
            <Button type="submit" disabled={busy}>
              Save provider settings
            </Button>
          </form>
        </>
      )}
      {busy && <p role="status">Contacting the configured service…</p>}
      {error && (
        <p role="alert" className="live-error">
          {error}
        </p>
      )}
      {notice && (
        <p role="status" className="live-notice">
          {notice}
        </p>
      )}
    </article>
  );
}

function BudgetPanel({ job, csrf }: { job: string; csrf: string }) {
  const budget = useQuery({
    queryKey: ["ai-budget", job],
    queryFn: () => api<Budget>(`/ai/budgets/${job}`),
  });
  if (budget.isPending) return <p>Loading budget…</p>;
  if (budget.error) return <p role="alert">{budget.error.message}</p>;
  return <BudgetForm initial={budget.data!} job={job} csrf={csrf} />;
}

function BudgetForm({
  initial,
  job,
  csrf,
}: {
  initial: Budget;
  job: string;
  csrf: string;
}) {
  const cache = useQueryClient();
  const [value, setValue] = useState(initial);
  const save = useMutation({
    mutationFn: () =>
      api(
        `/ai/budgets/${job}`,
        { method: "PUT", body: JSON.stringify(value) },
        csrf,
      ),
    onSuccess: () => cache.invalidateQueries({ queryKey: ["ai-budget", job] }),
  });
  return (
    <form
      className="ai-preferences"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <div className="ai-form-grid">
        {(
          [
            { key: "model_calls", label: "Maximum AI calls", max: 24, min: 0 },
            {
              key: "total_tokens",
              label: "Total token budget",
              max: 136000,
              min: 0,
            },
            {
              key: "max_output_tokens",
              label: "Output tokens per attempt",
              max: 16000,
              min: 1,
            },
            {
              key: "max_attempts",
              label: "Maximum attempts per request",
              max: 3,
              min: 1,
            },
            {
              key: "timeout_seconds",
              label: "Request timeout (seconds)",
              max: 900,
              min: 10,
            },
            {
              key: "cache_ttl_seconds",
              label: "Cache expiry (seconds)",
              max: 86400,
              min: 0,
            },
          ] as const
        ).map((f) => (
          <label key={f.key}>
            {f.label}
            <input
              aria-label={f.label}
              type="number"
              min={f.min}
              max={f.max}
              required
              value={value[f.key]}
              onChange={(e) =>
                setValue({ ...value, [f.key]: Number(e.target.value) })
              }
            />
          </label>
        ))}
      </div>
      <label className="live-check">
        <input
          type="checkbox"
          checked={value.fallback_enabled}
          onChange={(e) =>
            setValue({ ...value, fallback_enabled: e.target.checked })
          }
        />
        Allow fallback to other approved free-only models
      </label>
      <p>
        Call and token limits include retries. Unknown consumption keeps its
        conservative reservation. Reducing or saving a budget never resets
        recorded usage.
      </p>
      <Button type="submit" disabled={save.isPending}>
        Save AI budget
      </Button>
      {save.error && <p role="alert">{save.error.message}</p>}
      {save.isSuccess && <p role="status">AI budget saved.</p>}
    </form>
  );
}

function TaskPanel({
  job,
  workspace,
  csrf,
  onCreated,
}: {
  job: string;
  workspace: string;
  csrf: string;
  onCreated: (id: string) => void;
}) {
  const cache = useQueryClient();
  const [prompt, setPrompt] = useState("");
  const [task, setTask] = useState("query_understanding");
  const [stream, setStream] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const evidence = useQuery({
    queryKey: ["ai-task-evidence", job],
    queryFn: () =>
      api<{ id: string; content: string }[]>(
        `/evidence?job_id=${job}&limit=80`,
      ),
  });
  const create = useMutation({
    mutationFn: () =>
      api<AITask>(
        "/ai/requests",
        {
          method: "POST",
          headers: { "Idempotency-Key": crypto.randomUUID() },
          body: JSON.stringify({
            workspace_id: workspace,
            job_id: job,
            task,
            prompt,
            evidence_ids: selected,
            structured: true,
            stream,
          }),
        },
        csrf,
      ),
    onSuccess: (result) => {
      onCreated(result.id);
      void cache.invalidateQueries({ queryKey: ["ai-requests"] });
    },
  });
  return (
    <section className="live-card">
      <h2>Run a bounded AI task</h2>
      <p>
        Only selected evidence is sent. This creates one bounded task; it does
        not start autonomous research or execute proposed tools.
      </p>
      <form
        className="ai-preferences"
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
      >
        <label>
          Task
          <select
            aria-label="AI task"
            value={task}
            onChange={(e) => {
              setTask(e.target.value);
              if (e.target.value === "embedding") setStream(false);
            }}
          >
            {tasks.map((t) => (
              <option key={t} value={t}>
                {t.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </label>
        <label>
          Question
          <textarea
            aria-label="AI question"
            required
            minLength={1}
            maxLength={8000}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe the bounded task for your selected evidence…"
          />
        </label>
        {evidence.data?.map((e) => (
          <label className="live-check" key={e.id}>
            <input
              type="checkbox"
              checked={selected.includes(e.id)}
              onChange={(event) =>
                setSelected(
                  event.target.checked
                    ? [...selected, e.id]
                    : selected.filter((id) => id !== e.id),
                )
              }
            />
            <span>
              {e.content.slice(0, 120)}
              <small>{e.id}</small>
            </span>
          </label>
        ))}
        <label className="live-check">
          <input
            type="checkbox"
            checked={stream}
            disabled={task === "embedding"}
            onChange={(e) => setStream(e.target.checked)}
          />
          Stream draft output when the approved model supports it
        </label>
        <Button type="submit" disabled={create.isPending}>
          Queue AI task
        </Button>
        {create.error && <p role="alert">{create.error.message}</p>}
      </form>
    </section>
  );
}

function RequestPanel({
  identifier,
  csrf,
}: {
  identifier: string;
  csrf: string;
}) {
  const cache = useQueryClient();
  const request = useQuery({
    queryKey: ["ai-request", identifier],
    queryFn: () => api<AITask>(`/ai/requests/${identifier}`),
    refetchInterval: (q) =>
      q.state.data && done(q.state.data.status) ? false : 1500,
  });
  const chunks = useQuery({
    queryKey: ["ai-chunks", identifier, request.data?.status],
    queryFn: async () => {
      let cursor = 0;
      const result: string[] = [];
      for (let i = 0; i < 5; i++) {
        const data = await api<{
          chunks: { text: string; sequence: number }[];
          cursor: number;
          has_more: boolean;
        }>(`/ai/requests/${identifier}/events?after=${cursor}`);
        result.push(...data.chunks.map((c) => c.text));
        cursor = data.cursor;
        if (!data.has_more) break;
      }
      return result.join("");
    },
    refetchInterval: request.data && done(request.data.status) ? false : 1500,
  });
  const cancel = useMutation({
    mutationFn: () =>
      api(`/ai/requests/${identifier}/cancel`, { method: "POST" }, csrf),
    onSuccess: () =>
      cache.invalidateQueries({ queryKey: ["ai-request", identifier] }),
  });
  return (
    <section className="live-card">
      <div className="live-section-heading">
        <h2>AI request</h2>
        <span className="badge" data-testid="ai-request-status">
          {request.data?.status || "Loading"}
        </span>
      </div>
      {request.data?.error_code && (
        <p role="status" className="live-notice">
          {request.data.error_code.replaceAll("_", " ")}. Your source evidence
          remains available.
        </p>
      )}
      {request.error && <p role="alert">{request.error.message}</p>}
      {request.data && !done(request.data.status) && (
        <Button
          variant="danger"
          disabled={cancel.isPending}
          onClick={() => cancel.mutate()}
        >
          Cancel AI request
        </Button>
      )}
      {request.data?.cache_hit && (
        <p>Private cache hit · no new inference call.</p>
      )}
      {chunks.data && (
        <>
          <h3>
            {request.data?.status === "succeeded"
              ? "Streamed output"
              : "Unvalidated partial draft"}
          </h3>
          <pre className="ai-output">{chunks.data}</pre>
        </>
      )}
      {request.data?.result && (
        <>
          <p>
            Evidence-reference integrity is checked. AI claims remain unverified
            and are not automatically published as research facts.
          </p>
          <pre className="ai-output">
            {JSON.stringify(request.data.result, null, 2)}
          </pre>
        </>
      )}
      {request.data?.attempts?.map((a) => (
        <div className="live-row" key={a.id}>
          <span>
            {a.provider} / {a.model}
            <small>
              {a.status} · {a.error_category || "No reported error"} · usage{" "}
              {a.usage_source}
            </small>
          </span>
        </div>
      ))}
    </section>
  );
}
