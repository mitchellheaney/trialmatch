import { cn } from "~/lib/cn";

/**
 * Fine print beside the app's actions and the landing page's closing call
 * to action. Labelled so it reads as small print, not as body copy.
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
