import { Button } from "~/app/_components/ui/Button";
import { Textarea } from "~/app/_components/ui/Textarea";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-16">
      <section className="flex flex-col gap-3">
        <h1 className="text-3xl font-semibold tracking-tight text-balance">
          Find clinical trials for a patient
        </h1>
        <p className="text-lg leading-8 text-pretty text-muted">
          Paste a patient note to get a ranked list of trials the patient may
          qualify for, with each inclusion and exclusion criterion checked
          against the note.
        </p>
      </section>

      <form className="flex flex-col gap-4 rounded-xl border border-border bg-surface p-6 shadow-sm">
        <label htmlFor="patient-note" className="text-sm font-medium">
          Patient note
        </label>
        <Textarea
          id="patient-note"
          name="patientNote"
          rows={10}
          placeholder="e.g. 58-year-old woman with stage III non-small cell lung cancer, EGFR-negative, previously treated with carboplatin..."
          className="font-mono"
        />
        <div className="flex flex-wrap items-center gap-4">
          <Button
            type="submit"
            size="lg"
            disabled
            aria-describedby="match-status"
          >
            Find matching trials
          </Button>
          <span id="match-status" className="text-sm text-muted">
            Matching is not connected yet.
          </span>
        </div>
      </form>
    </main>
  );
}
