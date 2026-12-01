import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import fs from "node:fs/promises";
import path from "node:path";

const ARTIFACT_DIR =
  process.env.PW_SCREENSHOT_DIR ||
  path.resolve(__dirname, "../../src/frontend/test-results");

function buildMockBrief(runId: string) {
  return {
    run_id: runId,
    title: "VeriSynth Decision Brief",
    generated_at: "2026-12-01T11:10:00+00:00",
    generated_by: "llm_verified",
    run_facts: {
      ready_interviews: 11,
      too_short_interviews: [
        { participant_id: "P12", word_count: 67, original_name: "P12.txt" },
      ],
      total_uploaded: 12,
      locked_at: "2026-12-01T11:09:30+00:00",
      models_used: [
        {
          provider: "nvidia",
          model: "nvidia/nemotron-3.5-lightning-30b-a3b",
          calls: 13,
          ok_calls: 13,
          prompt_tokens: 16200,
          completion_tokens: 6950,
        },
      ],
      unlabeled_interviews_count: 0,
    },
    executive_summary:
      "Across 11 ready interviews, manual invoice matching appeared in 7 interviews (64%), strongly supporting H1, while H2 was contradicted by 4 interviewees requiring ERP write-back.",
    hypotheses: [
      {
        hypothesis_id: "h1",
        idx: 1,
        text: "Finance ops teams spend hours manually reconciling vendor PDFs.",
        verdict: "supported",
        support: 7,
        contradict: 0,
        soft: 0,
        mixed: 0,
        total: 11,
      },
      {
        hypothesis_id: "h2",
        idx: 2,
        text: "Teams will pay for Slack alerts without NetSuite write-back.",
        verdict: "contradicted",
        support: 0,
        contradict: 4,
        soft: 3,
        mixed: 0,
        total: 11,
      },
    ],
    approved_themes: [
      {
        id: "t1",
        title: "Manual vendor PDF reconciliation",
        description: "Weekly spreadsheet and PDF cross-checking across POs.",
        narrative:
          'Manual vendor PDF reconciliation affected 7 of 11 interviewees (64%), exemplified by P01: "We spend four hours every Friday matching supplier PDFs line by line against NetSuite purchase orders."',
        narrative_source: "llm",
        unique_participants: 7,
        total_interviewees: 11,
        share: 0.6364,
        share_percent: 64,
        weak: false,
        quotes: [
          {
            id: "c1",
            participant_id: "P01",
            claim_type: "pain",
            quote:
              "We spend four hours every Friday matching supplier PDFs line by line against NetSuite purchase orders.",
            start: 120,
            end: 221,
            verified: true,
          },
          {
            id: "c2",
            participant_id: "P03",
            claim_type: "workaround",
            quote:
              "Every Thursday afternoon I copy invoice line items into a shared tracking sheet before closing books.",
            start: 80,
            end: 182,
            verified: true,
          },
        ],
      },
      {
        id: "t2",
        title: "Quarterly audit CSV exports",
        description: "Occasional auditor export requests.",
        narrative:
          "Quarterly audit CSV exports appeared in 2 of 11 interviews (18%) and remains a weak signal.",
        narrative_source: "llm",
        unique_participants: 2,
        total_interviewees: 11,
        share: 0.1818,
        share_percent: 18,
        weak: true,
        quotes: [
          {
            id: "c3",
            participant_id: "P08",
            claim_type: "other",
            quote:
              "Twice a year our external auditor asks for a zip of reconciled CSV batches.",
            start: 40,
            end: 117,
            verified: true,
          },
        ],
      },
    ],
    contradictions_and_weak_signals: {
      summary:
        "Quarterly audit CSV exports was flagged as a weak signal (2 of 11, 18%), and H2 had 4 contradictions with 3 polite hypotheticals across 11 interviews.",
      summary_source: "llm",
      weak_themes: [
        {
          id: "t2",
          title: "Quarterly audit CSV exports",
          unique_participants: 2,
          total_interviewees: 11,
          share: 0.1818,
          share_percent: 18,
        },
      ],
      contradicted_or_mixed_hypotheses: [
        {
          hypothesis_id: "h2",
          idx: 2,
          text: "Teams will pay for Slack alerts without NetSuite write-back.",
          verdict: "contradicted",
          support: 0,
          contradict: 4,
          soft: 3,
          mixed: 0,
          total: 11,
        },
      ],
    },
    rejected_appendix: [
      {
        id: "t-rej",
        title: "Legacy fax archive migration",
        reason: "Out of scope for initial wedge",
      },
    ],
    method_note: {
      text: "All uploaded interviews were scrubbed locally for PII before any model call and raw uploads were discarded. Quotes were verified deterministically in Python (5-60 words). Unique-participant counts were computed in SQL across 11 ready interviews (>= 150 words). Excluded too-short interviews (< 150 words): P12. Unlabeled transcripts verified across full text: None.",
      thresholds: {
        weak_signal_share_lt: 0.3,
        hypothesis_supported_min_support: 0.5,
        hypothesis_supported_max_contradict: 0.2,
        hypothesis_contradicted_min_contradict: 0.3,
        hypothesis_insufficient_max_decisive: 0.3,
        min_interview_words: 150,
        quote_min_words: 5,
        quote_max_words: 60,
      },
      excluded_too_short_participants: ["P12"],
      unlabeled_speaker_participants: [],
    },
    verification_report: {
      executive_summary_source: "llm",
      contradictions_source: "llm",
      theme_sources: { t1: "llm", t2: "llm" },
      regenerated_sections: [],
      templated_sections: [],
    },
  };
}

const MOCK_BRIEF_MARKDOWN = `# VeriSynth Decision Brief

## Run Facts
- **Ready interviews:** 11
- **Excluded too-short interviews:** P12 (67 words)

## How This Was Verified
All uploaded interviews were scrubbed locally for PII before any model call.
`;

test.describe("S5 Decision Brief & S6 Audit Log", () => {
  test("renders S5 brief sections, downloads .md and .json, prints cleanly, deletes run, and passes axe", async ({
    page,
  }) => {
    const runId = "run-brief-s5";
    const mockBrief = buildMockBrief(runId);
    let mdHeaders: Record<string, string> = {};
    let deleteCalled = false;

    await page.route(`**/api/runs/${runId}/brief*`, async (route) => {
      const url = new URL(route.request().url());
      if (url.searchParams.get("format") === "md") {
        mdHeaders = route.request().headers();
        await route.fulfill({
          status: 200,
          contentType: "text/markdown; charset=utf-8",
          headers: {
            "Content-Disposition": `attachment; filename="verisynth-brief-${runId.slice(0, 8)}.md"`,
          },
          body: MOCK_BRIEF_MARKDOWN,
        });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(mockBrief),
      });
    });

    await page.route(`**/api/runs/${runId}`, async (route) => {
      if (route.request().method() === "DELETE") {
        deleteCalled = true;
        await route.fulfill({ status: 204, body: "" });
        return;
      }
      await route.fallback();
    });

    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto(`/runs/${runId}/brief?t=tok-brief-secret`);
    await page.waitForURL(
      (url) =>
        url.pathname === `/runs/${runId}/brief` && !url.searchParams.has("t"),
    );

    await expect(
      page.getByRole("heading", { name: "VeriSynth Decision Brief" }),
    ).toBeVisible();
    await expect(page.getByText("P12 (67w)")).toBeVisible();
    await expect(
      page.getByText("Manual vendor PDF reconciliation").first(),
    ).toBeVisible();
    await expect(page.getByText("[1] P01")).toBeVisible();
    await expect(page.getByText("Weak signal").first()).toBeVisible();
    await expect(page.getByText("Legacy fax archive migration")).toBeVisible();
    await expect(
      page.getByText("Out of scope for initial wedge"),
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "How this was verified" }),
    ).toBeVisible();

    // Axe audit on desktop + capture screenshot
    const desktopAxe = await new AxeBuilder({ page }).analyze();
    expect(desktopAxe.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s5_brief_1280.png"),
      fullPage: true,
    });

    // Download .md test
    const [mdDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "Download .md" }).click(),
    ]);
    expect(mdDownload.suggestedFilename()).toBe(
      `verisynth-brief-${runId.slice(0, 8)}.md`,
    );
    expect(mdHeaders["x-run-token"]).toBe("tok-brief-secret");
    const mdPath = await mdDownload.path();
    expect(mdPath).toBeTruthy();
    const mdContent = await fs.readFile(mdPath!, "utf-8");
    expect(mdContent).toContain("# VeriSynth Decision Brief");

    // Download .json test
    const [jsonDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "Download .json" }).click(),
    ]);
    expect(jsonDownload.suggestedFilename()).toBe(
      `verisynth-brief-${runId.slice(0, 8)}.json`,
    );
    const jsonPath = await jsonDownload.path();
    const parsedJson = JSON.parse(await fs.readFile(jsonPath!, "utf-8"));
    expect(parsedJson.run_id).toBe(runId);
    expect(parsedJson.approved_themes).toHaveLength(2);

    // Print media hides navigation/chrome
    await page.emulateMedia({ media: "print" });
    await expect(page.getByRole("banner")).toBeHidden();
    await expect(
      page.getByRole("button", { name: "Download .md" }),
    ).toBeHidden();
    await page.emulateMedia({ media: "screen" });

    // Mobile 375px check: zero horizontal overflow + axe
    await page.setViewportSize({ width: 375, height: 812 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1,
    );
    expect(overflow).toBe(false);
    const mobileAxe = await new AxeBuilder({ page }).analyze();
    expect(mobileAxe.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s5_brief_mobile_375.png"),
      fullPage: false,
    });

    // Delete run confirmation flow clears token and returns home
    await page.getByRole("button", { name: "Delete this run" }).click();
    await expect(
      page.getByRole("dialog", { name: "Delete this run?" }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Delete permanently" }).click();
    await page.waitForURL((url) => url.pathname === "/");
    expect(deleteCalled).toBe(true);
  });

  test("retries transient brief error and shows template fallback banner", async ({
    page,
  }) => {
    const runId = "run-template-s5";
    const templateBrief = buildMockBrief(runId);
    templateBrief.generated_by = "template";
    templateBrief.run_facts.models_used = [];

    await page.addInitScript((rid) => {
      window.sessionStorage.setItem(
        `verisynth_run_token:${rid}`,
        "tok-template",
      );
    }, runId);

    let attempts = 0;
    await page.route(`**/api/runs/${runId}/brief*`, async (route) => {
      attempts += 1;
      if (attempts === 1) {
        await route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({
            error: {
              code: "PROVIDER_UNAVAILABLE",
              message: "Temporary upstream timeout.",
              retryable: true,
            },
          }),
        });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(templateBrief),
      });
    });

    await page.goto(`/runs/${runId}/brief`);
    await expect(
      page.getByText("Could not generate decision brief"),
    ).toBeVisible();
    await page.getByRole("button", { name: "Retry" }).click();

    await expect(page.getByText("Template fallback active")).toBeVisible();
    await expect(
      page.getByText("Deterministic template", { exact: true }),
    ).toBeVisible();
    await expect(page.getByText("None (deterministic template)")).toBeVisible();
  });

  test("redirects /brief back to /review on NOT_LOCKED", async ({ page }) => {
    const runId = "run-unlocked-s5";
    await page.addInitScript((rid) => {
      window.sessionStorage.setItem(
        `verisynth_run_token:${rid}`,
        "tok-unlocked",
      );
    }, runId);

    await page.route(`**/api/runs/${runId}/brief*`, async (route) => {
      await route.fulfill({
        status: 409,
        contentType: "application/json",
        body: JSON.stringify({
          error: {
            code: "NOT_LOCKED",
            message:
              "Review must be locked before viewing or exporting the decision brief.",
            retryable: false,
          },
        }),
      });
    });

    await page.goto(`/runs/${runId}/brief`);
    await page.waitForURL(`**/runs/${runId}/review`);
  });

  test("renders S6 audit table, filters by action, exports CSV safely, handles empty state, and passes axe", async ({
    page,
  }) => {
    const runId = "run-audit-s6";
    const auditPayload = {
      run_id: runId,
      total: 4,
      decisions: [
        {
          id: 1,
          run_id: runId,
          theme_id: "t1",
          action: "approve",
          before: { status: "proposed", version: 1 },
          after: { status: "approved", version: 2 },
          note: "Strong signal across 7 teams",
          created_at: "2026-12-01T11:05:00+00:00",
        },
        {
          id: 2,
          run_id: runId,
          theme_id: "t2",
          action: "rename",
          before: { title: "Audit CSVs", version: 1 },
          after: { title: "Quarterly audit CSV exports", version: 2 },
          note: null,
          created_at: "2026-12-01T11:06:00+00:00",
        },
        {
          id: 3,
          run_id: runId,
          theme_id: "t-rej",
          action: "reject",
          before: { status: "proposed", version: 1 },
          after: { status: "rejected", version: 2 },
          note: "=SUM(1+1) out of scope",
          created_at: "2026-12-01T11:07:00+00:00",
        },
        {
          id: 4,
          run_id: runId,
          theme_id: null,
          action: "lock",
          before: { state: "awaiting_review", version: 5 },
          after: { state: "locked", version: 6 },
          note: "Ready for brief",
          created_at: "2026-12-01T11:08:00+00:00",
        },
      ],
    };

    await page.addInitScript((rid) => {
      window.sessionStorage.setItem(
        `verisynth_run_token:${rid}`,
        "tok-audit-secret",
      );
    }, runId);

    await page.route(`**/api/runs/${runId}/audit*`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(auditPayload),
      });
    });

    await page.route(`**/api/runs/${runId}/review`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          run: {
            id: runId,
            state: "complete",
            version: 6,
            total_interviewees: 11,
            locked_at: "2026-12-01T11:08:00+00:00",
          },
          hypotheses: [],
          themes: [
            {
              id: "t1",
              title: "Manual vendor PDF reconciliation",
              description: "",
              status: "approved",
              origin: "ai",
              version: 2,
              unique_participants: 7,
              total_interviewees: 11,
              share: 0.64,
              weak: false,
              claims: [],
            },
            {
              id: "t2",
              title: "Quarterly audit CSV exports",
              description: "",
              status: "approved",
              origin: "ai",
              version: 2,
              unique_participants: 2,
              total_interviewees: 11,
              share: 0.18,
              weak: true,
              claims: [],
            },
          ],
          rejected_themes: [
            { id: "t-rej", title: "Legacy fax archive migration", version: 2 },
          ],
          unverified: [],
        }),
      });
    });

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto(`/runs/${runId}/audit`);

    await expect(
      page.getByRole("heading", { name: "Audit log" }),
    ).toBeVisible();
    await expect(
      page.getByText("Manual vendor PDF reconciliation").first(),
    ).toBeVisible();
    await expect(
      page.getByText("Legacy fax archive migration").first(),
    ).toBeVisible();
    await expect(page.getByText("4 decisions")).toBeVisible();
    await expect(page.getByRole("link", { name: "View brief" })).toBeVisible();

    const desktopAxe = await new AxeBuilder({ page }).analyze();
    expect(desktopAxe.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s6_audit_1280.png"),
      fullPage: true,
    });

    // Filter by Reject action
    await page.getByRole("button", { name: /^Reject 1$/ }).click();
    await expect(page.locator("tbody tr")).toHaveCount(1);
    await expect(
      page.getByText("=SUM(1+1) out of scope").first(),
    ).toBeVisible();

    // CSV export escapes formula characters safely
    const [csvDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "Export CSV" }).click(),
    ]);
    expect(csvDownload.suggestedFilename()).toBe(
      `verisynth-audit-${runId.slice(0, 8)}.csv`,
    );
    const csvContent = await fs.readFile((await csvDownload.path())!, "utf-8");
    expect(csvContent).toContain('"\'=SUM(1+1) out of scope"');

    // Reset filter to All
    await page.getByRole("button", { name: /^All 4$/ }).click();
    await expect(page.locator("tbody tr")).toHaveCount(4);

    // Mobile 375px check: zero horizontal overflow + axe
    await page.setViewportSize({ width: 375, height: 812 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1,
    );
    expect(overflow).toBe(false);
    const mobileAxe = await new AxeBuilder({ page }).analyze();
    expect(mobileAxe.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s6_audit_mobile_375.png"),
      fullPage: false,
    });

    // Empty state check
    auditPayload.decisions = [];
    auditPayload.total = 0;
    await page.reload();
    await expect(page.getByText("No decisions yet.")).toBeVisible();
  });
});
