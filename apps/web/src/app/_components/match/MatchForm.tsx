"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import {
  type FormEvent,
  useEffect,
  useRef,
  useState,
  useTransition,
} from "react";

import { MatchProgress } from "~/app/_components/match/MatchProgress";
import { Button } from "~/app/_components/ui/Button";
import { Disclaimer } from "~/app/_components/ui/Disclaimer";
import { FormMessage } from "~/app/_components/ui/FormMessage";
import { Label } from "~/app/_components/ui/Label";
import { Textarea } from "~/app/_components/ui/Textarea";
import { EXAMPLE_NOTE, MAX_NOTE_CHARS } from "~/lib/patientNote";
import { useTRPC } from "~/trpc/react";

// The GPU idles down 5 minutes after its last call. Next keeps /match mounted
// while hidden and reruns this effect on each return, so a return after 2
// minutes wakes it again, leaving time to paste a note before it would sleep.
const WAKE_AGAIN_AFTER_MS = 2 * 60_000;
let wokeAt = -Infinity;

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

/** Scrolls the run's progress into view when it appears, on short screens. */
function revealOnMount(element: HTMLDivElement | null) {
  if (!element) return;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  element.scrollIntoView({
    block: "nearest",
    behavior: reduce ? "auto" : "smooth",
  });
}

/**
 * The note form. A successful run is saved, and the form opens it at
 * /history/<id>, staying busy until that page has loaded.
 */
export function MatchForm() {
  const trpc = useTRPC();
  const router = useRouter();
  const [opening, startOpening] = useTransition();
  const [note, setNote] = useState("");
  const noteField = useRef<HTMLTextAreaElement>(null);
  const run = useMutation(
    trpc.match.run.mutationOptions({
      onSuccess: ({ id }) => startOpening(() => router.push(`/history/${id}`)),
    }),
  );
  const { mutate: warm } = useMutation(trpc.match.warm.mutationOptions());
  useEffect(() => {
    if (Date.now() - wokeAt < WAKE_AGAIN_AFTER_MS) return;
    wokeAt = Date.now();
    warm();
  }, [warm]);
  // Not `isSuccess`: Next.js keeps this page mounted after you leave it, so
  // a finished run must not leave the form locked when you come back.
  const busy = run.isPending || opening;

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    run.mutate({ note });
  }

  function fillExample() {
    setNote(EXAMPLE_NOTE);
    noteField.current?.focus();
  }

  return (
    <form
      onSubmit={onSubmit}
      className="flex flex-col gap-4 px-4 py-8 sm:px-6 sm:py-10 lg:border-r lg:border-rule"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <Label htmlFor="patient-note" className="whitespace-nowrap">
          Source document · patient note
        </Label>
        <span className="field-label whitespace-nowrap">
          Synthetic patients only
        </span>
      </div>
      <Textarea
        ref={noteField}
        id="patient-note"
        name="note"
        value={note}
        onChange={(event) => setNote(event.target.value)}
        rows={12}
        required
        readOnly={busy}
        // Seven lines on phones, so the button and the progress below it
        // stay on screen.
        className="read-only:bg-field read-only:text-ink-muted max-sm:h-[13.5rem]"
        placeholder={`e.g. ${EXAMPLE_NOTE}`}
      />
      {run.isError && (
        <FormMessage tone="error">{errorText(run.error)}</FormMessage>
      )}
      <div>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
          <Button type="submit" disabled={busy}>
            {busy ? "Finding trials…" : "Find matching trials"}
          </Button>
          {/* Only while empty, so it never overwrites a note being written. */}
          {!note && (
            <button
              type="button"
              onClick={fillExample}
              className="text-sm font-semibold text-pen underline decoration-1 underline-offset-[0.2em] hover:text-pen-hover pointer-coarse:min-h-11"
            >
              Use an example note
            </button>
          )}
        </div>
        {busy && (
          <div ref={revealOnMount}>
            <MatchProgress opening={opening} />
          </div>
        )}
      </div>
      {/* Always mounted, so screen readers announce the text when it changes. */}
      <p role="status" className="sr-only">
        {opening
          ? "Saved to your history. Opening the ranked trials."
          : run.isPending && "Finding trials."}
      </p>
      <Disclaimer />
    </form>
  );
}
