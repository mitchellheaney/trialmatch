export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-16">
      <section className="flex flex-col gap-3">
        <h1 className="text-3xl font-semibold tracking-tight">
          Find clinical trials for a patient
        </h1>
        <p className="text-lg leading-8 text-zinc-600 dark:text-zinc-400">
          Paste a patient note to get a ranked list of trials the patient may
          qualify for, with each inclusion and exclusion criterion checked
          against the note.
        </p>
      </section>

      <form className="flex flex-col gap-4">
        <label htmlFor="patient-note" className="text-sm font-medium">
          Patient note
        </label>
        <textarea
          id="patient-note"
          name="patientNote"
          rows={10}
          placeholder="e.g. 58-year-old woman with stage III non-small cell lung cancer, EGFR-negative, previously treated with carboplatin..."
          className="w-full rounded-lg border border-black/15 bg-transparent p-4 font-mono text-sm outline-none focus:border-black/40 dark:border-white/20 dark:focus:border-white/50"
        />
        <div className="flex items-center gap-4">
          <button
            type="submit"
            disabled
            className="h-11 rounded-full bg-foreground px-6 font-medium text-background disabled:cursor-not-allowed disabled:opacity-40"
          >
            Find matching trials
          </button>
          <span className="text-sm text-zinc-500">
            Matching is not connected yet.
          </span>
        </div>
      </form>
    </main>
  );
}
