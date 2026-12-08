import React from "react";
import { describe, expect, it, vi, afterEach } from "vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthForm } from "./application";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function form() {
  return render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { mutations: { retry: false } } })
      }
    >
      <AuthForm onSuccess={() => {}} />
    </QueryClientProvider>,
  );
}
describe("authentication boundary", () => {
  it("requires email and a bounded password and exposes explicit signup", () => {
    form();
    expect(screen.getByLabelText("Email")).toHaveAttribute("type", "email");
    expect(screen.getByLabelText("Password")).toHaveAttribute(
      "minlength",
      "12",
    );
    fireEvent.click(screen.getByText("Create a private account"));
    expect(screen.getByLabelText("Display name")).toBeRequired();
    expect(
      screen.getByRole("button", { name: "Create account" }),
    ).toBeEnabled();
  });
  it("surfaces a safe API failure without rendering a research workspace", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue({
          ok: false,
          status: 401,
          json: async () => ({
            error: {
              code: "AUTH_FAILED",
              message: "Invalid email or password",
            },
          }),
        }),
    );
    form();
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "test@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "test password long" },
    });
    fireEvent.submit(
      screen.getByRole("button", { name: "Sign in" }).closest("form")!,
    );
    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "Invalid email or password",
      ),
    );
    expect(screen.queryByText("Source evidence")).toBeNull();
  });
});
