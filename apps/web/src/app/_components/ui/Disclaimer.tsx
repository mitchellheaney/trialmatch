import { cn } from "~/lib/cn";

/**
 * Fine print, printed beside every primary action as the guardrails require.
 * Labelled so it reads as the form's small print, not as body copy.
 */
export function Disclaimer({ className }: { className?: string }) {
  return (
    <p className={cn("copy-fine", className)}>
      <span className="field-label mr-1.5 text-ink">Important</span>
      Demonstration product, not medical advice. Only a trial’s study team can
      confirm eligibility. Example patients are synthetic; never enter real
      patient records.
    </p>
  );
}
