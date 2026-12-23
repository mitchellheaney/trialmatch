-- One row per TREC eval run, so a run can be compared with the last run on
-- main and the history stays queryable. The full run (metrics, cost, timings
-- and every topic's rankings) is the `run` document; the columns are only the
-- fields runs are looked up by.
--
-- The GitHub eval workflow connects as `eval_recorder`, which can add and read
-- runs and nothing else, so its connection string (a repository secret) cannot
-- reach user data. The role is created without a password: set one by hand in
-- the hosted project, never in a migration.

create table private.eval_runs (
  run_id text primary key,
  started_at timestamptz not null,
  -- The branch the run's code came from: `main` runs are the baselines.
  git_ref text not null,
  git_sha text,
  -- The GitHub Actions run that recorded it, if any.
  run_url text,
  run jsonb not null,
  recorded_at timestamptz not null default now()
);

create index eval_runs_ref_started_at on private.eval_runs (git_ref, started_at desc);

-- Locked down like every table, even though only direct connections use it.
alter table private.eval_runs enable row level security;

do $$
begin
  if not exists (select from pg_catalog.pg_roles where rolname = 'eval_recorder') then
    create role eval_recorder nologin;
  end if;
end;
$$;

grant usage on schema private to eval_recorder;
grant select, insert on private.eval_runs to eval_recorder;

create policy eval_recorder_insert on private.eval_runs
  for insert to eval_recorder with check (true);
create policy eval_recorder_select on private.eval_runs
  for select to eval_recorder using (true);
