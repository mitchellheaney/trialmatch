"use client";

import { useMutation } from "@tanstack/react-query";
import type { FormEvent } from "react";

import { MatchResults } from "~/app/_components/match/MatchResults";
import { Button } from "~/app/_components/ui/Button";
import { Disclaimer } from "~/app/_components/ui/Disclaimer";
import { FormMessage } from "~/app/_components/ui/FormMessage";
import { Label } from "~/app/_components/ui/Label";
import { Textarea } from "~/app/_components/ui/Textarea";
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
 * The note form and, once a run succeeds, its ranked trials. Renders two
 * cells of the page's grid, so the results can span the full sheet.
 */
export function MatchForm() {
  const trpc = useTRPC();
  const run = useMutation(trpc.match.run.mutationOptions());

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    run.mutate({ note: String(form.get("note") ?? "") });
  }

  return (
    <>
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
          readOnly={run.isPending}
          className="read-only:bg-field read-only:text-ink-muted"
          placeholder="e.g. 58-year-old woman, stage IIIB non-small cell lung cancer, EGFR and ALK negative. Progressed after carboplatin/pemetrexed. No immunotherapy to date."
        />
        {run.isError && (
          <FormMessage tone="error">{errorText(run.error)}</FormMessage>
        )}
        <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
          <Button type="submit" disabled={run.isPending}>
            {run.isPending ? "Finding trials…" : "Find matching trials"}
          </Button>
          {/* Always mounted, so screen readers announce the text when it appears. */}
          <p role="status" className="copy-body">
            {run.isPending &&
              "Checking trials against the note. This usually takes about a minute."}
          </p>
        </div>
        <Disclaimer />
      </form>
      {run.isSuccess && <MatchResults result={run.data} />}
    </>
  );
}
