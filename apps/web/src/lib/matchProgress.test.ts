import { describe, expect, it } from "vitest";

import {
  OPENING_LINE,
  PROGRESS_LINES,
  expectation,
  formatElapsed,
  lineAt,
  lineSlot,
} from "~/lib/matchProgress";

const lineAfter = (ms: number) => lineAt(lineSlot(ms));

describe("the progress line", () => {
  it.each([
    [0, "Reading the note for age, sex and conditions"],
    [4_999, "Reading the note for age, sex and conditions"],
    [5_000, "Writing 3 to 5 search queries from the note"],
    [10_000, "Searching about 65,000 recruiting trials"],
    [25_000, "Re-ranking the closest 50 to keep the best 10"],
    [30_000, "Checking every criterion of the top 10 trials"],
    [35_999, "Checking every criterion of the top 10 trials"],
    [36_000, "Each criterion is met, not met or unknown"],
    [84_000, "Finished runs are saved to your history"],
  ])("after %i ms reads %j", (ms, line) => {
    expect(lineAfter(ms)).toBe(line);
  });

  it("follows the pipeline once, then cycles the checking lines", () => {
    expect(lineAfter(90_000)).toBe(lineAfter(30_000));
    expect(lineAfter(96_000)).toBe(lineAfter(36_000));
  });

  it("shows no line twice before 90 seconds", () => {
    const seen = new Set<string>();
    for (let ms = 0; ms < 90_000; ms += 1_000) seen.add(lineAfter(ms));
    expect(seen.size).toBe(PROGRESS_LINES.length);
  });

  it("never shows a staged line again once checking starts", () => {
    const staged = [0, 5_000, 10_000, 15_000, 20_000, 25_000].map(lineAfter);
    for (let ms = 30_000; ms <= 120_000; ms += 1_000) {
      expect(staged).not.toContain(lineAfter(ms));
    }
  });

  it("changes on every step, so no line seems stuck", () => {
    let changes = 0;
    for (let ms = 1_000; ms <= 120_000; ms += 1_000) {
      if (lineAfter(ms) !== lineAfter(ms - 1_000)) changes += 1;
      expect(lineAfter(ms + 6_000)).not.toBe(lineAfter(ms));
    }
    expect(changes).toBe(6 + 15);
  });

  it("treats a clock that reads before the start as the start", () => {
    expect(lineAfter(-500)).toBe(
      "Reading the note for age, sex and conditions",
    );
  });

  it.each([...PROGRESS_LINES, OPENING_LINE])(
    "keeps %j to two lines on the narrowest phone",
    (line) => {
      expect(line.length).toBeLessThanOrEqual(50);
    },
  );
});

describe("expectation", () => {
  it.each([
    [0, "Usually about a minute"],
    [74_999, "Usually about a minute"],
    [75_000, "Taking longer than usual"],
    [110_000, "Taking longer than usual"],
  ])("after %i ms says %j", (ms, text) => {
    expect(expectation(ms)).toBe(text);
  });
});

describe("formatElapsed", () => {
  it.each([
    [0, "0:00"],
    [999, "0:00"],
    [1_000, "0:01"],
    [42_500, "0:42"],
    [60_000, "1:00"],
    [65_000, "1:05"],
    [110_000, "1:50"],
    [-200, "0:00"],
  ])("shows %i ms as %s", (ms, text) => {
    expect(formatElapsed(ms)).toBe(text);
  });
});
