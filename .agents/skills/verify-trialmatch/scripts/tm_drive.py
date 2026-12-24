"""Playwright journeys that drive TrialMatch like a user and save evidence.

Run through `tm drive <journey>` (or `tm py my_script.py` for ad hoc scripts,
which can `from tm_drive import Run`). Each journey writes screenshots, ARIA
snapshots, a Playwright trace, DB readbacks and steps.md to
$TM_RUN_DIR/<journey>/.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Callable

from playwright.sync_api import BrowserContext, Locator, expect, sync_playwright

BASE_URL = os.environ["TM_BASE_URL"]
RUN_ID = os.environ["TM_RUN_ID"]
RUN_DIR = Path(os.environ["TM_RUN_DIR"])
DB_URL = os.environ["TM_DB_URL"]
SERVICE_ROLE_KEY = os.environ["TM_SERVICE_ROLE_KEY"]
MAILPIT = "http://127.0.0.1:54324"
SUPABASE = "http://127.0.0.1:54321"
PASSWORD = "verify-pass-123"
SYNTHETIC_NOTE = (
    "A 58-year-old woman has HER2-positive metastatic breast cancer with liver metastases. "
    "She progressed after trastuzumab, pertuzumab and docetaxel. ECOG performance status 1. "
    "LVEF 60%. No brain metastases. Creatinine 0.8 mg/dL. She is postmenopausal."
)
DISCLAIMER_BANNER = "Portfolio demo only. Not medical advice."


class Run:
    """One journey's browser, evidence folder and fixtures."""

    def __init__(self, name: str, context: BrowserContext):
        self.name = name
        self.dir = RUN_DIR / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.context = context
        self.page = context.new_page()
        self.step_no = 0
        (self.dir / "steps.md").write_text(f"# {name} ({RUN_ID})\n\n")

    @property
    def main(self) -> Locator:
        """The visible page's <main>. Next keeps earlier routes' DOM mounted but
        hidden (cacheComponents), so CSS locators can hit a stale page; the
        role locator only matches the visible one."""
        return self.page.get_by_role("main")

    def email(self, tag: str = "") -> str:
        """A unique throwaway address that `tm cleanup` deletes."""
        suffix = f"-{tag}" if tag else ""
        return f"tm-verify+{RUN_ID}-{self.name}{suffix}@example.com".lower()

    def step(self, title: str) -> None:
        """Record a step: URL, screenshot and ARIA snapshot of the page now."""
        self.step_no += 1
        slug = f"{self.step_no:02d}-{re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')}"
        self.page.screenshot(path=self.dir / f"{slug}.png", full_page=True)
        aria = self.page.locator("body").aria_snapshot()
        (self.dir / f"{slug}.aria.txt").write_text(aria)
        with (self.dir / "steps.md").open("a") as f:
            f.write(f"{self.step_no}. {title}\n   url: {self.page.url}\n   evidence: {slug}.png, {slug}.aria.txt\n")
        print(f"  ✓ {title}  ({self.page.url})")

    def note(self, title: str, body: str) -> None:
        """Append a non-visual proof (DB row, email) to steps.md."""
        with (self.dir / "steps.md").open("a") as f:
            f.write(f"\n**{title}**\n\n```\n{body.strip()}\n```\n\n")
        print(f"  ✓ {title}: {body.strip()[:160]}")

    def sql(self, query: str) -> str:
        """Run read or fixture SQL against the local Supabase Postgres."""
        out = subprocess.run(
            ["psql", DB_URL, "-At", "-F", " | ", "-c", query],
            check=True, capture_output=True, text=True,
        )
        return out.stdout.strip()

    def seed_known_user(self, full_name: str, tag: str = "") -> str:
        """Create a confirmed account that signed up two days ago.

        Fixture only: goes through the Auth admin API, then backdates the
        confirmation so the app treats the user as known (not first sign-in).
        """
        email = self.email(tag)
        body = json.dumps({
            "email": email, "password": PASSWORD, "email_confirm": True,
            "user_metadata": {"full_name": full_name},
        }).encode()
        req = urllib.request.Request(
            f"{SUPABASE}/auth/v1/admin/users", data=body, method="POST",
            headers={"apikey": SERVICE_ROLE_KEY, "Authorization": f"Bearer {SERVICE_ROLE_KEY}",
                     "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            user_id = json.load(resp)["id"]
        self.sql(f"update auth.users set email_confirmed_at = now() - interval '2 days', "
                 f"created_at = now() - interval '2 days' where id = '{user_id}'")
        return email

    def log_in(self, email: str, password: str = PASSWORD, next_path: str | None = None) -> None:
        """Log in through the real /login form."""
        url = f"{BASE_URL}/login" + (f"?next={next_path}" if next_path else "")
        self.page.goto(url)
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Log in").click()

    def confirmation_link(self, email: str, timeout_s: float = 20) -> str:
        """Poll Mailpit for the confirmation email to `email` and return its link."""
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            with urllib.request.urlopen(f"{MAILPIT}/api/v1/search?query=to:{email}") as r:
                messages = json.load(r)["messages"]
            if messages:
                with urllib.request.urlopen(f"{MAILPIT}/api/v1/message/{messages[0]['ID']}") as r:
                    msg = json.load(r)
                (self.dir / "confirmation-email.html").write_text(msg["HTML"])
                match = re.search(r'href="([^"]*token_hash=[^"]*)"', msg["HTML"])
                if not match:
                    raise AssertionError("confirmation email has no token_hash link")
                return match.group(1).replace("&amp;", "&")
            time.sleep(1)
        raise AssertionError(f"no email to {email} in Mailpit after {timeout_s}s")

    def expect_banner(self) -> None:
        """The demo disclaimer banner must be on every (app) screen."""
        expect(self.page.get_by_role("note")).to_contain_text(DISCLAIMER_BANNER)


def journey_landing(run: Run) -> None:
    p = run.page
    p.goto(BASE_URL + "/")
    expect(p.get_by_role("heading", level=1)).to_have_text("Every criterion checked. Every answer shown.")
    hero = p.locator("section[aria-labelledby=hero-title]")
    expect(hero).to_contain_text("Demonstration product, not medical advice.")
    expect(p.locator("footer")).to_contain_text("TrialMatch is a demonstration and is not medical advice.")
    run.step("landing page with hero CTA disclaimer")
    p.locator("#hero-cta").click()
    expect(p).to_have_url(f"{BASE_URL}/signup?next=/match")
    expect(p.get_by_role("heading", level=1)).to_have_text("Create an account")
    run.expect_banner()
    run.step("hero CTA opens sign-up")


def journey_signup(run: Run) -> None:
    p = run.page
    email, name = run.email(), f"Verify Signup {RUN_ID}"
    p.goto(BASE_URL + "/signup?next=/match")
    run.expect_banner()
    p.get_by_label("Name").fill(name)
    p.get_by_label("Email").fill(email)
    p.get_by_label("Password").fill(PASSWORD)
    run.step("sign-up form filled")
    p.get_by_role("button", name="Create account").click()
    expect(run.main.get_by_role("status")).to_contain_text(f"Check {email} for a confirmation link")
    run.step("confirmation email requested")
    run.note("auth.users before confirming",
             run.sql(f"select email, email_confirmed_at is not null as confirmed from auth.users where email = '{email}'"))

    link = run.confirmation_link(email)
    run.note("confirmation link from Mailpit", link)
    p.goto(link)
    expect(p).to_have_url(f"{BASE_URL}/account")
    expect(p.get_by_role("heading", level=1)).to_have_text("Account")
    expect(run.main.locator("dl")).to_contain_text(name)
    expect(run.main.locator("dl")).to_contain_text(email)
    expect(p.get_by_role("navigation", name="Account")).to_contain_text("Log out")
    run.expect_banner()
    run.step("confirmed and landed on account page")
    row = run.sql(f"select u.email, u.email_confirmed_at is not null, p.full_name from auth.users u "
                  f"join public.profiles p on p.id = u.id where u.email = '{email}'")
    assert row == f"{email} | t | {name}", row
    run.note("auth.users + profiles after confirming", row)


def journey_login(run: Run) -> None:
    p = run.page
    email = run.seed_known_user("Verify Login")
    run.log_in(email, password="wrong-password")
    expect(run.main.get_by_role("alert")).to_have_text("That email and password don't match an account.")
    run.step("wrong password rejected")
    run.log_in(email)
    expect(p).to_have_url(f"{BASE_URL}/match")
    nav = p.get_by_role("navigation", name="Account")
    expect(nav.get_by_role("link", name=email)).to_be_visible()
    expect(nav.get_by_role("button", name="Log out")).to_be_visible()
    run.step("known user lands on /match, signed in")
    run.note("auth.users last_sign_in_at",
             run.sql(f"select email, last_sign_in_at > now() - interval '1 minute' as just_signed_in from auth.users where email = '{email}'"))
    nav.get_by_role("button", name="Log out").click()
    expect(p).to_have_url(f"{BASE_URL}/")
    p.goto(BASE_URL + "/account")
    expect(p).to_have_url(f"{BASE_URL}/login?next=%2Faccount")
    run.step("after log out /account sends to log in")


def journey_account(run: Run) -> None:
    p = run.page
    email = run.seed_known_user("Verify Before")
    run.log_in(email, next_path="/account")
    expect(p).to_have_url(f"{BASE_URL}/account")
    form = run.main.get_by_role("region", name="Edit your name")
    expect(form.get_by_label("Name")).to_have_value("Verify Before")
    run.step("account page shows seeded name")

    new_name = f"Verify After {RUN_ID}"
    form.get_by_label("Name").fill(new_name)
    form.get_by_role("button", name="Save").click()
    expect(form.get_by_role("status")).to_have_text("Saved.")
    expect(run.main.locator("dl")).to_contain_text(new_name)
    run.step("name saved")
    p.reload()
    expect(form.get_by_label("Name")).to_have_value(new_name)
    expect(run.main.locator("dl")).to_contain_text(new_name)
    run.step("name persists after reload")
    row = run.sql(f"select full_name from public.profiles p join auth.users u on u.id = p.id where u.email = '{email}'")
    assert row == new_name, row
    run.note("profiles.full_name", row)

    form.get_by_label("Name").fill("   ")
    form.get_by_role("button", name="Save").click()
    expect(form.get_by_role("alert")).to_have_text("Enter a name between 1 and 100 characters.")
    run.step("blank name rejected by the server")
    assert run.sql(f"select full_name from public.profiles p join auth.users u on u.id = p.id where u.email = '{email}'") == new_name


def journey_guards(run: Run) -> None:
    p = run.page
    email = run.seed_known_user("Verify Guards")
    p.goto(BASE_URL + "/match")
    expect(p).to_have_url(f"{BASE_URL}/login?next=%2Fmatch")
    run.step("signed out /match redirects to log in")
    p.goto(BASE_URL + "/account")
    expect(p).to_have_url(f"{BASE_URL}/login?next=%2Faccount")
    run.step("signed out /account redirects to log in")
    p.get_by_label("Email").fill(email)
    p.get_by_label("Password").fill(PASSWORD)
    p.get_by_role("button", name="Log in").click()
    expect(p).to_have_url(f"{BASE_URL}/account")
    run.step("log in returns to ?next=/account")
    for requested, landed in [
        ("/login", "/match"),
        ("/signup?next=/account", "/account"),
        ("/login?next=https://evil.example", "/match"),
        ("/login?next=//evil.example", "/match"),
        ("/signup?next=/match", "/match"),
    ]:
        p.goto(BASE_URL + requested)
        expect(p).to_have_url(BASE_URL + landed)
        run.note(f"signed in {requested}", f"-> {landed}")
    run.step("guest-only pages redirect signed-in users safely")


def journey_match(run: Run) -> None:
    """Makes one paid agent call, or none when the note is cached."""
    p = run.page
    email = run.seed_known_user("Verify Match")
    run.log_in(email)
    expect(p).to_have_url(f"{BASE_URL}/match")
    expect(p.get_by_role("heading", level=1)).to_have_text("Find trials for a patient")
    run.expect_banner()
    expect(run.main).to_contain_text("Demonstration product, not medical advice.")
    note = run.main.get_by_label("Source document · patient note")
    note.fill(SYNTHETIC_NOTE)
    run.step("matcher form with note")

    run.main.get_by_role("button", name="Find matching trials").click()
    expect(run.main.get_by_role("button", name="Finding trials…")).to_be_disabled()
    expect(note).not_to_be_editable()
    expect(run.main.get_by_role("status")).to_contain_text("Finding trials.")
    run.step("match running")

    heading = run.main.get_by_role("heading", level=2)
    expect(heading.or_(run.main.get_by_role("alert"))).to_be_visible(timeout=120_000)
    expect(heading).to_have_text(re.compile(r"^\d+ trials? ranked$"))
    expect(heading).to_be_focused()
    expect(note).to_have_value(SYNTHETIC_NOTE)
    run.expect_banner()

    results = run.main.get_by_role("region", name=re.compile(r"trials? ranked$"))
    trials = results.locator("li").filter(has=p.get_by_role("heading", level=3))
    assert trials.count() == int(heading.inner_text().split()[0]), trials.count()
    found = []
    for trial in trials.all():
        link = trial.get_by_role("link", name=re.compile(r"^NCT\d{8}"))
        href = link.get_attribute("href") or ""
        assert re.fullmatch(r"https://clinicaltrials\.gov/study/NCT\d{8}", href), href
        badge = trial.get_by_text(re.compile(r"^(Meets|Excluded|Unknown)$")).first
        expect(badge).to_be_visible()
        found.append(f"{href} | {badge.inner_text()} | {trial.get_by_role('heading', level=3).inner_text()}")
    run.note("ranked trials", "\n".join(found))

    # A trial without criteria has no checklist, so look at the first that has one.
    checklist = results.locator("details").first
    if checklist.get_attribute("open") is None:
        checklist.locator("summary").click()
    verdicts = checklist.get_by_text(re.compile(r"Verdict: (Met|Not met|Unknown)\."))
    assert verdicts.count() == checklist.locator("ol > li").count() > 0, verdicts.count()
    run.step("ranked trials with verdicts")
    # Opening /match also records a warm_gpu wake, so read the match row alone.
    row = run.sql(f"select r.action, r.count from private.rate_limits r join auth.users u on u.id = r.user_id where u.email = '{email}' and r.action = 'match'")
    assert row == "match | 1", row
    run.note("private.rate_limits", row)


JOURNEYS: dict[str, Callable[[Run], None]] = {
    "landing": journey_landing,
    "signup": journey_signup,
    "login": journey_login,
    "account": journey_account,
    "guards": journey_guards,
    "match": journey_match,
}


def main(names: list[str]) -> int:
    if names == ["all"]:
        names = list(JOURNEYS)
    unknown = [n for n in names if n not in JOURNEYS]
    if unknown:
        print(f"unknown journey(s): {unknown}; choose from {list(JOURNEYS)} or all", file=sys.stderr)
        return 2
    failed = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name in names:
            print(f"journey {name}")
            context = browser.new_context(base_url=BASE_URL, viewport={"width": 1280, "height": 900})
            context.tracing.start(screenshots=True, snapshots=True)
            run = Run(name, context)
            try:
                JOURNEYS[name](run)
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001 - report every journey
                failed.append(name)
                run.page.screenshot(path=run.dir / "FAILED.png", full_page=True)
                (run.dir / "FAILED.txt").write_text(f"{type(exc).__name__}: {exc}\nurl: {run.page.url}\n")
                print(f"FAIL {name}: {type(exc).__name__}: {str(exc).splitlines()[0]}")
            finally:
                context.tracing.stop(path=run.dir / "trace.zip")
                context.close()
        browser.close()
    print(f"evidence: {RUN_DIR}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
