"use client";

import { Button, Modal } from "@/components/ui";
import { COPY } from "@/lib/copy";

export interface ShortcutsModalProps {
  open: boolean;
  onClose: () => void;
}

const SHORTCUTS = [
  { keys: "Up / Down", action: "Select previous or next active theme" },
  { keys: "A", action: "Approve the selected theme" },
  { keys: "R", action: "Open inline reject note for the selected theme" },
  { keys: "Enter", action: "Confirm inline reject or rename" },
  { keys: "?", action: "Toggle keyboard shortcuts help" },
  { keys: "Esc", action: "Close active dialog or inline editor" },
] as const;

export function ShortcutsModal({ open, onClose }: ShortcutsModalProps) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      title={COPY.review.shortcutsModalTitle}
      footer={
        <Button variant="primary" onClick={onClose}>
          Close
        </Button>
      }
    >
      <ul className="divide-y divide-rule">
        {SHORTCUTS.map((item) => (
          <li key={item.keys} className="flex items-center justify-between gap-4 py-2.5 text-sm">
            <span className="text-ink">{item.action}</span>
            <kbd className="shrink-0 rounded-button border border-rule bg-paper px-2 py-0.5 font-mono text-xs text-ink">
              {item.keys}
            </kbd>
          </li>
        ))}
      </ul>
    </Modal>
  );
}
