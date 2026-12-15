import { describe, expect, it } from "vitest";

import { effectOf, trialVerdict } from "~/lib/screening";

const inclusionMet = { kind: "inclusion", verdict: "met" } as const;
const inclusionNotMet = { kind: "inclusion", verdict: "not-met" } as const;
const inclusionUnknown = { kind: "inclusion", verdict: "unknown" } as const;
const exclusionMet = { kind: "exclusion", verdict: "met" } as const;
const exclusionNotMet = { kind: "exclusion", verdict: "not-met" } as const;
const unlabelledMet = { kind: "unknown", verdict: "met" } as const;
const unlabelledNotMet = { kind: "unknown", verdict: "not-met" } as const;

describe("effectOf", () => {
  it("counts a met inclusion and an exclusion that is not met in favour", () => {
    expect(effectOf(inclusionMet)).toBe("favours");
    expect(effectOf(exclusionNotMet)).toBe("favours");
  });

  it("rules out on a failed inclusion or a met exclusion", () => {
    expect(effectOf(inclusionNotMet)).toBe("rules-out");
    expect(effectOf(exclusionMet)).toBe("rules-out");
  });

  it("leaves an unknown verdict open", () => {
    expect(effectOf(inclusionUnknown)).toBe("open");
    expect(effectOf({ kind: "exclusion", verdict: "unknown" })).toBe("open");
  });

  it("leaves a criterion from an unlabelled section open whatever its verdict", () => {
    expect(effectOf(unlabelledMet)).toBe("open");
    expect(effectOf(unlabelledNotMet)).toBe("open");
  });
});

describe("trialVerdict", () => {
  it("is eligible when every criterion is in the patient's favour", () => {
    expect(trialVerdict([inclusionMet, exclusionNotMet])).toBe("eligible");
  });

  it("is excluded when anything rules the patient out, even with open criteria", () => {
    expect(trialVerdict([inclusionMet, inclusionUnknown, exclusionMet])).toBe(
      "excluded",
    );
    expect(trialVerdict([unlabelledMet, inclusionNotMet])).toBe("excluded");
  });

  it("is unknown while any criterion is open", () => {
    expect(trialVerdict([inclusionMet, inclusionUnknown])).toBe("unknown");
    expect(trialVerdict([inclusionMet, unlabelledMet])).toBe("unknown");
  });

  it("is unknown, not eligible, for a trial with no criteria", () => {
    expect(trialVerdict([])).toBe("unknown");
  });
});
