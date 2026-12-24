-- Reuses an earlier match result when someone submits a patient note that
-- was already matched, so a repeat (the "Use an example note" button sends
-- the same note every time) costs no Claude tokens or GPU time. It still
-- counts against the user's match rate limit.
--
-- Exact match only, keyed on the SHA-256 of the trimmed note. Two notes that
-- are merely similar can differ in the one fact that decides eligibility,
-- and the cached verdicts quote evidence from the note they were made for.
--
-- Only the hash is stored, never the note: the note already lives in each
-- user's own match_runs row. An entry is shared across users, because the
-- result depends only on the identical note text and the public trial
-- index. The web app treats entries older than a day, or older than the
-- trial index's last refresh, as misses.

create table private.match_cache (
  note_sha256 text primary key check (note_sha256 ~ '^[0-9a-f]{64}$'),
  agent_run_id uuid not null,
  title text not null check (char_length(title) between 1 and 200),
  trials jsonb not null check (jsonb_typeof(trials) = 'array'),
  created_at timestamptz not null default now()
);

comment on table private.match_cache is
  'Match results keyed by the SHA-256 of the patient note, reused for identical notes. Holds no note text.';

alter table private.match_cache enable row level security;

-- Only the web server's owner connection reads and writes it.
revoke all on private.match_cache from anon, authenticated;
