import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";

const ARTIFACT_DIR =
  process.env.PW_SCREENSHOT_DIR ||
  "/home/laik/.gemini/antigravity/brain/0551afcd-8eff-4887-b5ec-2a14adf4b55c";

interface MockTheme {
  id: string;
  title: string;
  description: string;
  status: string;
  origin: string;
  version: number;
  unique_participants: number;
  total_interviewees: number;
  share: number;
  weak: boolean;
  claims: Array<{
    id: string;
    participant_id: string;
    type: string;
    summary: string;
    quote: string;
    start: number;
    end: number;
    hypothesis_id: string | null;
    stance: string | null;
    context: string;
  }>;
}

function buildInitialMockReview(overrides?: {
  state?: string;
  themes?: MockTheme[];
}) {
  const defaultThemes: MockTheme[] = [
    {
      id: "t1",
      title: "Manual vendor PDF reconciliation",
      description:
        "Finance staff copy invoice lines into spreadsheets by hand.",
      status: "proposed",
      origin: "ai",
      version: 1,
      unique_participants: 8,
      total_interviewees: 12,
      share: 0.67,
      weak: false,
      claims: [
        {
          id: "c1",
          participant_id: "P01",
          type: "pain",
          summary: "Four hours wasted every Friday matching PDFs.",
          quote:
            "We spend four hours every Friday matching supplier PDFs by hand.",
          start: 42,
          end: 108,
          hypothesis_id: "h1",
          stance: "support",
          context:
            "Month-end closing is always painful. We spend four hours every Friday matching supplier PDFs by hand. Then someone still misses a subtotal.",
        },
        {
          id: "c2",
          participant_id: "P02",
          type: "workaround",
          summary: "Exports ERP CSV and uses VLOOKUP manually.",
          quote:
            "I export a giant CSV and run VLOOKUP before payroll cuts off.",
          start: 15,
          end: 77,
          hypothesis_id: "h1",
          stance: "support",
          context:
            "Every Tuesday I export a giant CSV and run VLOOKUP before payroll cuts off. It breaks whenever vendors rename items.",
        },
      ],
    },
    {
      id: "t2",
      title: "Approval delays in Slack threads",
      description: "Sign-offs get buried in chat channels.",
      status: "proposed",
      origin: "ai",
      version: 1,
      unique_participants: 5,
      total_interviewees: 12,
      share: 0.42,
      weak: false,
      claims: [
        {
          id: "c3",
          participant_id: "P03",
          type: "pain",
          summary: "Managers miss reimbursement approvals in busy channels.",
          quote: "Purchase approvals sit buried in Slack for three days.",
          start: 10,
          end: 66,
          hypothesis_id: "h1",
          stance: "support",
          context:
            "Right now Purchase approvals sit buried in Slack for three days unless I ping them.",
        },
      ],
    },
    {
      id: "t3",
      title: "Duplicate PO entry across tabs",
      description: "Re-typing order codes between billing and ERP.",
      status: "proposed",
      origin: "ai",
      version: 1,
      unique_participants: 4,
      total_interviewees: 12,
      share: 0.33,
      weak: false,
      claims: [
        {
          id: "c4",
          participant_id: "P04",
          type: "pain",
          summary: "Double entry creates SKU typos.",
          quote: "Typing purchase codes twice always creates SKU mismatches.",
          start: 8,
          end: 67,
          hypothesis_id: "h2",
          stance: "contradict",
          context:
            "Yes, typing purchase codes twice always creates SKU mismatches at audit time.",
        },
      ],
    },
    {
      id: "t4",
      title: "Custom SSO role export request",
      description: "Rare enterprise compliance mention.",
      status: "proposed",
      origin: "ai",
      version: 1,
      unique_participants: 2,
      total_interviewees: 12,
      share: 0.17,
      weak: true,
      claims: [
        {
          id: "c5",
          participant_id: "P05",
          type: "desire",
          summary: "Occasionally wants SAML audit logs exported.",
          quote:
            "An annual SAML role CSV export would save one audit afternoon.",
          start: 0,
          end: 62,
          hypothesis_id: "h2",
          stance: "soft_positive",
          context:
            "An annual SAML role CSV export would save one audit afternoon.",
        },
      ],
    },
  ];

  return {
    run: {
      id: "run-s4-e2e",
      state: overrides?.state ?? "awaiting_review",
      version: 1,
      total_interviewees: 12,
      locked_at: overrides?.state === "locked" ? "2026-11-30T17:00:00Z" : null,
    },
    hypotheses: [
      {
        id: "h1",
        idx: 0,
        text: "Finance teams spend 3+ hours weekly reconciling vendor PDFs manually.",
        verdict: "supported",
        support: 7,
        contradict: 1,
        soft: 1,
        mixed: 0,
        total: 12,
      },
      {
        id: "h2",
        idx: 1,
        text: "SSO role exports are the primary blocker to adoption.",
        verdict: "contradicted",
        support: 1,
        contradict: 6,
        soft: 2,
        mixed: 0,
        total: 12,
      },
    ],
    themes: overrides?.themes ?? defaultThemes,
    rejected_themes: [] as Array<{
      id: string;
      title: string;
      version: number;
    }>,
    unverified: [
      {
        id: "u1",
        participant_id: "P09",
        type: "pain",
        summary: "Hallucinated paraphrase dropped by code verifier.",
        quote: "We completely love manual spreadsheets every day.",
        reason: "not_found",
      },
    ],
  };
}

test.describe("T-023 S4 Review Gate UI", () => {
  test("completes reject/undo, rename/undo, merge, split, context, unverified tray, and lock gate", async ({
    page,
  }) => {
    const state = buildInitialMockReview();
    const runId = "run-s4-e2e";
    let lockCalled = false;

    await page.addInitScript((rid) => {
      window.sessionStorage.setItem(
        `verisynth_run_token:${rid}`,
        "tok-review-123",
      );
    }, runId);

    await page.route(`**/api/runs/${runId}/review`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(state),
      });
    });

    await page.route(
      `**/api/runs/${runId}/themes/*/decision`,
      async (route) => {
        const url = route.request().url();
        const tid = url.split("/themes/")[1].split("/decision")[0];
        const body = route.request().postDataJSON() as {
          action: string;
          expected_version: number;
        };
        const activeIdx = state.themes.findIndex((t) => t.id === tid);
        const rejIdx = state.rejected_themes.findIndex((r) => r.id === tid);

        if (body.action === "approve" && activeIdx >= 0) {
          state.themes[activeIdx].status = "approved";
          state.themes[activeIdx].version += 1;
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify(state.themes[activeIdx]),
          });
          return;
        }
        if (body.action === "reject" && activeIdx >= 0) {
          const [removed] = state.themes.splice(activeIdx, 1);
          removed.status = "rejected";
          removed.version += 1;
          state.rejected_themes.push({
            id: removed.id,
            title: removed.title,
            version: removed.version,
          });
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify(removed),
          });
          return;
        }
        if (body.action === "undo") {
          if (activeIdx >= 0) {
            state.themes[activeIdx].status = "proposed";
            state.themes[activeIdx].version += 1;
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify(state.themes[activeIdx]),
            });
            return;
          }
          if (rejIdx >= 0) {
            const [restoredSummary] = state.rejected_themes.splice(rejIdx, 1);
            const restored: MockTheme = {
              id: restoredSummary.id,
              title: restoredSummary.title,
              description: "Restored by undo.",
              status: "proposed",
              origin: "ai",
              version: restoredSummary.version + 1,
              unique_participants: 2,
              total_interviewees: 12,
              share: 0.17,
              weak: true,
              claims: [],
            };
            state.themes.push(restored);
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify(restored),
            });
            return;
          }
        }
        await route.fulfill({
          status: 409,
          contentType: "application/json",
          body: JSON.stringify({
            error: {
              code: "VERSION_CONFLICT",
              message: "Conflict",
              retryable: true,
            },
          }),
        });
      },
    );

    await page.route(`**/api/runs/${runId}/themes/merge`, async (route) => {
      const body = route.request().postDataJSON() as {
        theme_ids: string[];
        new_title: string;
      };
      const picked = state.themes.filter((t) => body.theme_ids.includes(t.id));
      state.themes = state.themes.filter((t) => !body.theme_ids.includes(t.id));
      const merged: MockTheme = {
        id: "t-merged",
        title: body.new_title,
        description: "",
        status: "proposed",
        origin: "human_merge",
        version: 1,
        unique_participants: 6,
        total_interviewees: 12,
        share: 0.5,
        weak: false,
        claims: picked.flatMap((t) => t.claims),
      };
      state.themes.push(merged);
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(merged),
      });
    });

    await page.route(`**/api/runs/${runId}/themes/*/split`, async (route) => {
      const url = route.request().url();
      const tid = url.split("/themes/")[1].split("/split")[0];
      const body = route.request().postDataJSON() as {
        groups: Array<{ title: string; claim_ids: string[] }>;
      };
      const sourceIdx = state.themes.findIndex((t) => t.id === tid);
      const [source] = state.themes.splice(sourceIdx, 1);
      const created: MockTheme[] = body.groups.map((grp, i) => ({
        id: `t-split-${i + 1}`,
        title: grp.title,
        description: "",
        status: "proposed",
        origin: "human_split",
        version: 1,
        unique_participants: 4,
        total_interviewees: 12,
        share: 0.33,
        weak: false,
        claims: source.claims.filter((c) => grp.claim_ids.includes(c.id)),
      }));
      state.themes.unshift(...created);
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ themes: created }),
      });
    });

    await page.route(`**/api/runs/${runId}/themes/*`, async (route) => {
      if (route.request().method() !== "PATCH") {
        await route.fallback();
        return;
      }
      const url = route.request().url();
      const tid = url.split("/themes/")[1];
      const body = route.request().postDataJSON() as { title: string };
      const target = state.themes.find((t) => t.id === tid)!;
      target.title = body.title;
      target.version += 1;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(target),
      });
    });

    await page.route(`**/api/runs/${runId}/lock`, async (route) => {
      lockCalled = true;
      state.run.state = "locked";
      state.run.version += 1;
      state.run.locked_at = "2026-11-30T17:10:00Z";
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          run_id: runId,
          state: "locked",
          locked_at: state.run.locked_at,
          version: state.run.version,
        }),
      });
    });

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto(`/runs/${runId}/review`);

    // Initial summary & weak signal & How computed modal
    const lockBtn = page.getByRole("button", { name: "Lock & generate brief" });
    await expect(lockBtn).toBeDisabled();
    await expect(
      page.getByText("12 interviewees · 4 themes · 4 undecided"),
    ).toBeVisible();
    await expect(page.getByText("Weak signal").first()).toBeVisible();
    await expect(page.getByText("8 / 12 interviewees").first()).toBeVisible();

    await page.getByRole("button", { name: "How computed" }).click();
    await expect(
      page.getByRole("dialog", {
        name: "How hypothesis verdicts are computed",
      }),
    ).toBeVisible();
    await page.keyboard.press("Escape");

    // Jump to context -> <mark> highlight rendered cleanly without HTML injection
    await page.getByRole("button", { name: "Jump to context" }).first().click();
    await expect(page.locator("mark").first()).toHaveText(
      "We spend four hours every Friday matching supplier PDFs by hand.",
    );

    // Unverified tray tab
    await page.getByRole("tab", { name: /Unverified tray \(1\)/ }).click();
    await expect(
      page.getByText("We completely love manual spreadsheets every day."),
    ).toBeVisible();
    await page.getByRole("tab", { name: "Verified evidence" }).click();

    // Rename + Undo
    await page
      .getByRole("button", { name: "Rename Manual vendor PDF reconciliation" })
      .click();
    await page
      .getByLabel("Rename theme Manual vendor PDF reconciliation")
      .fill("Invoice PDF matching toil");
    await page.getByRole("button", { name: "Save" }).click();
    await expect(
      page.getByText("Invoice PDF matching toil").first(),
    ).toBeVisible();
    await page.getByRole("button", { name: "Undo" }).click();
    await expect(
      page.getByText("Manual vendor PDF reconciliation").first(),
    ).toBeVisible();

    // Reject weak theme with inline optional reason -> Undo -> Reject again
    await page
      .getByRole("button", { name: "Reject Custom SSO role export request" })
      .click();
    await page
      .getByLabel("Reject reason for Custom SSO role export request")
      .fill("Single compliance mention");
    await page.getByRole("button", { name: "Confirm reject" }).click();
    await expect(page.getByText("3 undecided")).toBeVisible();
    await page.getByRole("button", { name: "Undo" }).click();
    await expect(page.getByText("4 undecided")).toBeVisible();
    await page
      .getByRole("button", { name: "Reject Custom SSO role export request" })
      .click();
    await page.getByRole("button", { name: "Confirm reject" }).click();
    await expect(page.getByText("3 undecided")).toBeVisible();

    // Merge t2 + t3 -> "Slack and ERP handoff friction"
    await page.getByRole("button", { name: "Merge themes" }).click();
    await page
      .getByRole("checkbox", { name: /Manual vendor PDF reconciliation/ })
      .uncheck();
    await page
      .getByRole("checkbox", { name: /Approval delays in Slack threads/ })
      .check();
    await page
      .getByRole("checkbox", { name: /Duplicate PO entry across tabs/ })
      .check();
    await page
      .getByLabel("Merged theme title (3-80 characters)")
      .fill("Slack and ERP handoff friction");
    await page
      .getByRole("dialog", { name: "Merge themes" })
      .getByRole("button", { name: "Merge themes" })
      .click();
    await expect(
      page.getByText("Slack and ERP handoff friction").first(),
    ).toBeVisible();

    // Split t1 into 2 groups using drawer
    await page
      .getByRole("button", { name: "Split Manual vendor PDF reconciliation" })
      .click();
    await expect(
      page.getByRole("dialog", { name: /Split theme:/ }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Split theme" }).click();
    await expect(
      page.getByText("Manual vendor PDF reconciliation (Part 1)").first(),
    ).toBeVisible();

    // Still undecided -> Lock stays disabled until ALL active themes approved
    await expect(lockBtn).toBeDisabled();
    while (
      (await page.getByRole("button", { name: /^Approve / }).count()) > 0
    ) {
      const nextApprove = page
        .locator('button[aria-label^="Approve "]:not([disabled])')
        .first();
      if ((await nextApprove.count()) === 0) break;
      await nextApprove.click();
    }

    await expect(page.getByText("0 undecided")).toBeVisible();
    await expect(lockBtn).toBeEnabled();
    await lockBtn.click();
    await page.waitForURL(`**/runs/${runId}/brief`);
    expect(lockCalled).toBe(true);
  });

  test("prevents duplicate double-click decisions, handles VERSION_CONFLICT, and locks read-only", async ({
    page,
  }) => {
    const state = buildInitialMockReview();
    state.themes = state.themes.slice(0, 1);
    const runId = "run-s4-e2e";
    let decisionRequests = 0;
    let shouldConflict = false;

    await page.addInitScript((rid) => {
      window.sessionStorage.setItem(
        `verisynth_run_token:${rid}`,
        "tok-review-123",
      );
    }, runId);

    await page.route(`**/api/runs/${runId}/review`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(state),
      });
    });

    await page.route(
      `**/api/runs/${runId}/themes/t1/decision`,
      async (route) => {
        decisionRequests += 1;
        await new Promise((resolve) => setTimeout(resolve, 120));
        if (shouldConflict) {
          shouldConflict = false;
          state.themes[0].version = 5;
          state.themes[0].title = "Updated on another tab";
          await route.fulfill({
            status: 409,
            contentType: "application/json",
            body: JSON.stringify({
              error: {
                code: "VERSION_CONFLICT",
                message: "Version mismatch",
                retryable: true,
              },
            }),
          });
          return;
        }
        state.themes[0].status = "approved";
        state.themes[0].version += 1;
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(state.themes[0]),
        });
      },
    );

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto(`/runs/${runId}/review`);

    // Rapid double click triggers single request only; await server ack (Undo toast) before next step
    const approveBtn = page.getByRole("button", {
      name: "Approve Manual vendor PDF reconciliation",
    });
    await approveBtn.dblclick();
    await expect(page.getByRole("button", { name: "Undo" })).toBeVisible();
    await expect(page.getByText("0 undecided")).toBeVisible();
    expect(decisionRequests).toBe(1);

    // Trigger VERSION_CONFLICT via Undo -> refetches & toasts
    shouldConflict = true;
    await page.getByRole("button", { name: "Undo" }).click();
    await expect(
      page.getByRole("status").getByText("Updated elsewhere — refreshed"),
    ).toBeVisible();
    await expect(
      page.getByText("Updated on another tab").first(),
    ).toBeVisible();

    // Locked read-only state (E19): undo disabled, actions hidden, View final brief shown
    state.run.state = "locked";
    await page.reload();
    await expect(page.getByText("Review locked")).toBeVisible();
    await expect(
      page.getByRole("link", { name: "View final brief" }),
    ).toBeVisible();
    await expect(page.getByRole("button", { name: /^Approve / })).toHaveCount(
      0,
    );
  });

  test("supports keyboard-only completion, passes axe audits, and adapts across 1280/768/375", async ({
    page,
  }) => {
    const state = buildInitialMockReview();
    state.themes = state.themes.slice(0, 2);
    const runId = "run-s4-e2e";

    await page.route(`**/api/runs/${runId}/review`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(state),
      });
    });
    await page.route(
      `**/api/runs/${runId}/themes/*/decision`,
      async (route) => {
        const url = route.request().url();
        const tid = url.split("/themes/")[1].split("/decision")[0];
        const body = route.request().postDataJSON() as { action: string };
        const idx = state.themes.findIndex((t) => t.id === tid);
        if (body.action === "approve") {
          state.themes[idx].status = "approved";
          state.themes[idx].version += 1;
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify(state.themes[idx]),
          });
        } else {
          const [removed] = state.themes.splice(idx, 1);
          removed.status = "rejected";
          state.rejected_themes.push({
            id: removed.id,
            title: removed.title,
            version: removed.version + 1,
          });
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify(removed),
          });
        }
      },
    );

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto(`/runs/${runId}/review?t=tok-url-secret`);
    await page.waitForURL(
      (url) =>
        url.pathname === `/runs/${runId}/review` && !url.searchParams.has("t"),
    );

    // Axe audit on desktop + capture screenshot
    const desktopAxe = await new AxeBuilder({ page }).analyze();
    expect(desktopAxe.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s4_review_1280.png"),
      fullPage: true,
    });

    // ? help popover toggle
    await page.keyboard.press("?");
    await expect(
      page.getByRole("dialog", { name: "Review Gate keyboard shortcuts" }),
    ).toBeVisible();
    await page.keyboard.press("Escape");

    // ArrowDown -> A (approve t2), ArrowUp -> R -> Enter (reject t1)
    await page.keyboard.press("ArrowDown");
    await page.keyboard.press("a");
    await expect(page.getByText("1 undecided")).toBeVisible();
    await page.keyboard.press("ArrowUp");
    await page.keyboard.press("r");
    await expect(
      page.getByLabel("Reject reason for Manual vendor PDF reconciliation"),
    ).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByText("0 undecided")).toBeVisible();
    await expect(
      page.getByRole("button", { name: "Lock & generate brief" }),
    ).toBeEnabled();

    // Tablet (768px): evidence drawer
    await page.setViewportSize({ width: 768, height: 1024 });
    await page
      .getByRole("button", {
        name: "Inspect evidence for Approval delays in Slack threads",
      })
      .click();
    await expect(
      page.getByRole("dialog", { name: "Approval delays in Slack threads" }),
    ).toBeVisible();
    const tabletAxe = await new AxeBuilder({ page }).analyze();
    expect(tabletAxe.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s4_review_tablet_768.png"),
      fullPage: false,
    });
    await page.keyboard.press("Escape");

    // Mobile (375px): full-screen evidence with sticky bottom action bar & no horizontal overflow
    await page.setViewportSize({ width: 375, height: 812 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1,
    );
    expect(overflow).toBe(false);
    await page
      .getByRole("button", {
        name: "Inspect evidence for Approval delays in Slack threads",
      })
      .click();
    await expect(
      page.getByRole("button", { name: "Back to themes" }),
    ).toBeVisible();
    const mobileAxe = await new AxeBuilder({ page }).analyze();
    expect(mobileAxe.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s4_review_mobile_375.png"),
      fullPage: false,
    });
  });
});
