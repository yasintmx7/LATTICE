import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync } from "node:fs";

test("private upload, durable events, reload and cancellation", async ({
  page,
  request,
}) => {
  const env = readFileSync(
    path.resolve(process.cwd(), "../..", ".env"),
    "utf8",
  );
  const workerToken = env.match(/^LATTICE_WORKER_TOKEN=(.+)$/m)?.[1].trim();
  expect(workerToken).toBeTruthy();
  await page.goto("/");
  await page.getByRole("button", { name: "Create a private account" }).click();
  await page.getByLabel("Display name").fill("E2E Researcher");
  await page
    .getByLabel("Email", { exact: true })
    .fill(`e2e-${Date.now()}@example.com`);
  await page
    .getByLabel("Password", { exact: true })
    .fill("bounded integration password");
  await page
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await expect(page.locator(".demo-banner")).toContainText(
    "Private research workspace",
  );
  await page.getByLabel("Upload source", { exact: true }).setInputFiles({
    name: "observations.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "A real uploaded observation for the isolated browser test.",
    ),
  });
  await expect(page.getByText("observations.txt")).toBeVisible();
  await page
    .getByLabel("Research question")
    .fill("Review uploaded observations");
  const createdResponse = page.waitForResponse(
    (r) =>
      r.url().endsWith("/v1/investigations") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Start research", exact: true })
    .click();
  const created = await (await createdResponse).json();
  const root = path.resolve(process.cwd(), "../..");
  const python =
    process.env.LATTICE_TEST_PYTHON ||
    path.join(
      root,
      process.platform === "win32"
        ? ".venv/Scripts/python.exe"
        : ".venv/bin/python",
    );
  expect(existsSync(python)).toBeTruthy();
  execFileSync(python, ["scripts/test-failure.py", created.job.id], {
    cwd: root,
    env: { ...process.env, PYTHONPATH: path.join(root, "services/api/src") },
    stdio: "ignore",
  });
  await expect(page.getByTestId("job-status")).toHaveText("queued");
  const tick = await request.post(
    "http://127.0.0.1:8000/internal/worker/tick",
    { headers: { Authorization: `Bearer ${workerToken}` } },
  );
  expect(tick.ok()).toBeTruthy();
  await expect(
    page.getByText("retry scheduled", { exact: true }),
  ).toBeVisible();
  await expect
    .poll(
      async () => {
        const result = await request.post(
          "http://127.0.0.1:8000/internal/worker/tick",
          { headers: { Authorization: `Bearer ${workerToken}` } },
        );
        return (await result.json()).committed_ticks;
      },
      { timeout: 10000, intervals: [1000, 2000] },
    )
    .toBeGreaterThan(0);
  await expect(page.getByTestId("job-status")).toHaveText(
    "partially completed",
    { timeout: 15000 },
  );
  await expect(
    page.getByText("research completed", { exact: true }),
  ).toBeVisible();
  mkdirSync(path.join(root, "artifacts/screenshots"), { recursive: true });
  await page
    .getByRole("button", { name: "Inspect source", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Evidence details", exact: true }),
  ).toBeVisible();
  await page.screenshot({
    path: path.join(root, "artifacts/screenshots/phase3-evidence-desktop.png"),
  });
  await expect(
    page
      .getByRole("main")
      .getByText("A real uploaded observation for the isolated browser test.", {
        exact: true,
      }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Save investigation", exact: true })
    .click();
  await page.reload();
  await page.getByRole("button", { name: "History", exact: true }).click();
  await page
    .getByRole("button", { name: /Review uploaded observations/ })
    .click();
  await expect(page.getByTestId("job-status")).toHaveText(
    "partially completed",
  );
  await page
    .getByRole("button", { name: /New investigation/ })
    .first()
    .click();
  await page.getByLabel("Research question").fill("Cancel this queued request");
  await page
    .getByRole("button", { name: "Start research", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Cancel research", exact: true })
    .click();
  await expect(page.getByTestId("job-status")).toHaveText("cancelled");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByTestId("job-status")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  await page.screenshot({
    path: path.join(root, "artifacts/screenshots/phase3-mobile.png"),
  });
});

test("demo remains explicitly isolated", async ({ page }) => {
  await page.goto("/demo/");
  await expect(page.locator(".demo-banner")).toContainText(
    "Demonstration workspace",
  );
});
