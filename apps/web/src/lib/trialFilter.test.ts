import { describe, expect, it } from "vitest";

import type { TrialVerdict } from "~/lib/screening";
import {
  countByVerdict,
  filterTrials,
  isFiltering,
  NO_FILTER,
  parseMinScore,
  rankTrials,
  type TrialFilter,
} from "~/lib/trialFilter";

const met = { kind: "inclusion", verdict: "met" } as const;
const open = { kind: "inclusion", verdict: "unknown" } as const;
const rulesOut = { kind: "exclusion", verdict: "met" } as const;

/** Best first, as the agent ranks them. */
const TRIALS = [
  { id: "A", score: 1, criteria: [met] },
  { id: "B", score: 0.6, criteria: [met, open] },
  { id: "C", score: 0.2, criteria: [open] },
  { id: "D", score: 0, criteria: [] },
  { id: "E", score: -9.5, criteria: [met, rulesOut] },
];

const entries = rankTrials(TRIALS);

function filter(
  verdicts: TrialVerdict[],
  minScore: number | null = null,
): TrialFilter {
  return { verdicts: new Set(verdicts), minScore };
}

describe("rankTrials", () => {
  it("numbers trials from 1 and works out each verdict", () => {
    expect(
      entries.map(({ trial, rank, verdict }) => [trial.id, rank, verdict]),
    ).toEqual([
      ["A", 1, "eligible"],
      ["B", 2, "unknown"],
      ["C", 3, "unknown"],
      ["D", 4, "unknown"],
      ["E", 5, "excluded"],
    ]);
  });
});

describe("countByVerdict", () => {
  it("counts every trial under its verdict", () => {
    expect(countByVerdict(entries)).toEqual({
      eligible: 1,
      unknown: 3,
      excluded: 1,
    });
  });
});

describe("filterTrials", () => {
  it.each<[string, TrialFilter, string[]]>([
    ["no filter shows every trial", NO_FILTER, ["A", "B", "C", "D", "E"]],
    ["one verdict", filter(["unknown"]), ["B", "C", "D"]],
    ["two verdicts", filter(["eligible", "excluded"]), ["A", "E"]],
    ["no verdicts", filter([]), []],
    [
      "a minimum keeps scores equal to it",
      filter(["eligible", "unknown", "excluded"], 0.6),
      ["A", "B"],
    ],
    [
      "a minimum of 0 hides negative scores",
      filter(["eligible", "unknown", "excluded"], 0),
      ["A", "B", "C", "D"],
    ],
    ["no minimum keeps negative scores", filter(["excluded"], null), ["E"]],
    ["verdict and minimum together", filter(["unknown"], 0.2), ["B", "C"]],
    ["a minimum nothing reaches", filter(["eligible", "unknown"], 1), ["A"]],
  ])("%s", (_, trialFilter, ids) => {
    expect(filterTrials(entries, trialFilter).map((e) => e.trial.id)).toEqual(
      ids,
    );
  });

  it("keeps each trial's rank from the full list", () => {
    expect(filterTrials(entries, filter(["unknown"], 0.2))).toMatchObject([
      { rank: 2 },
      { rank: 3 },
    ]);
  });
});

describe("isFiltering", () => {
  it.each<[string, TrialFilter, boolean]>([
    ["no filter", NO_FILTER, false],
    ["a verdict turned off", filter(["eligible", "unknown"]), true],
    ["a minimum score", filter(["eligible", "unknown", "excluded"], 0), true],
  ])("%s", (_, trialFilter, expected) => {
    expect(isFiltering(trialFilter)).toBe(expected);
  });
});

describe("parseMinScore", () => {
  it.each<[string, number | null]>([
    ["", null],
    ["  ", null],
    ["abc", null],
    ["0", 0],
    ["0.35", 0.35],
    ["1", 1],
    ["1.5", 1],
    ["-2", 0],
  ])("reads %j as %s", (raw, expected) => {
    expect(parseMinScore(raw)).toBe(expected);
  });
});
