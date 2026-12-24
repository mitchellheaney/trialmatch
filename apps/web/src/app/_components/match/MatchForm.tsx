"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState, useTransition } from "react";

import { MatchProgress } from "~/app/_components/match/MatchProgress";
import { Button } from "~/app/_components/ui/Button";
import { Disclaimer } from "~/app/_components/ui/Disclaimer";
import { FormMessage } from "~/app/_components/ui/FormMessage";
import { Label } from "~/app/_components/ui/Label";
import { Textarea } from "~/app/_components/ui/Textarea";
import { SLOW_AFTER_MS } from "~/lib/matchProgress";
import { MAX_NOTE_CHARS } from "~/lib/patientNote";
import { useTRPC } from "~/trpc/react";

type MatchError = { message: string; data?: { code: string } | null };

function errorText({ message, data }: MatchError) {
  switch (data?.code) {
    case "TOO_MANY_REQUESTS":
    case "GATEWAY_TIMEOUT":
    case "BAD_GATEWAY":
      return message;
    case "BAD_REQUEST":
      return `Enter a note between 1 and ${MAX_NOTE_CHARS.toLocaleString("en-US")} characters.`;
    default:
      return "Couldn't run the match. Try again.";
  }
}

/**
 * The note form. A successful run is saved, and the form opens it at
 * /history/<id>, staying busy until that page has loaded.
 */
export function MatchForm() {
  const trpc = useTRPC();
  const router = useRouter();
  const [opening, startOpening] = useTransition();
  const run = useMutation(
    trpc.match.run.mutationOptions({
      onSuccess: ({ id }) => startOpening(() => router.push(`/history/${id}`)),
    }),
  );
  // Not `isSuccess`: Next.js keeps this page mounted after you leave it, so
  // a finished run must not leave the form locked when you come back.
  const busy = run.isPending || opening;
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    if (!run.isPending) return;
    const id = setTimeout(() => setSlow(true), SLOW_AFTER_MS);
    return () => clearTimeout(id);
  }, [run.isPending]);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSlow(false);
    run.mutate({ note: String(form.get("note") ?? "") });
  }

  return (
    <form
      onSubmit={onSubmit}
      className="flex flex-col gap-4 px-4 py-8 sm:px-6 sm:py-10 lg:border-r lg:border-rule"
    >
      <div className="flex items-baseline justify-between gap-3">
        <Label htmlFor="patient-note">Source document · patient note</Label>
        <span className="field-label">Synthetic patients only</span>
      </div>
      <Textarea
        id="patient-note"
        name="note"
        rows={12}
        required
        readOnly={busy}
        className="read-only:bg-field read-only:text-ink-muted"
        placeholder="e.g. 58-year-old woman, stage IIIB non-small cell lung cancer, EGFR and ALK negative. Progressed after carboplatin/pemetrexed. No immunotherapy to date."
      />
      {run.isError && (
        <FormMessage tone="error">{errorText(run.error)}</FormMessage>
      )}
      <div>
        <Button type="submit" disabled={busy}>
          {busy ? "Finding trials…" : "Find matching trials"}
        </Button>
        {busy && <MatchProgress opening={opening} />}
      </div>
      {/* Always mounted, so screen readers announce the text when it changes. */}
      <p role="status" className="sr-only">
        {opening
          ? "Saved to your history. Opening the ranked trials."
          : run.isPending &&
            (slow
              ? "Still working. This is taking longer than usual."
              : "Finding trials. This usually takes about a minute.")}
      </p>
      <Disclaimer />
    </form>
  );
}
