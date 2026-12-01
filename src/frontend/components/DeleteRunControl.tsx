"use client";

import { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { Trash2 } from "lucide-react";
import { Button, Modal } from "@/components/ui";
import { ApiClientError, deleteRun } from "@/lib/api";
import { COPY } from "@/lib/copy";

export interface DeleteRunControlProps {
  runId: string;
  token: string | null;
  onError?: (message: string) => void;
}

export function DeleteRunControl({ runId, token, onError }: DeleteRunControlProps) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const handleConfirm = useCallback(async () => {
    if (!token || deleting) return;
    setDeleting(true);
    try {
      await deleteRun(runId, token);
      router.replace("/");
    } catch (err) {
      setDeleting(false);
      setOpen(false);
      onError?.(err instanceof ApiClientError ? err.message : "Failed to delete run.");
    }
  }, [deleting, onError, router, runId, token]);

  return (
    <>
      <Button
        variant="danger-outline"
        onClick={() => setOpen(true)}
        disabled={!token}
        className="px-3 text-xs"
      >
        <Trash2 className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
        <span>{COPY.brand.deleteRunButton}</span>
      </Button>

      <Modal
        open={open}
        onClose={() => !deleting && setOpen(false)}
        title={COPY.processing.deleteConfirmTitle}
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)} disabled={deleting}>
              {COPY.processing.deleteCancel}
            </Button>
            <Button
              variant="danger-outline"
              onClick={() => void handleConfirm()}
              disabled={deleting}
            >
              {COPY.processing.deleteConfirmAction}
            </Button>
          </>
        }
      >
        <p>{COPY.processing.deleteConfirmBody}</p>
      </Modal>
    </>
  );
}
