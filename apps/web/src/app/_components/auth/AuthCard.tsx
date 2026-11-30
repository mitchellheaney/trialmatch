import type { ReactNode } from "react";

import { Disclaimer } from "~/app/_components/ui/Disclaimer";
import { FieldChip } from "~/app/_components/ui/FieldChip";
import { MarginNote } from "~/app/_components/ui/MarginNote";
import { PageHeader } from "~/app/_components/ui/PageHeader";

/**
 * The sheet for sign-in, sign-up and auth errors: a form header, the fields
 * on the left, and a side column of what the account is for.
 */
export function AuthCard({
  form,
  title,
  description,
  children,
}: {
  /** Form number shown in the header, e.g. "TM-02". */
  form: string;
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <main className="flex flex-1 flex-col">
      <PageHeader form={form} title={title} lead={description} />
      <div className="grid flex-1 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="px-4 py-8 sm:px-6 sm:py-10 lg:border-r lg:border-rule">
          <div className="max-w-md">{children}</div>
        </div>
        <aside className="flex flex-col gap-6 border-t border-rule bg-field px-4 py-8 sm:px-6 lg:border-t-0">
          <div className="flex flex-col items-start gap-2">
            <span className="field-label text-ink">With an account</span>
            <FieldChip label="Screen">
              Notes against recruiting trials
            </FieldChip>
            <FieldChip label="Verdicts">Met · Not met · Unknown</FieldChip>
            <FieldChip label="Evidence">Quoted from the note</FieldChip>
          </div>
          <MarginNote>
            Unknown means the note is silent. TrialMatch never guesses.
          </MarginNote>
          <Disclaimer className="mt-auto" />
        </aside>
      </div>
    </main>
  );
}
