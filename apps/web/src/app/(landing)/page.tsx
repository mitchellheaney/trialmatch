import { CaseFilesSection } from "~/app/(landing)/_components/CaseFilesSection";
import { ClosingSignature } from "~/app/(landing)/_components/ClosingSignature";
import { Findings } from "~/app/(landing)/_components/Findings";
import { FormFooter } from "~/app/(landing)/_components/FormFooter";
import { FormHeader } from "~/app/(landing)/_components/FormHeader";
import { HeroSheet } from "~/app/(landing)/_components/HeroSheet";
import { HowItWorks } from "~/app/(landing)/_components/HowItWorks";
import { MethodSection } from "~/app/(landing)/_components/MethodSection";
import { UnknownSection } from "~/app/(landing)/_components/UnknownSection";

/** The whole page is one long screening form on a desk. */
export default function LandingPage() {
  return (
    <div id="top" className="sm:px-5 sm:py-6 lg:px-8 lg:py-10">
      <div className="mx-auto max-w-[1240px] border-rule-strong bg-paper shadow-[0_2px_4px_-2px_oklch(0.25_0.055_262/0.12),0_24px_60px_-24px_oklch(0.25_0.055_262/0.28)] sm:border">
        <FormHeader />
        <main>
          <HeroSheet />
          <Findings />
          <HowItWorks />
          <CaseFilesSection />
          <UnknownSection />
          <MethodSection />
          <ClosingSignature />
        </main>
        <FormFooter />
      </div>
    </div>
  );
}
