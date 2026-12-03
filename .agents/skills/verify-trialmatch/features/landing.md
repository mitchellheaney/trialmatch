# Landing page

The marketing page at `/` explains TrialMatch, prints the disclaimer next to every primary call to action and in full in the footer, and sends visitors to sign up.

## Sub-features

- `landing-render` shows the hero heading "Every criterion checked. Every answer shown."
- `landing-disclaimers` prints the short disclaimer beside the hero CTA and the full one in the footer.
- `landing-cta` takes the hero CTA to `/signup?next=/match`.
- `landing-nav` header and footer links to `/login` and `/signup?next=/match`.

## How to get to it (user POV)

- Open `http://localhost:3000/`.
- Choose the TrialMatch wordmark in the app header from any app screen.
- Log out (the server action redirects to `/`).

## Driving it with tm

Preconditions:

- Baseline only. No account needed.

- **Render.** Run `$T drive landing`. The level-1 heading reads "Every criterion checked. Every answer shown."
- **Disclaimers.** Same journey. The hero section (`aria-labelledby=hero-title`) contains "Demonstration product, not medical advice." and the `footer` contains "TrialMatch is a demonstration and is not medical advice."
- **CTA.** Same journey clicks `#hero-cta`. URL becomes `/signup?next=/match`, heading "Create an account", disclaimer banner visible.
- **Proof.** `landing/01-*.png` and `02-*.png` with their `.aria.txt`.

## Gotchas

- The landing page has its own root layout and no `role="note"` banner; that banner is only on app screens. Don't assert it on `/`.
- Moving between `/` and an app route is a full page load (separate root layouts), so client-side state does not carry over.
- `/` is excluded from the session proxy, so a signed-in user still sees the signed-out CTAs. The redirect happens on `/signup` (see guards).
