import { Fold } from "~/app/_components/ui/Fold";

/**
 * The patient note a saved run searched with, folded away until asked for
 * and shown as typed, with its line breaks kept.
 */
export function NoteFold({ note }: { note: string }) {
  return (
    <Fold className="border-t border-rule" summary="Patient note">
      <div className="max-h-[min(32rem,70vh)] overflow-y-auto border-t border-rule px-4 py-4 sm:px-6">
        <p className="copy-body max-w-[72ch] wrap-break-word whitespace-pre-wrap text-ink">
          {note}
        </p>
      </div>
    </Fold>
  );
}
