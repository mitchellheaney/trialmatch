"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import {
  type MouseEvent,
  type SyntheticEvent,
  useEffect,
  useId,
  useRef,
  useTransition,
} from "react";

import { Button } from "~/app/_components/ui/Button";
import { FormMessage } from "~/app/_components/ui/FormMessage";
import { useTRPC } from "~/trpc/react";

/**
 * The delete cell at the end of a history row: a quiet trash button that
 * opens a centred confirm dialog before it removes the saved run.
 */
export function DeleteRunButton({ id, title }: { id: string; title: string }) {
  const trpc = useTRPC();
  const router = useRouter();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const trashRef = useRef<HTMLButtonElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const headingId = useId();
  const descriptionId = useId();
  const [refreshing, startRefresh] = useTransition();

  const remove = useMutation(
    trpc.history.remove.mutationOptions({
      // The list is a Server Component; refreshing re-renders it without the run.
      onSuccess: () => startRefresh(() => router.refresh()),
    }),
  );
  const busy = remove.isPending || refreshing;

  // Normally the refreshed list unmounts this row; close only if it survives.
  useEffect(() => {
    if (remove.isSuccess && !refreshing) dialogRef.current?.close();
  }, [remove.isSuccess, refreshing]);

  function open() {
    remove.reset();
    dialogRef.current?.showModal();
    // React does not emit the autofocus attribute that showModal() reads.
    cancelRef.current?.focus();
  }

  function close() {
    if (!busy) dialogRef.current?.close();
  }

  function onCancel(event: SyntheticEvent) {
    if (busy) event.preventDefault();
  }

  function onBackdropClick(event: MouseEvent<HTMLDialogElement>) {
    if (event.target === event.currentTarget) close();
  }

  return (
    <div className="flex border-l border-rule">
      <button
        ref={trashRef}
        type="button"
        aria-label={`Delete search: ${title}`}
        aria-haspopup="dialog"
        onClick={open}
        className="flex w-12 cursor-pointer items-center justify-center text-ink-muted -outline-offset-2 transition-colors hover:bg-field hover:text-ink focus-visible:text-ink sm:w-16"
      >
        <TrashIcon />
      </button>
      <dialog
        ref={dialogRef}
        aria-labelledby={headingId}
        aria-describedby={descriptionId}
        onCancel={onCancel}
        onClose={() => trashRef.current?.focus()}
        onClick={onBackdropClick}
        className="m-auto w-[calc(100%-2rem)] max-w-md border border-rule-strong bg-paper p-0 text-ink shadow-[0_2px_4px_-2px_oklch(0.25_0.055_262/0.12),0_24px_60px_-24px_oklch(0.25_0.055_262/0.28)] backdrop:bg-ink/40"
      >
        <div className="flex flex-col gap-5 p-5 sm:p-7">
          <div className="flex flex-col gap-3">
            <h2 id={headingId} className="display text-3xl text-ink">
              Delete this search?
            </h2>
            <p className="font-display text-lg leading-snug font-bold text-pretty wrap-break-word text-ink [font-stretch:85%]">
              &ldquo;{title}&rdquo;
            </p>
            <p id={descriptionId} className="copy-body">
              Its note and ranked trials will be removed. This can&rsquo;t be
              undone.
            </p>
          </div>
          {remove.isError && (
            <FormMessage tone="error">
              Couldn&rsquo;t delete this search. Try again.
            </FormMessage>
          )}
          <div className="flex flex-col-reverse gap-2.5 sm:flex-row sm:justify-end">
            <Button
              ref={cancelRef}
              variant="outline"
              disabled={busy}
              onClick={close}
              className="w-full sm:w-auto"
            >
              Cancel
            </Button>
            <Button
              disabled={busy}
              onClick={() => remove.mutate({ id })}
              className="w-full sm:w-auto"
            >
              {busy ? "Deleting…" : "Delete"}
            </Button>
          </div>
        </div>
      </dialog>
    </div>
  );
}

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="size-5 shrink-0">
      <path
        d="M4 7h16M9.5 7V4.5h5V7M6 7l1 13h10l1-13M10 11v5.5M14 11v5.5"
        fill="none"
        stroke="currentColor"
        strokeWidth={1.6}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
