import { Fold } from "~/app/_components/ui/Fold";

/**
 * The patient note a saved run searched with, folded away until asked for
 * and shown as typed, with its line breaks kept.
 */
export function NoteFold({ note }: { note: string }) {
  return (
    <Fold className="border-t border-rule" summary="Patient note">
      <div className="max-h-[min(32rem,70vh)] overflow-y-auto border-t border-rule px-4 py-5 sm:px-6">
        {/* Archivo, because its italic is loaded; Public Sans's would be faked. */}
        <blockquote className="flex max-w-[72ch] gap-2">
          <span
            aria-hidden="true"
            className="-mt-1 font-display text-4xl leading-none font-bold text-pen/60 select-none"
          >
            “
          </span>
          <p className="font-display text-base leading-7 font-medium wrap-break-word whitespace-pre-wrap text-ink italic [font-stretch:92%]">
            {note}
          </p>
        </blockquote>
      </div>
    </Fold>
  );
}
