---
name: verify-trialmatch
description: Launch the TrialMatch web app (apps/web, Next.js + local Supabase) and drive it in headless Chromium like a user, capturing screenshots, ARIA snapshots, traces and DB readbacks as proof. Use to confirm a web change works in the real app (landing page, sign-up with email confirmation, log in/out, account name edit, redirect guards, a /match run), not just in unit tests.
---

# Verify TrialMatch

Everything goes through one helper, run from the repo root:

```bash
T=.agents/skills/verify-trialmatch/scripts/tm   # .claude/skills is a symlink to .agents/skills
$T doctor            # read-only: is the user's instance up and worth driving?
$T drive <journey>   # landing | signup | login | account | guards | match | all
$T py my_check.py    # ad hoc Playwright script (see Drive)
$T mail <email>      # Mailpit messages to an address (JSON)
$T sql "<query>"     # psql against the local Supabase database
$T cleanup           # delete tm-verify+ test accounts and their emails
```

**Never start, build, restart or stop a server.** That covers `pnpm dev`, `next dev`, `next start`, `pnpm build` as a way to serve, `pnpm db:start`/`db:stop`, `uvicorn` and `modal serve`. The user starts and stops every server. When one is needed and down, stop and ask the user to start it.

The feature map in [`features/README.md`](features/README.md) lists every user-facing feature and how to prove it. Read it before you drive.

## Surface

The primary surface is the browser UI served by `apps/web`. Two route groups: the static landing page at `/`, and the app (`/login`, `/signup`, `/account`, `/match`, `/auth/confirm`, `/auth/callback`, `/auth/error`). `/match` calls `apps/agent` through the web server, at the `AGENT_URL` in `apps/web/.env.local` (a local uvicorn on :8000 or the deployed Modal app). Drive the agent only through `/match`. **Each `match` run makes one paid agent call**, and `drive all` includes it, so run `match` only when the change touches matching. Google sign-in needs real OAuth credentials and is out of scope.

## Launch

The user launches. Before driving, ask them to have these running if `doctor` says they are not:

1. `pnpm db:start` from the repo root: the local Supabase stack (Auth :54321, Postgres :54322, Mailpit :54324).
2. `pnpm dev` from the repo root: the web app on `http://localhost:3000`, hot-reloading, so it always serves the current code.

Ready means `$T doctor` prints `DOCTOR OK`, which includes `/login` returning the page titled `Log in · TrialMatch`. `tm drive` refuses to run without Supabase and the app.

The `match` journey also needs the agent that `AGENT_URL` points to. `doctor` does not check it. If a run fails with "The matching service is unavailable", ask the user to check `AGENT_URL`, `AGENT_TOKEN` and that the agent is up.

If `doctor` reports pending migrations, ask the user to apply them. Never run `pnpm db:reset`: the local database is the user's, and reset wipes it. If `apps/web/.env.local` is missing, ask the user; never write keys yourself.

Why port 3000 and `localhost`: Supabase Auth only accepts redirects to `http://localhost:3000/**` and `http://127.0.0.1:3000/**` (`supabase/config.jsonc`), and the confirmation email links to the sign-up page's origin. A dev server on another port breaks email confirmation. Use `localhost`, not `127.0.0.1`, so cookies match the redirect URL.

## Doctor

`$T doctor` prints `ok`/`FAIL` per check, with what to ask the user for each failure, and ends with `DOCTOR OK` or `DOCTOR FAILED`. It checks Supabase Auth, Postgres, Mailpit, pending migrations, that :3000 serves TrialMatch, and that Playwright's Chromium launches. Run it first, and again whenever a journey fails in a way that looks environmental.

## Drive

Journeys are Playwright scripts in `scripts/tm_drive.py`, run with a pinned `playwright==1.65.3` through `uv run --no-project` (no repo dependency). Each journey gets a fresh browser context, so it never touches the user's Chrome session. First run on a new machine: `uv run --no-project --with playwright==1.65.3 python -m playwright install chromium`.

```bash
$T drive signup                    # one journey
$T drive login account             # several
TM_RUN_ID=my-change $T drive all   # name the evidence folder
```

Exit code 0 means every journey passed. Each prints `PASS <name>` or `FAIL <name>: <reason>`.

For a change no journey covers, write a script and run it with `$T py path/to/check.py`. Import the helpers:

```python
from playwright.sync_api import expect, sync_playwright
from tm_drive import BASE_URL, Run

with sync_playwright() as pw:
    ctx = pw.chromium.launch().new_context(base_url=BASE_URL)
    run = Run("my-check", ctx)                    # evidence in $TM_RUN_DIR/my-check/
    email = run.seed_known_user("Ada Example")    # confirmed account, signed up 2 days ago
    run.log_in(email, next_path="/account")       # through the real /login form
    expect(run.main.get_by_role("heading", level=1)).to_have_text("Account")
    run.step("account page")                      # screenshot + ARIA snapshot + URL
    run.note("profile row", run.sql("select full_name from public.profiles limit 1"))
```

`Run` also has `email(tag)` (a unique `tm-verify+…@example.com` address), `confirmation_link(email)` (polls Mailpit and returns the link from the sign-up email) and `expect_banner()` (asserts the demo disclaimer banner). New journeys that will be reused belong in `JOURNEYS` in `tm_drive.py` and in the feature map.

Selectors: use roles and accessible names (`get_by_role`, `get_by_label`) and scope page content to `run.main`. Next keeps earlier routes' DOM mounted but hidden (`cacheComponents`), so CSS locators like `locator("main")` or `locator("dl")` can match a stale page. `get_by_role("alert")` alone also matches Next's empty route announcer; scope it to `run.main`.

## Evidence

Each run writes to `~/.cache/trialmatch-verify/runs/<run-id>/<journey>/` (override with `TM_ARTIFACTS`):

- `NN-<step>.png` full-page screenshot and `NN-<step>.aria.txt` ARIA snapshot for each step
- `steps.md`: each step's URL and files, plus DB readbacks and the confirmation link
- `trace.zip`: Playwright trace (`uv run --no-project --with playwright==1.65.3 playwright show-trace trace.zip`)
- `confirmation-email.html` (signup), `FAILED.png` and `FAILED.txt` on failure

Proof standards:

- Drive the real user path: the forms, links and email link a user would use. The only shortcut allowed is fixture setup (`seed_known_user` uses the Auth admin API and backdates the confirmation), never the step under test.
- Capture the action and the resulting state, not only the final screen.
- Check side effects next to what is visible: `auth.users` and `public.profiles` rows, the email in Mailpit, `last_sign_in_at`.
- Assert the disclaimer banner on every app screen you prove; the guardrails require it.
- Report a precondition you could not meet as a failure with the reason. Never weaken a journey so it passes.

## Cleanup

`$T cleanup` deletes every `tm-verify+%@example.com` user (profiles and rate-limit rows cascade) and their Mailpit messages. It leaves every server running; they are the user's. Evidence in `~/.cache/trialmatch-verify/runs/` survives. Run it after every session, including failed attempts.

## Isolation

There is one instance, and it is the user's. Port 3000 is fixed by the Auth redirect allow-list, and the Supabase stack is shared with the user's own development. Never start a second instance, and do not drive while another agent is driving. Test accounts are namespaced by run id, so they do not collide with the user's accounts, and `cleanup` only deletes `tm-verify+` addresses. The journeys run in a separate headless browser, so they never touch the user's own browser session.
