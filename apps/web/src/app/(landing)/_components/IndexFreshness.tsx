"use client";

import { useSyncExternalStore } from "react";

import { cn } from "~/lib/cn";

// The sync runs daily at 06:00 UTC; a day and a half allows for one slow run.
const STALE_AFTER_MS = 36 * 60 * 60 * 1000;

const noSubscription = () => () => {};

/**
 * When the trial index was last refreshed, in the reader's own timezone,
 * beside a status dot that pulses green while the daily sync is on time and
 * turns amber once it is overdue. The prerendered HTML shows UTC, because
 * the reader's timezone and clock are only known in the browser.
 */
export function IndexFreshness({ refreshedAt }: { refreshedAt: string }) {
  const at = new Date(refreshedAt);
  const fresh = useSyncExternalStore(
    noSubscription,
    () => Date.now() - at.getTime() < STALE_AFTER_MS,
    () => null,
  );
  const inBrowser = fresh !== null;
  const shown = new Intl.DateTimeFormat(inBrowser ? undefined : "en-GB", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZone: inBrowser ? undefined : "UTC",
    timeZoneName: "short",
  }).format(at);

  return (
    <span className="mt-1.5 flex items-center gap-2 text-sm font-normal text-ink-muted">
      <span
        aria-hidden="true"
        className={cn(
          "size-2 shrink-0 rounded-full",
          fresh === null && "bg-rule-strong",
          fresh === true && "live-pulse bg-met",
          fresh === false && "bg-unknown",
        )}
      />
      <span>
        {fresh === false ? "Last refreshed" : "Refreshed"}{" "}
        <time dateTime={refreshedAt}>{shown}</time>
      </span>
    </span>
  );
}
