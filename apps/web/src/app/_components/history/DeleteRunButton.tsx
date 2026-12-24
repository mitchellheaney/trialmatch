"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { type KeyboardEvent, useEffect, useRef, useState } from "react";

import { cn } from "~/lib/cn";
import { useTRPC } from "~/trpc/react";

/**
 * The delete cell at the end of a history row: a quiet trash button that
 * asks "Delete?" inline before it removes the saved run.
 */
export function DeleteRunButton({ id, title }: { id: string; title: string }) {
  const trpc = useTRPC();
  const router = useRouter();
  const [confirming, setConfirming] = useState(false);
  const trashRef = useRef<HTMLButtonElement>(null);
  const confirmRef = useRef<HTMLButtonElement>(null);
  const hasConfirmed = useRef(false);

  // Focus follows the swap: to Delete when asked, back to the trash on cancel.
  useEffect(() => {
    if (confirming) confirmRef.current?.focus();
    else if (hasConfirmed.current) trashRef.current?.focus();
    hasConfirmed.current ||= confirming;
  }, [confirming]);

  const remove = useMutation(
    trpc.history.remove.mutationOptions({
      // The list is a Server Component; refreshing re-renders it without the run.
      onSuccess: () => router.refresh(),
    }),
  );
  // Success keeps "Deleting…" up until the refreshed list unmounts this row.
  const busy = remove.isPending || remove.isSuccess;

  function cancel() {
    if (busy) return;
    remove.reset();
    setConfirming(false);
  }

  function onKeyDown(event: KeyboardEvent) {
    if (event.key === "Escape") cancel();
  }

  if (!confirming) {
    return (
      <div className="flex border-l border-rule">
        <button
          ref={trashRef}
          type="button"
          aria-label={`Delete search: ${title}`}
          onClick={() => setConfirming(true)}
          className="flex w-12 cursor-pointer items-center justify-center text-ink-muted -outline-offset-2 transition-colors hover:bg-field hover:text-ink focus-visible:text-ink sm:w-16"
        >
          <TrashIcon />
        </button>
      </div>
    );
  }

  return (
    <div
      role="group"
      aria-label={`Delete search: ${title}`}
      onKeyDown={onKeyDown}
      className="flex w-24 flex-col items-stretch justify-center gap-0.5 border-l border-rule bg-field px-1.5 py-2 sm:w-auto sm:flex-row sm:items-center sm:gap-1 sm:px-3"
    >
      <span
        role={remove.isError ? "alert" : undefined}
        className={cn(
          "field-label px-2 py-1 text-center sm:text-left",
          remove.isError ? "text-notmet" : "text-ink",
        )}
      >
        {remove.isError ? "Couldn't delete" : "Delete?"}
      </span>
      <button
        ref={confirmRef}
        type="button"
        disabled={busy}
        onClick={() => remove.mutate({ id })}
        className={actionClasses("text-pen hover:bg-pen-soft")}
      >
        {busy ? "Deleting…" : remove.isError ? "Retry" : "Delete"}
      </button>
      <button
        type="button"
        disabled={busy}
        onClick={cancel}
        className={actionClasses(
          "text-ink-muted hover:bg-paper hover:text-ink",
        )}
      >
        Cancel
      </button>
    </div>
  );
}

function actionClasses(tone: string) {
  return cn(
    "field-label cursor-pointer px-2 py-1.5 transition-colors disabled:cursor-default disabled:opacity-45",
    tone,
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
