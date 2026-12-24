import { Fold } from "~/app/_components/ui/Fold";

function wordCount(note: string) {
  const words = note.split(/\s+/).filter(Boolean).length;
  return words === 1 ? "1 word" : `${words.toLocaleString("en-GB")} words`;
}

/**
 * The patient note a saved run searched with, folded away until asked for
 * and shown as typed: line breaks kept, on the ruled lines of a source note.
 */
export function NoteFold({ note }: { note: string }) {
  return (
    <Fold
      className="border-t border-rule"
      summary={
        <>
          Patient note
          <span className="font-normal"> · {wordCount(note)}</span>
        </>
      }
    >
      <figure className="border-t border-rule">
        <figcaption className="flex items-baseline justify-between gap-3 border-b border-rule bg-field px-4 py-2 sm:px-6">
          <span className="field-label text-ink">Source document</span>
          <span className="field-label">As searched</span>
        </figcaption>
        <blockquote className="max-h-[min(32rem,70vh)] overflow-y-auto bg-paper bg-[repeating-linear-gradient(to_bottom,transparent_0,transparent_calc(1.75rem-1px),var(--rule)_calc(1.75rem-1px),var(--rule)_1.75rem)] bg-local px-4 pt-[0.3rem] pb-4 sm:px-6">
          <p className="max-w-[72ch] text-[0.9375rem] leading-7 wrap-break-word whitespace-pre-wrap text-ink">
            {note}
          </p>
        </blockquote>
      </figure>
    </Fold>
  );
}
