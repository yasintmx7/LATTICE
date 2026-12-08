import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import AIControlCenter from "./ai-control-center";
import type { Session } from "@/lib/api";

const session: Session = {
  csrf_token: "test-only-csrf",
  profile: {
    id: "test-user",
    email: "test@example.com",
    display_name: "Test",
    preferences: {},
  },
  workspaces: [{ id: "workspace", name: "Private" }],
};
const configuration = {
  enabled: false,
  priority: 0,
  model_ids: [],
  data_consent: false,
  key_source: "byok",
  zero_cost: true,
};
const catalog = {
  providers: [
    {
      id: "gemini",
      name: "Google Gemini",
      cost_status: "free_candidates",
      limitation: "Account verification required",
      configured: false,
      suffix: null,
      application_capacity_configured: false,
      status: "unconfigured",
      tested_at: null,
      configuration,
    },
    {
      id: "github",
      name: "GitHub Models",
      cost_status: "unavailable",
      limitation: "Retired July 30, 2026",
      configured: false,
      suffix: null,
      application_capacity_configured: false,
      status: "retired",
      tested_at: null,
      configuration,
    },
  ],
  models: [],
  usage: [],
  zero_cost: true,
};
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function show() {
  render(
    <QueryClientProvider
      client={
        new QueryClient({
          defaultOptions: {
            queries: { retry: false },
            mutations: { retry: false },
          },
        })
      }
    >
      <AIControlCenter session={session} />
    </QueryClientProvider>,
  );
}
function mockFetch() {
  const fetcher = vi.fn(
    async (input: RequestInfo | URL, options?: RequestInit) => {
      const url = String(input);
      if (options?.method === "PUT")
        return {
          ok: false,
          status: 503,
          json: async () => ({
            error: {
              code: "UNAVAILABLE",
              message: "Credential storage unavailable",
            },
          }),
        };
      return {
        ok: true,
        status: 200,
        json: async () =>
          url.includes("/ai/providers")
            ? catalog
            : url.includes("/ai/usage")
              ? {
                  totals: {
                    calls: 0,
                    reported_total_tokens: null,
                    conservative_tokens_charged: 0,
                    cache_hits: 0,
                    unknown_usage_attempts: 0,
                    rate_limit_events: 0,
                  },
                }
              : [],
      };
    },
  );
  vi.stubGlobal("fetch", fetcher);
  return fetcher;
}
describe("provider control center", () => {
  it("shows unconfigured providers and unknown values without invented models", async () => {
    mockFetch();
    show();
    await screen.findByRole("heading", { name: "Google Gemini" });
    expect(
      screen.getByRole("heading", { name: "Zero-cost mode is enforced" }),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Test connection & discover" }),
    ).toBeDisabled();
    expect(screen.getByText(/No models discovered/)).toBeVisible();
    expect(screen.getByText(/No recorded inference attempts/)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: /GitHub Models/ }));
    expect(screen.getByText("Retired July 30, 2026")).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "Save credential" }),
    ).toBeNull();
  });
  it("clears entered key from the form and presents a safe failure", async () => {
    const fetcher = mockFetch();
    show();
    const field = await screen.findByLabelText("Google Gemini API key");
    fireEvent.change(field, {
      target: { value: "test-only-private-key-123456" },
    });
    fireEvent.submit(field.closest("form")!);
    await waitFor(() => expect(field).toHaveValue(""));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Credential storage unavailable",
    );
    expect(document.body.textContent).not.toContain(
      "test-only-private-key-123456",
    );
    expect(
      fetcher.mock.calls.some(([, options]) => options?.method === "PUT"),
    ).toBeTruthy();
  });
});
