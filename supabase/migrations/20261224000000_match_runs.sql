-- One row per successful match run, so a signed-in user can reopen its
-- ranked trials later (/history) and a refresh no longer loses them.
--
-- Each row keeps the patient note, so the user can see what they searched
-- for, the trials the agent ranked, and a short title composed from the
-- patient's age, sex and first condition. Notes are synthetic or TREC
-- patients only, never real patient data. agent_run_id is the agent's own
-- run id, to find the run in the agent's logs.

create table public.match_runs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users (id) on delete cascade,
  agent_run_id uuid not null,
  title text not null check (char_length(title) between 1 and 200),
  -- The same limit as the match form and the agent (MAX_NOTE_CHARS).
  note text not null check (char_length(note) between 1 and 20000),
  -- The parsed ranked trials, best first, in the web app's own shape.
  trials jsonb not null check (jsonb_typeof(trials) = 'array'),
  -- Stored so the history list never has to load the trials.
  trial_count integer generated always as (jsonb_array_length(trials)) stored,
  created_at timestamptz not null default now()
);

comment on table public.match_runs is
  'Saved match runs: the patient note searched, its ranked trials and a title. Notes are synthetic or TREC patients only.';

create index match_runs_user_id_created_at_idx
  on public.match_runs (user_id, created_at desc);

alter table public.match_runs enable row level security;

create policy "Users can read their own match runs"
  on public.match_runs for select
  to authenticated
  using ((select auth.uid()) = user_id);

-- No write policies: the web app inserts through Kysely as the owner.
revoke insert, update, delete on public.match_runs from anon, authenticated;
