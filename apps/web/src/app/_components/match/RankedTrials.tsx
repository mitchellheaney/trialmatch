"use client";

import { useMemo, useState } from "react";

import {
  type FilterDraft,
  TrialFilters,
} from "~/app/_components/match/TrialFilters";
import { TrialResult } from "~/app/_components/match/TrialResult";
import { Button } from "~/app/_components/ui/Button";
import {
  countByVerdict,
  filterTrials,
  isFiltering,
  NO_FILTER,
  parseMinScore,
  rankTrials,
} from "~/lib/trialFilter";
import type { RankedTrial } from "~/server/agent";

const NO_DRAFT: FilterDraft = { verdicts: NO_FILTER.verdicts, minScore: "" };

/**
 * The ranked trials under a filter strip. Filtering hides trials but never
 * renumbers them: each keeps its rank from the full list.
 */
export function RankedTrials({ trials }: { trials: RankedTrial[] }) {
  const entries = useMemo(() => rankTrials(trials), [trials]);
  const counts = useMemo(() => countByVerdict(entries), [entries]);
  const [draft, setDraft] = useState(NO_DRAFT);

  const filter = {
    verdicts: draft.verdicts,
    minScore: parseMinScore(draft.minScore),
  };
  const shown = filterTrials(entries, filter);
  const reset = isFiltering(filter) ? () => setDraft(NO_DRAFT) : null;

  return (
    <>
      <TrialFilters
        draft={draft}
        onChange={setDraft}
        counts={counts}
        shown={shown.length}
        total={entries.length}
        onReset={reset}
      />
      {shown.length > 0 ? (
        <ol>
          {shown.map(({ trial, rank, verdict }) => (
            <TrialResult
              key={trial.nctId}
              trial={trial}
              rank={rank}
              verdict={verdict}
            />
          ))}
        </ol>
      ) : (
        <div className="grid grid-cols-[3.5rem_minmax(0,1fr)] border-b border-rule-strong sm:grid-cols-[4.5rem_minmax(0,1fr)]">
          <span aria-hidden="true" className="border-r border-rule" />
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2 px-4 py-6 sm:px-6">
            <p className="copy-body">No trials match these filters.</p>
            {reset ? (
              <Button variant="text" onClick={reset}>
                Reset filters
              </Button>
            ) : null}
          </div>
        </div>
      )}
    </>
  );
}
