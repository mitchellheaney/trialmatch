# Redirect guards

Signed-out users who open a protected page are sent to log in and returned afterwards; signed-in users who open log in or sign up are sent on; `?next=` never sends anyone off-site.

## Sub-features

- `guard-protected` signed-out `/account` and `/match` redirect to `/login?next=%2Faccount` and `/login?next=%2Fmatch`.
- `guard-return` logging in from that page returns to `/account`.
- `guard-guest-only` signed-in `/login` and `/signup` redirect to the safe `?next=` or `/match`.
- `guard-safe-next` off-site `?next=` values (`https://evil.example`, `//evil.example`) fall back to `/match`.

## How to get to it (user POV)

- Bookmarks or typed URLs to `/account`, `/match`, `/login`, `/signup`.
- The landing CTA (`/signup?next=/match`) while already signed in.

## Driving it with tm

Preconditions:

- Baseline. The journey seeds a known user.

- **Protected.** Run `$T drive guards`. Opening `/match` signed out lands on `/login?next=%2Fmatch`, and `/account` on `/login?next=%2Faccount`.
- **Return.** It logs in on that form; URL becomes `/account`.
- **Guest-only and safe next.** Signed in, it opens each of `/login`, `/signup?next=/account`, `/login?next=https://evil.example`, `/login?next=//evil.example`, `/signup?next=/match` and asserts landing on `/match`, `/account`, `/match`, `/match`, `/match`. Each pair is in `steps.md`.
- **Proof.** `guards/01..04-*.png` and `steps.md`.

## Gotchas

- The proxy redirect is a convenience; pages re-check the session. A redirect passing does not prove the page itself rejects signed-out users. `/account` and `/match` do (`requireUser`).
