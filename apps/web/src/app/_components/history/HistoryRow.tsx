import Link from "next/link";

import { DeleteRunButton } from "~/app/_components/history/DeleteRunButton";
import { LocalTime } from "~/app/_components/ui/LocalTime";
import { PenArrow } from "~/app/_components/ui/PenArrow";
import { trialCountLabel } from "~/lib/trialCount";

/**
 * One saved run in the history list: a link laid out on the trial rows' code
 * column, with the date in that column and the title beside it, then a
 * delete cell beside the link (never inside it).
 */
export function HistoryRow({
  id,
  title,
  createdAt,
  trialCount,
}: {
  id: string;
  title: string;
  createdAt: Date;
  trialCount: number;
}) {
  const at = createdAt.toISOString();

  return (
    <li className="flex border-b border-rule">
      <Link
        href={`/history/${id}`}
        className="group grid min-w-0 flex-1 grid-cols-[3.5rem_minmax(0,1fr)_auto] -outline-offset-2 transition-colors hover:bg-field sm:grid-cols-[4.5rem_minmax(0,1fr)_auto]"
      >
        <span className="flex flex-col items-center justify-center gap-1 border-r border-rule py-4 leading-none">
          <LocalTime
            dateTime={at}
            format={{ day: "numeric" }}
            className="font-display text-2xl font-bold text-pen [font-stretch:80%]"
          />
          <LocalTime
            dateTime={at}
            format={{ month: "short" }}
            className="field-label"
          />
        </span>
        <span className="min-w-0 px-4 py-4 sm:px-6">
          <span className="block font-display text-lg leading-snug font-bold text-pretty wrap-break-word [font-stretch:85%] sm:text-xl">
            {title}
          </span>
          <span className="copy-fine mt-1 block">
            <LocalTime
              dateTime={at}
              format={{ hour: "numeric", minute: "2-digit" }}
            />
            {" · "}
            {trialCountLabel(trialCount)}
          </span>
        </span>
        <span className="flex items-center pr-4 text-pen sm:pr-6">
          <PenArrow
            direction="right"
            className="transition-transform duration-150 ease-out motion-safe:group-hover:translate-x-0.5"
          />
        </span>
      </Link>
      <DeleteRunButton id={id} title={title} />
    </li>
  );
}
