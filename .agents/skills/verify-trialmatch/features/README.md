# TrialMatch verification map

The maintained source for verifying TrialMatch's user-facing behavior. Read this index, then use the matching feature file as the recipe. `T` below is `.agents/skills/verify-trialmatch/scripts/tm`, run from the repo root.

## Baseline preconditions

- The user is running `pnpm db:start` and `pnpm dev` (web app on `http://localhost:3000`). Agents never start or stop either; if one is down, ask the user.
- `$T doctor` printed `DOCTOR OK`.
- The local Supabase stack has every migration applied (`doctor` checks this) and Mailpit answers on :54324.
- No other agent is driving this instance.

## Driving conventions

- Every journey starts in a fresh, signed-out browser context.
- Prefer roles and accessible names. Scope page content to the visible `main` (`run.main`); hidden earlier routes stay in the DOM.
- Accounts a journey needs are created per run as `tm-verify+<run>-<journey>@example.com`. Accounts that sign up through the UI are new users; `seed_known_user` makes a user who confirmed two days ago.
- Mutations go through the UI. Read them back with `run.sql` or `$T sql`.
- `$T cleanup` deletes the test accounts and keeps the evidence. It leaves the servers running.

## Proof and skip reporting

- UI proof is a screenshot plus ARIA snapshot per step, with the URL in `steps.md`.
- A mutation is proven by a second read: reload the page, and read the row back from Postgres.
- Every app screen in a proof shows the disclaimer banner (`role="note"`, "Portfolio demo only. Not medical advice.").
- Report an unreachable entry point with the command you ran and the unmet precondition. Do not count it as verified through another entry point.

## Feature entry contract

Each feature file starts with an H1 and one paragraph on the user-visible behavior, then exactly four H2s in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with tm`, `Gotchas`. Keep implementation detail out except where it explains a gotcha.

## Features

- [Landing page](./landing.md): the static marketing page, its disclaimers and its sign-up CTA.
- [Sign up](./signup.md): email + password sign-up, the confirmation email, first landing on /account.
- [Log in and out](./login.md): password log-in, wrong-password error, log out from the header.
- [Account name](./account.md): view and edit the display name, with server validation.
- [Redirect guards](./guards.md): protected and guest-only pages, and safe `?next=` handling.
- [Matcher](./match.md): paste a note at /match and get ranked trials with a verdict per criterion. Each run makes one paid agent call.
