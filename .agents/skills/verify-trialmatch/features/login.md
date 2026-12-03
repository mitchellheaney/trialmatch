# Log in and out

A returning user logs in with email and password, lands on the matcher (or the safe `?next=` path), sees their email in the header, and can log out.

## Sub-features

- `login-error` a wrong password shows "That email and password don't match an account."
- `login-success` a known user lands on `/match` by default.
- `login-header` the header shows "Find trials", the user's email (linking to `/account`) and "Log out".
- `logout` "Log out" in the header or on the account page signs out and goes to `/`.

## How to get to it (user POV)

- "Log in" in the app header or landing header/footer.
- Any protected page while signed out (redirects to `/login?next=…`).

## Driving it with tm

Preconditions:

- Baseline. The journey seeds a known user with `seed_known_user` (password `verify-pass-123`).

- **Wrong password.** Run `$T drive login`. The visible alert in `main` reads "That email and password don't match an account."
- **Log in.** Correct password. URL becomes `/match`; navigation "Account" has a link named with the email and a "Log out" button.
- **Side effect.** `auth.users.last_sign_in_at` is within the last minute (`steps.md`).
- **Log out.** The journey chooses "Log out" in the header. URL becomes `/`, and `/account` then redirects to `/login?next=%2Faccount`.
- **Proof.** `login/01..03-*.png` and `steps.md`.

## Gotchas

- A user whose confirmation and sign-in are under 60 seconds apart is treated as new and sent to `/account`. That is why `seed_known_user` backdates `email_confirmed_at` by two days; a user created a moment ago without that lands on `/account`, not `/match`.
- `get_by_role("alert")` unscoped also matches Next's empty route announcer. Scope it to `run.main`.
- An unconfirmed account gets "Confirm your email first. Check your inbox for the link."
