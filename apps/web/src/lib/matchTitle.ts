import type { PatientFacts } from "~/server/agent";

const MAX_TITLE_CHARS = 120;
const ADULT_MONTHS = 18 * 12;

const NOUNS = {
  female: { adult: "woman", child: "girl" },
  male: { adult: "man", child: "boy" },
} as const;

function ageWords(ageMonths: number | null) {
  if (ageMonths === null) return null;
  if (ageMonths === 0) return "newborn";
  if (ageMonths < 12) return `${ageMonths}-month-old`;
  return `${Math.floor(ageMonths / 12)}-year-old`;
}

function noun({ ageMonths, sex }: PatientFacts) {
  if (sex !== "female" && sex !== "male") return "patient";
  const adult = ageMonths === null || ageMonths >= ADULT_MONTHS;
  return NOUNS[sex][adult ? "adult" : "child"];
}

// "Non-small cell lung cancer" reads as a phrase mid-sentence, but an
// acronym such as "HER2-positive" must keep its capitals.
function asPhrase(condition: string) {
  const second = condition.charAt(1);
  const secondIsLowerCase = second !== second.toUpperCase();
  return secondIsLowerCase
    ? condition.charAt(0).toLowerCase() + condition.slice(1)
    : condition;
}

/**
 * A short title for a saved run, composed from who the note describes, e.g.
 * "58-year-old woman with non-small cell lung cancer". Never empty and at
 * most 120 characters. Composed from the agent's reading of the note.
 */
export function matchTitle(patient: PatientFacts): string {
  const who = [ageWords(patient.ageMonths), noun(patient)]
    .filter(Boolean)
    .join(" ");
  const condition = patient.conditions.map((c) => c.trim()).find(Boolean);
  const title = condition ? `${who} with ${asPhrase(condition)}` : who;
  const capitalised = title.charAt(0).toUpperCase() + title.slice(1);
  return capitalised.length > MAX_TITLE_CHARS
    ? `${capitalised.slice(0, MAX_TITLE_CHARS - 1).trimEnd()}…`
    : capitalised;
}
