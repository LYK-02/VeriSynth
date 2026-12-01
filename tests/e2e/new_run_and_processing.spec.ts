import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import path from "node:path";

const ARTIFACT_DIR =
  process.env.PW_SCREENSHOT_DIR ||
  "/home/laik/.gemini/antigravity/brain/0551afcd-8eff-4887-b5ec-2a14adf4b55c";

const READY_TEXT =
  "Interviewer: Describe how your team handles vendor invoices each month.\n" +
  "Participant: We spend four hours every Friday matching vendor PDFs manually. " +
  Array.from({ length: 160 }, (_, idx) => `detail${idx}`).join(" ");

test.describe("T-017/T-022 S2 New Run, S3 Processing, Guards & Axe A11y", () => {
  test("validates S2 inline rules, passes axe audit, and captures 1280px and 375px screenshots", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/new");

    const startBtn = page.getByRole("button", { name: "Start analysis" });
    await expect(startBtn).toBeDisabled();
    await expect(
      page.getByText("0 of 5 minimum ready interviews"),
    ).toBeVisible();

    // Hover disabled Start button -> tooltip displays missing requirements
    await startBtn.hover({ force: true });
    await expect(page.getByRole("tooltip")).toContainText(
      "Enter 1-3 valid unique hypotheses",
    );

    // Inline hypothesis validation (< 10 chars) & duplicate check
    const h0 = page.getByRole("textbox", { name: "Hypothesis 1", exact: true });
    await h0.fill("Too short");
    await h0.blur();
    await expect(page.getByText("Must be 10-240 characters.")).toBeVisible();
    await h0.fill(
      "Finance teams waste 4 hours every week matching supplier PDFs manually.",
    );

    await page.getByRole("button", { name: "Add hypothesis" }).click();
    const h1 = page.getByRole("textbox", { name: "Hypothesis 2", exact: true });
    await h1.fill(
      "Finance teams waste 4 hours every week matching supplier PDFs manually.",
    );
    await h1.blur();
    await expect(page.locator("#hypothesis-error-1")).toHaveText(
      "Duplicate hypothesis.",
    );
    await page.getByRole("button", { name: "Remove hypothesis 2" }).click();

    // Per-file error row on binary / bad extension upload
    const fileInput = page.getByLabel("Upload interview files");
    await fileInput.setInputFiles({
      name: "evil.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("%PDF-1.4\0binary"),
    });
    await expect(page.getByText("Invalid file")).toBeVisible();
    await page.getByRole("button", { name: "Remove evil.pdf" }).click();

    // Add 1 too_short interview via Paste notes tab -> still 0 of 5 ready
    await page.getByRole("tab", { name: "Paste notes" }).click();
    await page.getByLabel("Participant label", { exact: true }).fill("P00");
    await page
      .getByLabel("Interview notes")
      .fill("Only a short snippet with ten words in total.");
    await page.getByRole("button", { name: "Add pasted interview" }).click();
    await expect(page.getByText("Too short (<150 words)")).toBeVisible();
    await expect(
      page.getByText("0 of 5 minimum ready interviews"),
    ).toBeVisible();

    // Add 5 ready interviews
    for (let i = 1; i <= 5; i += 1) {
      await page
        .getByLabel("Participant label", { exact: true })
        .fill(`P0${i}`);
      await page.getByLabel("Interview notes").fill(READY_TEXT);
      await page.getByRole("button", { name: "Add pasted interview" }).click();
    }
    await expect(
      page.getByText("5 of 5 minimum ready interviews"),
    ).toBeVisible();

    // Scrub name tag + consent
    await page
      .getByLabel("Optional names to remove before network calls")
      .fill("Alice Johnson");
    await page.getByRole("button", { name: "Add name" }).click();
    await expect(
      page.getByRole("button", { name: "Remove scrub name Alice Johnson" }),
    ).toBeVisible();

    await page.getByRole("checkbox").check();
    await expect(startBtn).toBeEnabled();

    // Run axe accessibility check on S2 desktop
    const axeResults = await new AxeBuilder({ page }).analyze();
    expect(axeResults.violations).toEqual([]);

    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s2_desktop_1280.png"),
      fullPage: true,
    });

    // Mobile responsive screenshot at 375px
    await page.setViewportSize({ width: 375, height: 812 });
    const hasHorizontalOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1,
    );
    expect(hasHorizontalOverflow).toBe(false);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s2_mobile_375.png"),
      fullPage: true,
    });
  });

  test("completes mocked S2 -> S3 processing flow with failover banner, retry, and auto-redirect", async ({
    page,
  }) => {
    const fakeRunId = "run-mock-e2e-1";
    const fakeToken = "tok-secret-session-only";
    let pollStep = 0;

    await page.route("**/api/runs", async (route) => {
      if (route.request().method() === "POST") {
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify({ run_id: fakeRunId, token: fakeToken }),
        });
        return;
      }
      await route.continue();
    });

    await page.route(`**/api/runs/${fakeRunId}/interviews`, async (route) => {
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          interview_id: `iv-${Math.random().toString(36).slice(2)}`,
          participant_id: "P01",
          word_count: 170,
          status: "ready",
          warnings: [],
        }),
      });
    });

    await page.route(`**/api/runs/${fakeRunId}/start`, async (route) => {
      await route.fulfill({
        status: 202,
        contentType: "application/json",
        body: JSON.stringify({ run_id: fakeRunId, state: "created" }),
      });
    });

    await page.route(`**/api/runs/${fakeRunId}/retry`, async (route) => {
      pollStep = 2;
      await route.fulfill({
        status: 202,
        contentType: "application/json",
        body: JSON.stringify({
          run_id: fakeRunId,
          state: "failed_retryable",
          resume_stage: "cluster",
        }),
      });
    });

    await page.route(`**/api/runs/${fakeRunId}`, async (route) => {
      if (pollStep === 0) {
        pollStep = 1;
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            run_id: fakeRunId,
            state: "extracting",
            stage: "extract",
            failed_stage: null,
            error_code: null,
            progress: 60,
            provider: "groq",
            version: 2,
            is_demo: false,
            counts: {
              interviews_total: 5,
              ready_interviews: 5,
              too_short_interviews: 0,
              claims_total: 4,
              verified_claims: 0,
              unverified_claims: 0,
              active_themes: 0,
            },
            events: [
              {
                id: 1,
                run_id: fakeRunId,
                stage: "extract",
                level: "warning",
                message: "gemini rate-limited (429); switching to fallback.",
                provider: "gemini",
                created_at: "2026-11-30T16:30:00Z",
              },
              {
                id: 2,
                run_id: fakeRunId,
                stage: "extract",
                level: "info",
                message: "Switched to backup model (groq).",
                provider: "groq",
                created_at: "2026-11-30T16:30:01Z",
              },
            ],
          }),
        });
        return;
      }
      if (pollStep === 1) {
        await route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            run_id: fakeRunId,
            state: "failed_retryable",
            stage: "cluster",
            failed_stage: "cluster",
            error_code: "PROVIDER_UNAVAILABLE",
            progress: 0,
            provider: "groq",
            version: 3,
            is_demo: false,
            counts: {
              interviews_total: 5,
              ready_interviews: 5,
              too_short_interviews: 0,
              claims_total: 5,
              verified_claims: 5,
              unverified_claims: 0,
              active_themes: 0,
            },
            events: [
              {
                id: 3,
                run_id: fakeRunId,
                stage: "cluster",
                level: "error",
                message: "Stage 'cluster' failed (PROVIDER_UNAVAILABLE).",
                provider: null,
                created_at: "2026-11-30T16:30:02Z",
              },
            ],
          }),
        });
        return;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          run_id: fakeRunId,
          state: "awaiting_review",
          stage: null,
          failed_stage: null,
          error_code: null,
          progress: 100,
          provider: "groq",
          version: 4,
          is_demo: false,
          counts: {
            interviews_total: 5,
            ready_interviews: 5,
            too_short_interviews: 0,
            claims_total: 5,
            verified_claims: 5,
            unverified_claims: 0,
            active_themes: 2,
          },
          events: [],
        }),
      });
    });

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/new");
    await page
      .getByRole("textbox", { name: "Hypothesis 1", exact: true })
      .fill("Finance teams lose four hours weekly reconciling PDFs manually.");
    await page.getByRole("tab", { name: "Paste notes" }).click();
    for (let i = 1; i <= 5; i += 1) {
      await page
        .getByLabel("Participant label", { exact: true })
        .fill(`P0${i}`);
      await page.getByLabel("Interview notes").fill(READY_TEXT);
      await page.getByRole("button", { name: "Add pasted interview" }).click();
    }
    await page.getByRole("checkbox").check();
    await page.getByRole("button", { name: "Start analysis" }).click();

    await page.waitForURL(`**/runs/${fakeRunId}/processing`);

    // Verify token is stored ONLY in sessionStorage (not localStorage)
    const storageCheck = await page.evaluate(
      (rid) => ({
        sessionTok: window.sessionStorage.getItem(`verisynth_run_token:${rid}`),
        localLen: window.localStorage.length,
      }),
      fakeRunId,
    );
    expect(storageCheck.sessionTok).toBe(fakeToken);
    expect(storageCheck.localLen).toBe(0);

    // Failover notice visible first, then retryable failure banner appears
    await expect(
      page.getByRole("status").filter({ hasText: "Model failover active" }),
    ).toBeVisible();
    const s3AxeResults = await new AxeBuilder({ page }).analyze();
    expect(s3AxeResults.violations).toEqual([]);
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s3_processing_1280.png"),
      fullPage: true,
    });

    const retryBtn = page.getByRole("button", { name: "Retry stage" });
    await expect(retryBtn).toBeVisible({ timeout: 6000 });
    await retryBtn.click();

    // Auto-redirects to Review Gate when awaiting_review
    await page.waitForURL(`**/runs/${fakeRunId}/review`, { timeout: 6000 });
  });

  test("guards missing token on S3 -> /expired and handles ?t= query token", async ({
    page,
  }) => {
    await page.goto("/runs/missing-run-id/processing");
    await page.waitForURL("**/expired");
    await expect(page.getByText("Run not found or expired")).toBeVisible();

    await page.route("**/api/runs/query-tok-run", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "query-tok-run",
          state: "clustering",
          stage: "cluster",
          failed_stage: null,
          error_code: null,
          progress: 90,
          provider: "gemini",
          version: 1,
          is_demo: false,
          counts: {
            interviews_total: 5,
            ready_interviews: 5,
            too_short_interviews: 0,
            claims_total: 5,
            verified_claims: 5,
            unverified_claims: 0,
            active_themes: 0,
          },
          events: [],
        }),
      });
    });

    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/runs/query-tok-run/processing?t=url-token-value");
    await page.waitForURL(
      (url) => url.pathname === "/runs/query-tok-run/processing" && !url.search,
    );
    await expect(
      page
        .getByRole("list", { name: "Pipeline progress" })
        .getByText("Cluster themes & SQL recount"),
    ).toBeVisible();
    await page.screenshot({
      path: path.join(ARTIFACT_DIR, "s3_processing_375.png"),
      fullPage: true,
    });
  });

  test("serves security headers and shows 5s cold-start waking notice on S1 and S3", async ({
    page,
  }) => {
    await page.clock.install();

    let releaseDemo!: () => void;
    const demoReady = new Promise<void>((resolve) => {
      releaseDemo = resolve;
    });
    let releaseStatus!: () => void;
    const statusReady = new Promise<void>((resolve) => {
      releaseStatus = resolve;
    });

    await page.route("**/api/demo/benchmark", async (route) => {
      await demoReady;
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({ run_id: "cold-start-run", token: "cold-tok" }),
      });
    });

    await page.route("**/api/runs/cold-start-run", async (route) => {
      await statusReady;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          run_id: "cold-start-run",
          state: "extracting",
          stage: "extract",
          failed_stage: null,
          error_code: null,
          progress: 40,
          provider: "nvidia",
          version: 1,
          is_demo: true,
          counts: {
            interviews_total: 12,
            ready_interviews: 11,
            too_short_interviews: 1,
            claims_total: 4,
            verified_claims: 0,
            unverified_claims: 0,
            active_themes: 0,
          },
          events: [],
        }),
      });
    });

    const homeResponse = await page.goto("/");
    expect(homeResponse).not.toBeNull();
    const headers = homeResponse!.headers();
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["referrer-policy"]).toBe("no-referrer");
    expect(headers["x-frame-options"]).toBe("DENY");
    expect(headers["content-security-policy"]).toContain("default-src 'self'");

    await page
      .getByRole("button", { name: "Try the 12-interview benchmark" })
      .click();
    await expect(page.getByText(/Server is waking up/i)).toHaveCount(0);

    await page.clock.fastForward(5100);
    await expect(
      page.getByText(
        "Server is waking up or waiting in the queue — thanks for holding.",
      ),
    ).toBeVisible();

    const statusReqPromise = page.waitForRequest("**/api/runs/cold-start-run");
    releaseDemo();
    await page.waitForURL("**/runs/cold-start-run/processing");
    await statusReqPromise;
    await expect(
      page.getByRole("heading", { name: "Analyzing interviews" }),
    ).toBeVisible();

    await expect(page.getByText(/Server is waking up/i)).toHaveCount(0);
    await page.clock.fastForward(5100);
    await expect(
      page.getByText(
        "Server is waking up or waiting in the queue — thanks for holding.",
      ),
    ).toBeVisible();

    releaseStatus();
    await expect(
      page
        .getByRole("list", { name: "Pipeline progress" })
        .getByText("Extract candidate claims"),
    ).toBeVisible();
    await expect(page.getByText(/Server is waking up/i)).toHaveCount(0);
  });

  test("enables audio upload on S2 when groq is available and renders transcribe step on S3", async ({
    page,
  }) => {
    const audioRunId = "run-audio-e2e-1";
    const audioToken = "tok-audio-e2e";

    await page.route("**/api/health", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          status: "ok",
          providers: {
            gemini: false,
            groq: true,
            nvidia: true,
            openrouter: false,
            ollama: false,
          },
          version: "0.1.0",
        }),
      });
    });

    await page.route("**/api/runs", async (route) => {
      if (route.request().method() === "POST") {
        await route.fulfill({
          status: 201,
          contentType: "application/json",
          body: JSON.stringify({ run_id: audioRunId, token: audioToken }),
        });
        return;
      }
      await route.continue();
    });

    await page.route(`**/api/runs/${audioRunId}/interviews`, async (route) => {
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          interview_id: `iv-${Math.random().toString(36).slice(2)}`,
          participant_id: "P01",
          word_count: 0,
          status: "pending",
          warnings: [],
        }),
      });
    });

    await page.route(`**/api/runs/${audioRunId}/start`, async (route) => {
      await route.fulfill({
        status: 202,
        contentType: "application/json",
        body: JSON.stringify({ run_id: audioRunId, state: "created" }),
      });
    });

    await page.route(`**/api/runs/${audioRunId}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          run_id: audioRunId,
          state: "transcribing",
          stage: "transcribe",
          failed_stage: null,
          error_code: null,
          progress: 40,
          provider: "groq",
          version: 1,
          is_demo: false,
          counts: {
            interviews_total: 5,
            ready_interviews: 0,
            too_short_interviews: 0,
            claims_total: 0,
            verified_claims: 0,
            unverified_claims: 0,
            active_themes: 0,
          },
          events: [
            {
              id: 1,
              run_id: audioRunId,
              stage: "transcribe",
              level: "info",
              message: "Transcribed & scrubbed P01 (180 words, status=ready).",
              provider: "groq",
              created_at: "2026-12-01T15:50:00Z",
            },
          ],
        }),
      });
    });

    await page.goto("/new");
    await expect(
      page.getByText(
        "Drag & drop .txt, .vtt, .md, .mp3, .wav, or .m4a files here",
      ),
    ).toBeVisible();

    await page
      .getByRole("textbox", { name: "Hypothesis 1", exact: true })
      .fill(
        "Finance teams lose four hours weekly reconciling vendor PDFs manually.",
      );

    const fileInput = page.getByLabel("Upload interview files");
    // Spoofed PDF renamed as .mp3 must be rejected client-side
    await fileInput.setInputFiles({
      name: "spoofed.mp3",
      mimeType: "audio/mpeg",
      buffer: Buffer.from("%PDF-1.4 fake binary bytes"),
    });
    await expect(page.getByText(/Invalid \.mp3 audio header/i)).toBeVisible();
    await page.getByRole("button", { name: "Remove spoofed.mp3" }).click();

    // Minimal valid RIFF/WAVE header accepted
    const wavHeader = Buffer.from(
      "RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00",
      "ascii",
    );
    await fileInput.setInputFiles(
      Array.from({ length: 5 }, (_, idx) => ({
        name: `call_0${idx + 1}.wav`,
        mimeType: "audio/wav",
        buffer: wavHeader,
      })),
    );
    await expect(
      page.getByText("5 of 5 minimum ready interviews"),
    ).toBeVisible();
    await expect(page.getByText("Audio · Groq Whisper")).toHaveCount(5);

    await page.getByRole("checkbox").check();
    await page.getByRole("button", { name: "Start analysis" }).click();

    await page.waitForURL(`**/runs/${audioRunId}/processing`);
    await expect(
      page
        .getByRole("list", { name: "Pipeline progress" })
        .getByText("Transcribe audio (Groq Whisper)"),
    ).toBeVisible();
  });
});
