/** Centralized UI copy per docs/development/CODING_STANDARDS.md. */

export const COPY = {
  brand: {
    wordmark: "VeriSynth",
    tagline: "Interview synthesis you can verify",
    freeModelsBadge: "Free models only",
    responsibleAiLink: "Responsible AI",
    repoLink: "GitHub",
    repoUrl: "https://github.com/LYK-02/VeriSynth",
    deleteRunButton: "Delete this run",
  },
  home: {
    headline: "Interview synthesis you can verify",
    subhead:
      "Test your product hypotheses against real interview transcripts. Quotes are deterministically verified, participant counts come strictly from code, and you approve every theme before a brief is written.",
    ctaNew: "Use my interviews",
    ctaDemo: "Try the 12-interview benchmark",
    demoCreating: "Loading benchmark interviews",
    connectingTitle: "Connecting",
    benchmarkErrorTitle: "Benchmark unavailable",
    benchmarkErrorFallback:
      "Could not start the benchmark run. Verify the backend server is running",
    retryLabel: "Retry",
    specimen: {
      ariaLabel: "Sample Review Gate output from the 12-interview benchmark",
      label: "Review Gate specimen · 12-interview benchmark",
      meta: "11 ready · 1 excluded (P12 too_short) · 4 themes",
      hypothesisId: "H2",
      hypothesisText:
        "Ops leads will pay $150/month for an automated Slack approval digest without ERP write-back",
      hypothesisVerdictLabel: "Contradicted",
      hypothesisBreakdown:
        "support 2 · contradict 5 · soft 3 of 11 (polite hypotheticals excluded)",
      strongThemeTitle: "Manual PO-to-invoice matching bottleneck",
      strongThemeStatusLabel: "Approved",
      quoteParticipantId: "P01",
      quoteMetaLabel: "pain · verified substring",
      quoteText:
        "We spend four hours every Friday matching supplier PDFs line by line against NetSuite purchase orders.",
      weakThemeTitle: "Multi-currency tax rounding friction",
      weakThemeStatusLabel: "Proposed",
      gateFooterNote: "Brief export stays server-locked until 0 proposed themes remain",
    },
    howItWorksTitle: "How it works",
    howItWorksSubtitle:
      "Models propose claims and clusters, deterministic code verifies every quote and count, and you decide what enters the brief",
    stepPrefix: "Step",
    steps: [
      {
        num: "01",
        title: "Upload & scrub locally",
        detail:
          "Add 5 to 25 interviews (.txt, .vtt, .md, or pasted notes). Emails, phones, URLs, long digit IDs, and listed names are scrubbed before any network call.",
      },
      {
        num: "02",
        title: "Extract candidate claims",
        detail:
          "Free-tier models tag pains, objections, paid signals, polite hypotheticals, and hypothesis stances without computing counts.",
      },
      {
        num: "03",
        title: "Verify quotes in code",
        detail:
          "Exact normalized substring and speaker checks route paraphrases into the Unverified tray; SQL counts unique ready participants.",
      },
      {
        num: "04",
        title: "Judge in Review Gate",
        detail:
          "Approve, merge, split, rename, or reject every proposed theme. Brief generation stays locked on the server until zero undecided themes remain.",
      },
      {
        num: "05",
        title: "Lock & export brief",
        detail:
          "Re-verify every narrative quote and count in code, then export Markdown and JSON alongside an append-only audit log.",
      },
    ],
    timeSavedTitle: "Time saved (12-interview stopwatch trial)",
    timeSavedSubtitle:
      "2-reviewer protocol on the same 12 benchmark interviews comparing manual synthesis against VeriSynth including Review Gate time. Measured results publish here once logged",
    timeSavedStatus: "Stopwatch trial pending (T-030)",
    timeSavedCards: [
      {
        label: "Manual baseline (12 interviews)",
        value: "Not yet measured",
      },
      {
        label: "VeriSynth incl. Review Gate",
        value: "Not yet measured",
      },
      {
        label: "Measured difference",
        value: "Pending 2+ trials",
      },
    ],
    timeSavedBody:
      "No projected or assumed savings are shown. Once 2 paired manual and VeriSynth runs are timed using the trial sheet, exact mean, min, and max minutes will appear here.",
    responsibleSummaryTitle: "Responsible AI & privacy boundary",
    responsibleSummarySubtitle:
      "Built for honest founder judgment using free-tier or open-weight models and zero cross-run memory",
    responsibleSummaryItems: [
      {
        title: "Local scrub before network",
        detail:
          "PII regexes and user-listed names run locally first. Unlisted context clues can still remain, so avoid sensitive third-party data.",
      },
      {
        title: "Code-verified evidence",
        detail:
          "Every displayed quote matches an exact normalized interviewee turn, and polite hypotheticals never count as hypothesis support.",
      },
      {
        title: "Free-tier models only",
        detail:
          "Automatic failover across Gemini, Groq, NVIDIA NIM, OpenRouter free tiers, and local Ollama. Per-run calls and tokens appear in the final brief.",
      },
      {
        title: "24-hour ephemeral memory",
        detail:
          "No user accounts and no cross-run learning. Runs expire automatically after 24 hours or immediately via Delete this run.",
      },
    ],
    openDisclosureCta: "Read full Responsible AI disclosure",
  },
  newRun: {
    heading: "Start a new synthesis run",
    subheading:
      "Write your beliefs upfront, add 5-25 interviews, and review the privacy boundary before any external model sees scrubbed text.",
    card1Title: "1. Hypotheses to test",
    card1Helper:
      'State 1 to 3 concrete beliefs before analysis to avoid confirmation bias (for example: "Ops teams spend 3+ hours every week manually reconciling vendor PDFs").',
    hypothesisPlaceholder: "Enter a specific hypothesis (10-240 characters)",
    addHypothesis: "Add hypothesis",
    removeHypothesis: "Remove",
    card2Title: "2. Customer interviews",
    card2Helper:
      "Add 5 to 25 interviews (.txt, .vtt, .md, <= 1 MB each). Interviews under 150 words are marked too_short and excluded from participant denominators.",
    card2HelperWithAudio:
      "Add 5 to 25 interviews (.txt, .vtt, .md <= 1 MB; or .mp3, .wav, .m4a <= 25 MB via Groq Whisper). Transcripts under 150 words are marked too_short.",
    tabDrop: "Upload files",
    tabPaste: "Paste notes",
    dropTitle: "Drag & drop .txt, .vtt, or .md files here",
    dropTitleWithAudio: "Drag & drop .txt, .vtt, .md, .mp3, .wav, or .m4a files here",
    dropSubtitle:
      "Or browse from your computer. Files stay in browser memory until you click Start analysis.",
    browseFiles: "Choose files",
    pasteLabelPlaceholder: "Optional, e.g. P01",
    pasteTextPlaceholder: "Paste interview transcript or field notes",
    pasteAddButton: "Add pasted interview",
    emptyInterviews: "No interviews yet.",
    minProgressSuffix: "of 5 minimum ready interviews",
    removeInterview: "Remove",
    tooShortTag: "Too short (<150 words)",
    audioPendingTag: "Audio · Groq Whisper",
    audioSubtleWarning:
      "Audio uploads go to Groq Whisper for transcription before local PII scrubbing; speaker diarization is not performed.",
    duplicateWarning: "Possible duplicate transcript content",
    card3Title: "3. Privacy & PII scrubbing",
    namesLabel: "Optional names to remove before network calls",
    namesHelper:
      "Emails, phone numbers, URLs, and 6+ digit IDs are scrubbed locally. Add up to 30 participant or company names (2-60 characters each) to replace with [NAME].",
    namePlaceholder: "Type a name and press Enter",
    addNameButton: "Add name",
    consentLabel:
      "I confirm these transcripts contain no unauthorized third-party personal data, and I understand scrubbed text may be sent to free-tier providers (Gemini, Groq, NVIDIA NIM, OpenRouter) which may use free-tier inputs under their terms.",
    consentRequired: "Please accept the privacy notice before starting.",
    learnResponsibleAi: "Read Responsible AI & Data Disclosure",
    startButton: "Start analysis",
    startingButton: "Creating run and uploading",
    missingPrefix: "Before starting:",
  },
  processing: {
    heading: "Analyzing interviews",
    subheading:
      "Every quote extracted by the model is checked locally against scrubbed transcripts before entering themes.",
    providerPrefix: "Active provider:",
    providerWaiting: "Waiting for provider assignment",
    coldStartNotice: "Server is waking up or waiting in the queue — thanks for holding.",
    collapsedLogTitle: "Diagnostic event log",
    noEventsYet: "Waiting for initial pipeline events",
    retryButton: "Retry stage",
    retryingButton: "Retrying",
    startOverButton: "Start over",
    failedRetryableTitle: "Pipeline paused — recoverable failure",
    failedFinalTitle: "Pipeline cannot continue",
    redirectingNote: "Verification and clustering complete — opening Review Gate",
    deleteConfirmTitle: "Delete this run?",
    deleteConfirmBody:
      "This permanently deletes the run, scrubbed transcripts, claims, themes, and audit history from the server.",
    deleteCancel: "Cancel",
    deleteConfirmAction: "Delete permanently",
  },
  expired: {
    heading: "Run not found or expired",
    body: "This run no longer exists. Runs are deleted automatically after 24 hours or when manually removed.",
    cta: "Start a new run",
  },
  review: {
    heading: "Review Gate",
    lockButton: "Lock & generate brief",
    lockingButton: "Locking review",
    viewBriefButton: "View final brief",
    lockedBannerTitle: "Review locked",
    lockedBannerBody: "Decisions are frozen and undo is disabled for locked runs.",
    shortcutsButton: "Shortcuts (?)",
    hypothesesTitle: "Hypothesis audit",
    howComputedButton: "How computed",
    howComputedTitle: "How hypothesis verdicts are computed",
    howComputedRules: [
      "Participant counts come strictly from SQL over unique ready interviewees (>=150 words) with verified quotes (never from the LLM).",
      "Supported: supporting unique share >= 50% and contradicting share < 20%.",
      "Contradicted: contradicting unique share >= 30% and strictly more contradicting than supporting participants.",
      "Insufficient: combined decisive share (support + contradict) < 30%; polite hypotheticals count as soft only and never support.",
      "Mixed: all other decisive evidence patterns.",
    ],
    themesTitle: "Themes",
    rejectedSectionTitle: "Rejected themes",
    emptyThemesTitle: "No verifiable themes found — add more interviews or detail",
    emptyThemesBody:
      "None of the extracted statements formed a verified theme. Inspect the unverified tray or start a new run.",
    startOverCta: "Start over",
    tabEvidence: "Verified evidence",
    tabUnverified: "Unverified tray",
    unverifiedNote: "Excluded from counts — failed deterministic transcript verification",
    emptyEvidence: "Select a theme to inspect verified quotes grouped by participant",
    emptyUnverified: "Every extracted quote matched an exact scrubbed transcript segment",
    jumpToContext: "Jump to context",
    hideContext: "Hide context",
    approveAction: "Approve",
    rejectAction: "Reject",
    renameAction: "Rename",
    mergeAction: "Merge",
    splitAction: "Split",
    mergeStartMode: "Merge themes",
    mergeConfirmSelection: "Merge selected",
    mergeCancelSelection: "Cancel merge",
    rejectNotePlaceholder: "Optional one-line reject reason",
    rejectConfirm: "Confirm reject",
    cancelAction: "Cancel",
    saveAction: "Save",
    undoAction: "Undo",
    approvedToast: "Theme approved",
    rejectedToast: "Theme rejected",
    renamedToast: "Theme renamed",
    undoneToast: "Decision undone",
    mergedToast: "Themes merged into new proposal",
    splitToast: "Theme split into new proposals",
    conflictToast: "Updated elsewhere — refreshed",
    mergeModalTitle: "Merge themes",
    mergeNewTitleLabel: "Merged theme title (3-80 characters)",
    mergeSubmitButton: "Merge themes",
    splitDrawerTitle: "Split theme",
    splitAddGroupButton: "Add group",
    splitSubmitButton: "Split theme",
    shortcutsModalTitle: "Review Gate keyboard shortcuts",
    backToThemesMobile: "Back to themes",
  },
  brief: {
    heading: "Decision brief",
    generatingTitle: "Generating and re-verifying decision brief",
    generatingSubtitle:
      "Drafting synthesis solely from approved themes and checking every quote and number against SQL records.",
    downloadMd: "Download .md",
    downloadingMd: "Preparing .md",
    downloadJson: "Download .json",
    printButton: "Print",
    viewAuditLog: "View audit log",
    backToReview: "Review Gate",
    runFactsTitle: "Run facts",
    executiveSummaryTitle: "Executive summary",
    hypothesesTitle: "Hypothesis verdicts",
    approvedThemesTitle: "Approved themes",
    noApprovedThemes: "No themes were approved during human review.",
    contradictionsTitle: "Contradictions & weak signals",
    rejectedAppendixTitle: "What founder rejected (Appendix)",
    noRejectedThemes: "No themes were rejected.",
    noReasonNoted: "No reason noted",
    methodNoteTitle: "How this was verified",
    templateNotice:
      "Deterministic template fallback used where providers were unavailable or narrative verification fell back.",
  },
  audit: {
    heading: "Audit log",
    subheading:
      "Append-only history of every human review decision, merge, split, rename, lock, and stage retry.",
    backToBrief: "View brief",
    backToReview: "Review Gate",
    exportCsv: "Export CSV",
    emptyTitle: "No decisions yet.",
    emptyBody:
      "Decisions appear here as you approve, reject, rename, merge, split, or lock themes in the Review Gate.",
    filterAll: "All",
    colTime: "Time",
    colAction: "Action",
    colTheme: "Theme",
    colChange: "Before → After",
    colNote: "Note",
    previousPage: "Previous",
    nextPage: "Next",
  },
  responsibleAi: {
    title: "Responsible AI & Privacy Boundary",
    bullets: [
      "Local scrubbing runs before any LLM call: emails, phones, URLs, long digit IDs, and listed names are replaced cleanly with placeholders.",
      "Unlisted names or indirect context clues may still remain; do not upload sensitive third-party personal data without permission.",
      "Free-tier providers (Google AI Studio Gemini, Groq, NVIDIA NIM, OpenRouter) power synthesis with automatic failover; free tiers may log inputs per provider terms.",
      "Counts come strictly from deterministic SQL queries and quotes appear only when verified as exact normalized substrings of interviewee text.",
      "No accounts or cross-run AI memory: data expires automatically after 24 hours or immediately when you click Delete this run.",
    ],
    close: "Close",
  },
} as const;
