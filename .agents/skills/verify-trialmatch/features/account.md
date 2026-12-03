# Account name

A signed-in user sees their name and email on `/account` and can change their display name; the change persists and invalid names are rejected by the server.

## Sub-features

- `account-view` shows Name and Email as a filled-in form, with an initial avatar.
- `account-save` saving a new name shows "Saved." and updates the Name field above.
- `account-persist` the new name survives a reload and is stored in `public.profiles`.
- `account-validate` a blank (whitespace-only) name shows "Enter a name between 1 and 100 characters." and nothing changes.
- `account-rate-limit` more than 10 saves a minute shows "Too many updates. Try again in a minute."

## How to get to it (user POV)

- Choose your email in the app header.
- A brand-new account lands here after confirming sign-up.
- Open `/account` directly (signed-out users are sent to log in first).

## Driving it with tm

Preconditions:

- Baseline. The journey seeds a known user named "Verify Before".

- **View.** Run `$T drive account`. It logs in with `?next=/account`; the region "Edit your name" has a Name textbox with value "Verify Before".
- **Save.** It fills "Verify After <run>" and chooses "Save". The region's status reads "Saved." and the definition list shows the new name.
- **Persist.** Reload. The textbox and definition list still show the new name; `public.profiles.full_name` reads it back.
- **Validate.** It fills three spaces and saves. The region's alert reads "Enter a name between 1 and 100 characters."; the stored name is unchanged.
- **Proof.** `account/01..04-*.png` and `steps.md`.

## Gotchas

- The browser's `required` check blocks an empty field before the server sees it; use whitespace to reach the server's validation.
- `account-rate-limit` is not in the journey. To prove it, save 11 times within a minute in a `tm py` script and expect the alert; rate-limit rows are deleted with the account by `tm cleanup`.
- There are two "Log out" buttons on this page (header and footer); scope by region or use `.first` deliberately.
