"use client";

import { useEffect, useState } from "react";

export const COLD_START_DELAY_MS = 5000;

/** Return true when `pending` remains active longer than `delayMs` (default 5 s). */
export function useColdStartNotice(pending: boolean, delayMs = COLD_START_DELAY_MS): boolean {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!pending) {
      setVisible(false);
      return;
    }
    const timer = window.setTimeout(() => setVisible(true), delayMs);
    return () => window.clearTimeout(timer);
  }, [delayMs, pending]);

  return pending && visible;
}
