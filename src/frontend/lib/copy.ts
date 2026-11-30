/** Centralized UI copy per docs/development/CODING_STANDARDS.md. */

export const COPY = {
  brand: {
    wordmark: "VeriSynth",
    tagline: "Interview synthesis you can verify",
    freeModelsBadge: "Free models only",
    responsibleAiLink: "Responsible AI",
    repoLink: "GitHub",
    repoUrl: "https://github.com/laik/VeriSynth",
    deleteRunButton: "Delete this run",
  },
  home: {
    headline: "Interview synthesis you can verify",
    subhead:
      "Test your product hypotheses against real interview transcripts. Quotes are deterministically verified, participant counts come strictly from code, and you approve every theme before a brief is written.",
    ctaNew: "Use my interviews",
    ctaDemo: "Try the 12-interview benchmark",
    demoCreating: "Loading benchmark interviews...",
  },
  newRun: {
    heading: "Start a new synthesis run",
    subheading:
      "Write your beliefs upfront, add 5-25 interviews, and review the privacy boundary before any external model sees scrubbed text.",
    card1Title: "1. Hypotheses to test",
    card1Helper:
      'State 1 to 3 concrete beliefs before analysis to avoid confirmation bias (for example: "Ops teams spend 3+ hours every week manually reconciling vendor PDFs").',
    hypothesisPlaceholder: "Enter a specific hypothesis (10-240 characters)...",
    addHypothesis: "Add hypothesis",
    removeHypothesis: "Remove",
    card2Title: "2. Customer interviews",
    card2Helper:
      "Add 5 to 25 interviews (.txt, .vtt, .md, <= 1 MB each). Interviews under 150 words are marked too_short and excluded from participant denominators.",
    tabDrop: "Upload files",
    tabPaste: "Paste notes",
    dropTitle: "Drag & drop .txt, .vtt, or .md files here",
    dropSubtitle:
      "Or browse from your computer. Files stay in browser memory until you click Start analysis.",
    browseFiles: "Choose files",
    pasteLabelPlaceholder: "Participant label (optional, e.g. P01)",
    pasteTextPlaceholder: "Paste interview transcript or field notes...",
    pasteAddButton: "Add pasted interview",
    emptyInterviews: "No interviews yet.",
    minProgressSuffix: "of 5 minimum ready interviews",
    removeInterview: "Remove",
    tooShortTag: "Too short (<150 words)",
    duplicateWarning: "Possible duplicate transcript content detected.",
    card3Title: "3. Privacy & PII scrubbing",
    namesLabel: "Optional names to remove before network calls",
    namesHelper:
      "Emails, phone numbers, URLs, and 6+ digit IDs are scrubbed locally. Add up to 30 participant or company names (2-60 characters each) to replace with [NAME].",
    namePlaceholder: "Type a name and press Enter...",
    addNameButton: "Add name",
    consentLabel:
      "I confirm these transcripts contain no unauthorized third-party personal data, and I understand scrubbed text may be sent to free-tier providers (Gemini, Groq, NVIDIA NIM, OpenRouter) which may use free-tier inputs under their terms.",
    consentRequired: "Please accept the privacy notice before starting.",
    learnResponsibleAi: "Read Responsible AI & Data Disclosure",
    startButton: "Start analysis",
    startingButton: "Creating run & uploading...",
    missingPrefix: "Before starting:",
  },
  processing: {
    heading: "Analyzing interviews",
    subheading:
      "Every quote extracted by the model is checked locally against scrubbed transcripts before entering themes.",
    providerPrefix: "Active provider:",
    providerWaiting: "Waiting for provider assignment...",
    coldStartNotice: "Server is waking up or waiting in the queue — thanks for holding.",
    collapsedLogTitle: "Diagnostic event log",
    noEventsYet: "Waiting for initial pipeline events...",
    retryButton: "Retry stage",
    retryingButton: "Retrying...",
    startOverButton: "Start over",
    failedRetryableTitle: "Pipeline paused — recoverable failure",
    failedFinalTitle: "Pipeline cannot continue",
    redirectingNote: "Verification and clustering complete — opening Review Gate...",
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
