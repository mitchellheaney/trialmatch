begin;
select plan(8);

-- postgres created the role but is not a superuser, so it needs membership
-- to switch to it, and the role needs the schema pgTAP lives in. The
-- rollback drops both grants.
grant eval_recorder to current_user;
grant usage on schema extensions to eval_recorder;

set local role eval_recorder;
select lives_ok(
  $$insert into private.eval_runs (run_id, started_at, git_ref, git_sha, run)
    values ('trec2021-test', now(), 'main', 'abc123', '{"run_id": "trec2021-test"}')$$,
  'the recorder can add a run'
);
select is(
  (select git_ref from private.eval_runs where run_id = 'trec2021-test'),
  'main',
  'the recorder can read runs back'
);
select throws_ok(
  $$update private.eval_runs set git_ref = 'other'$$,
  '42501',
  null,
  'the recorder cannot change a run'
);
select throws_ok(
  'delete from private.eval_runs',
  '42501',
  null,
  'the recorder cannot delete runs'
);
select throws_ok(
  'select count(*) from public.profiles',
  '42501',
  null,
  'the recorder cannot read user profiles'
);
select throws_ok(
  'select count(*) from private.rate_limits',
  '42501',
  null,
  'the recorder cannot read rate limits'
);
reset role;

set local role authenticated;
select throws_ok(
  'select count(*) from private.eval_runs',
  '42501',
  null,
  'signed-in API users cannot read eval runs'
);
reset role;
set local role anon;
select throws_ok(
  'select count(*) from private.eval_runs',
  '42501',
  null,
  'anon cannot read eval runs'
);
reset role;

select * from finish();
rollback;
