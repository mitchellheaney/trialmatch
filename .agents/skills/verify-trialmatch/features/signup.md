# Sign up

A visitor creates an account with name, email and password, receives a confirmation email, follows its link, and lands on their account page signed in with the name they entered.

## Sub-features

- `signup-form` accepts name, email and an 8+ character password.
- `signup-email` sends a confirmation email (Mailpit locally) and shows "Check <email> for a confirmation link".
- `signup-confirm` the email link verifies the account at `/auth/confirm` and signs the user in.
- `signup-first-landing` a brand-new account lands on `/account`, whatever `?next=` says.
- `signup-profile` the profile row carries the name from the form.
- `signup-google` Google sign-in (not drivable locally, see Gotchas).

## How to get to it (user POV)

- Landing page hero, header or footer CTA (`/signup?next=/match`).
- "Sign up" stamp in the app header when signed out.
- "Sign up" link under the log-in form.

## Driving it with tm

Preconditions:

- Baseline. Mailpit answers on :54324.

- **Fill and submit.** Run `$T drive signup`. It fills Name, Email (`tm-verify+<run>-signup@example.com`) and Password and chooses "Create account". A status reads "Check <email> for a confirmation link".
- **Unconfirmed row.** `auth.users` has the email with `email_confirmed_at` null (`steps.md`).
- **Email.** `Run.confirmation_link` polls Mailpit, saves `confirmation-email.html` and returns the `/auth/confirm?token_hash=…&type=email&next=/account` link.
- **Confirm.** The journey opens the link in the same browser. URL becomes `/account`; the definition list shows the entered name and email; the header shows "Log out".
- **Side effect.** `auth.users` + `public.profiles` read back as `<email> | t | <name>`.
- **Proof.** `signup/01..03-*.png`, `steps.md`, `confirmation-email.html`.

## Gotchas

- Confirmation only works on port 3000 at `localhost`: the link uses the sign-up page's origin, and Auth rejects origins outside `additional_redirect_urls`.
- The local email template links with `token_hash`, which works in any browser. The hosted project uses Supabase's default `?code=` template, which only works in the browser that signed up; that path is not covered locally.
- `auth.rate_limit.sign_in_sign_ups` is 30 per 5 minutes per IP. Looping sign-ups can hit it; the form then shows "Too many sign-ups right now".
- Google OAuth needs real credentials and a browser login; it is not verifiable here. Report it as skipped.
