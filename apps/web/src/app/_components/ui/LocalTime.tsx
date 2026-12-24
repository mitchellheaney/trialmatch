"use client";

import { useSyncExternalStore } from "react";

const noSubscription = () => () => {};

/**
 * A timestamp in the reader's own locale and timezone. The reader's
 * timezone is only known in the browser, so the server and the hydration
 * pass print it in UTC instead, naming the zone whenever a clock time shows
 * so the prerendered text is never wrong.
 */
export function LocalTime({
  dateTime,
  format,
  className,
}: {
  /** An ISO 8601 timestamp. */
  dateTime: string;
  format: Intl.DateTimeFormatOptions;
  className?: string;
}) {
  const inBrowser = useSyncExternalStore(
    noSubscription,
    () => true,
    () => false,
  );
  const shown = inBrowser
    ? new Intl.DateTimeFormat(undefined, format)
    : new Intl.DateTimeFormat("en-GB", {
        ...format,
        timeZone: "UTC",
        timeZoneName: format.hour ? "short" : format.timeZoneName,
      });

  return (
    <time dateTime={dateTime} className={className}>
      {shown.format(new Date(dateTime))}
    </time>
  );
}
