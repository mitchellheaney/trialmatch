"use client";

import { useSyncExternalStore } from "react";

import { LocalTime } from "~/app/_components/ui/LocalTime";
import { cn } from "~/lib/cn";

// The sync runs daily at 06:00 UTC; a day and a half allows for one slow run.
const STALE_AFTER_MS = 36 * 60 * 60 * 1000;

const noSubscription = () => () => {};

const SHOWN_AS: Intl.DateTimeFormatOptions = {
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
  timeZoneName: "short",
};

/**
 * When the trial index was last refreshed, in the reader's own timezone,
 * beside a status dot that pulses green while the daily sync is on time and
 * turns amber once it is overdue. The prerendered HTML shows UTC, because
 * the reader's timezone and clock are only known in the browser.
 */
export function IndexFreshness({ refreshedAt }: { refreshedAt: string }) {
  const fresh = useSyncExternalStore(
    noSubscription,
    () => Date.now() - Date.parse(refreshedAt) < STALE_AFTER_MS,
    () => null,
  );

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
        <LocalTime dateTime={refreshedAt} format={SHOWN_AS} />
      </span>
    </span>
  );
}
