import { describe, expect, it } from "vitest";

import { matchTitle } from "~/lib/matchTitle";
import type { PatientFacts } from "~/server/agent";

const YEARS = 12;

function patient(facts: Partial<PatientFacts>): PatientFacts {
  return { ageMonths: null, sex: null, conditions: [], ...facts };
}

describe("matchTitle", () => {
  it.each<[string, Partial<PatientFacts>, string]>([
    [
      "an adult woman with a condition",
      {
        ageMonths: 58 * YEARS + 4,
        sex: "female",
        conditions: ["Non-small cell lung cancer", "Hypertension"],
      },
      "58-year-old woman with non-small cell lung cancer",
    ],
    [
      "an acronym that keeps its capitals",
      {
        ageMonths: 47 * YEARS,
        sex: "female",
        conditions: ["HER2-positive breast cancer"],
      },
      "47-year-old woman with HER2-positive breast cancer",
    ],
    ["a man", { ageMonths: 18 * YEARS, sex: "male" }, "18-year-old man"],
    ["a boy", { ageMonths: 17 * YEARS + 11, sex: "male" }, "17-year-old boy"],
    ["a girl", { ageMonths: 9 * YEARS, sex: "female" }, "9-year-old girl"],
    ["an infant in months", { ageMonths: 11, sex: "male" }, "11-month-old boy"],
    ["a one-month-old", { ageMonths: 1, sex: "female" }, "1-month-old girl"],
    ["a newborn", { ageMonths: 0, sex: "female" }, "Newborn girl"],
    ["an adult of unknown age", { sex: "female" }, "Woman"],
    ["a man of unknown age", { sex: "male" }, "Man"],
    [
      "other sex",
      { ageMonths: 30 * YEARS, sex: "other" },
      "30-year-old patient",
    ],
    ["nothing known", {}, "Patient"],
    [
      "only a condition",
      { conditions: ["  Type 2 diabetes  "] },
      "Patient with type 2 diabetes",
    ],
    [
      "a blank first condition",
      { sex: "male", conditions: ["   ", "Asthma"] },
      "Man with asthma",
    ],
    [
      "a condition led by a digit",
      { sex: "male", conditions: ["5q deletion syndrome"] },
      "Man with 5q deletion syndrome",
    ],
  ])("titles %s", (_, facts, title) => {
    expect(matchTitle(patient(facts))).toBe(title);
  });

  it("caps a long title at 120 characters with an ellipsis", () => {
    const title = matchTitle(
      patient({
        ageMonths: 60 * YEARS,
        sex: "male",
        conditions: ["Very long condition ".repeat(10)],
      }),
    );
    expect(title).toHaveLength(120);
    expect(title.endsWith("…")).toBe(true);
    expect(title.startsWith("60-year-old man with very long condition")).toBe(
      true,
    );
  });
});
