import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";

const ARTIFACT_DIR =
  process.env.PW_SCREENSHOT_DIR ||
  path.resolve(__dirname, "../../src/frontend/test-results");

test.describe("T-032 S1 Landing Page, Benchmark CTA, Responsible AI Modal & A11y", () => {
  test("renders hero, specimen, 5 steps, honest pending time-saved, modal, and passes Axe + responsive checks", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");

    // Header: wordmark + logo mark, no "Free models only" tag, repo link
    const brandLink = page.getByRole("link", { name: "VeriSynth" });
    await expect(brandLink).toBeVisible();
    await expect(brandLink.locator("svg")).toBeVisible();
    await expect(
      page.getByRole("banner").getByText("Free models only"),
    ).toHaveCount(0);
    const headerRepoLink = page
      .getByRole("banner")
      .getByRole("link", { name: "GitHub" });
    await expect(headerRepoLink).toHaveAttribute("rel", "noopener noreferrer");

    // Hero headline, CTAs, and Review Gate specimen
    await expect(
      page.getByRole("heading", {
        level: 1,
        name: "Interview synthesis you can verify",
      }),
    ).toBeVisible();
    await expect(
      page.getByRole("button", { name: "Try the 12-interview benchmark" }),
    ).toBeVisible();
    const newRunLinks = page.getByRole("link", { name: "Use my interviews" });
    await expect(newRunLinks.first()).toHaveAttribute("href", "/new");

    const specimen = page.getByLabel(
      "Sample Review Gate output from the 12-interview benchmark",
    );
    await expect(specimen).toBeVisible();
    await expect(specimen.getByText("Contradicted")).toBeVisible();
    await expect(specimen.getByText("7 / 11 interviewees")).toBeVisible();
    await expect(specimen.getByText("2 / 11 interviewees")).toBeVisible();
    await expect(specimen.getByText("Weak signal")).toBeVisible();

    // 5-step How it works section
    const howItWorks = page.getByRole("region", { name: "How it works" });
    await expect(howItWorks.getByRole("listitem")).toHaveCount(5);

    // Time saved: honest pending state (zero unmeasured % claims)
    const timeSaved = page.getByRole("region", {
      name: "Time saved (12-interview stopwatch trial)",
    });
    await expect(
      timeSaved.getByText("Stopwatch trial pending (T-030)"),
    ).toBeVisible();
    await expect(timeSaved.getByText("Not yet measured")).toHaveCount(2);
    await expect(timeSaved).not.toContainText("%");

    // Axe WCAG 2.1 AA accessibility check & resting screenshot at 1280px
    const axeDesktop = await new AxeBuilder({ page }).analyze();
    expect(axeDesktop.violations).toEqual([]);

    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s1_landing_1280.png"),
      fullPage: true,
    });

    // Responsible AI summary & modal open/close via Escape
    await page
      .getByRole("button", { name: "Read full Responsible AI disclosure" })
      .click();
    const dialog = page.getByRole("dialog", {
      name: "Responsible AI & Privacy Boundary",
    });
    await expect(dialog).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();

    // Mobile responsive check at 375px
    await page.setViewportSize({ width: 375, height: 812 });
    const hasOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1,
    );
    expect(hasOverflow).toBe(false);

    const axeMobile = await new AxeBuilder({ page }).analyze();
    expect(axeMobile.violations).toEqual([]);

    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s1_landing_375.png"),
      fullPage: true,
    });
  });

  test("shows error banner with Retry when benchmark fails, then succeeds and navigates to S3", async ({
    page,
  }) => {
    let attempts = 0;
    const demoRunId = "demo-landing-1";
    const demoToken = "demo-landing-token";

    await page.route("**/api/demo/benchmark", async (route) => {
      attempts += 1;
      if (attempts === 1) {
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({
            error: {
              code: "PROVIDER_UNAVAILABLE",
              message: "Backend temporarily overloaded. Try again.",
              retryable: true,
            },
          }),
        });
        return;
      }
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({ run_id: demoRunId, token: demoToken }),
      });
    });

    await page.route(`**/api/runs/${demoRunId}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          run_id: demoRunId,
          state: "extracting",
          stage: "extract",
          failed_stage: null,
          error_code: null,
          progress: 35,
          provider: "gemini",
          version: 1,
          is_demo: true,
          counts: {
            interviews_total: 12,
            ready_interviews: 11,
            too_short_interviews: 1,
            claims_total: 0,
            verified_claims: 0,
            unverified_claims: 0,
            active_themes: 0,
          },
          events: [],
        }),
      });
    });

    await page.goto("/");
    await page
      .getByRole("button", { name: "Try the 12-interview benchmark" })
      .click();

    const errorBanner = page
      .getByRole("alert")
      .filter({ hasText: "Benchmark unavailable" });
    await expect(errorBanner).toBeVisible();
    await expect(errorBanner).toContainText(
      "Backend temporarily overloaded. Try again.",
    );

    await errorBanner.getByRole("button", { name: "Retry" }).click();
    await page.waitForURL(`**/runs/${demoRunId}/processing`);

    const storedToken = await page.evaluate(
      (rid) => window.sessionStorage.getItem(`verisynth_run_token:${rid}`),
      demoRunId,
    );
    expect(storedToken).toBe(demoToken);
  });
});
