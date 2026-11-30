import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { Card } from "@/components/ui";
import { COPY } from "@/lib/copy";

export default function ExpiredPage() {
  return (
    <AppShell>
      <div className="mx-auto max-w-xl">
        <Card className="space-y-4">
          <h1 className="font-serif text-2xl text-ink sm:text-3xl">{COPY.expired.heading}</h1>
          <p className="text-base text-muted">{COPY.expired.body}</p>
          <div className="pt-2">
            <Link
              href="/new"
              className="inline-flex min-h-[40px] items-center justify-center rounded-button bg-accent px-4 py-2 text-sm font-medium text-surface transition-colors duration-fast hover:opacity-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-paper"
            >
              {COPY.expired.cta}
            </Link>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
