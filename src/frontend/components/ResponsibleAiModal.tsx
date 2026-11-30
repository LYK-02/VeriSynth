"use client";

import { COPY } from "@/lib/copy";
import { Button, Modal } from "@/components/ui";

export interface ResponsibleAiModalProps {
  open: boolean;
  onClose: () => void;
}

export function ResponsibleAiModal({ open, onClose }: ResponsibleAiModalProps) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      title={COPY.responsibleAi.title}
      footer={
        <Button variant="primary" onClick={onClose}>
          {COPY.responsibleAi.close}
        </Button>
      }
    >
      <ul className="list-disc space-y-2.5 pl-5 text-sm leading-relaxed text-ink">
        {COPY.responsibleAi.bullets.map((bullet, idx) => (
          <li key={idx}>{bullet}</li>
        ))}
      </ul>
    </Modal>
  );
}
