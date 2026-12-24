begin;
select plan(9);

insert into auth.users (id, email)
values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.com'),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.com');

insert into public.match_runs (id, user_id, agent_run_id, title, note, trials)
values
  (
    '10000000-0000-0000-0000-00000000000a',
    '00000000-0000-0000-0000-00000000000a',
    gen_random_uuid(),
    '58-year-old woman with breast cancer',
    '58-year-old woman with HER2-positive breast cancer.',
    '[{"nctId": "NCT00000001"}, {"nctId": "NCT00000002"}]'
  ),
  (
    '10000000-0000-0000-0000-00000000000b',
    '00000000-0000-0000-0000-00000000000b',
    gen_random_uuid(),
    'Patient',
    'Synthetic note.',
    '[]'
  );

select is(
  (select trial_count from public.match_runs where id = '10000000-0000-0000-0000-00000000000a'),
  2,
  'trial_count is computed from the trials array'
);

select throws_ok(
  $$insert into public.match_runs (user_id, agent_run_id, title, note, trials)
    values ('00000000-0000-0000-0000-00000000000a', gen_random_uuid(), 'x', 'n', '{}')$$,
  -- trial_count's jsonb_array_length rejects it before the check runs.
  '22023',
  null,
  'trials must be a JSON array'
);

select throws_ok(
  $$insert into public.match_runs (user_id, agent_run_id, title, note, trials)
    values ('00000000-0000-0000-0000-00000000000a', gen_random_uuid(), 'x', '', '[]')$$,
  '23514',
  null,
  'the note cannot be empty'
);
select throws_ok(
  $$insert into public.match_runs (user_id, agent_run_id, title, note, trials)
    values ('00000000-0000-0000-0000-00000000000a', gen_random_uuid(), 'x', repeat('x', 20001), '[]')$$,
  '23514',
  null,
  'the note is at most 20,000 characters'
);

-- Act as Alice.
set local role authenticated;
select set_config('request.jwt.claims', '{"sub": "00000000-0000-0000-0000-00000000000a", "role": "authenticated"}', true);

select results_eq(
  'select id from public.match_runs',
  $$values ('10000000-0000-0000-0000-00000000000a'::uuid)$$,
  'a user can only read their own match runs'
);

select throws_ok(
  $$insert into public.match_runs (user_id, agent_run_id, title, note, trials)
    values ('00000000-0000-0000-0000-00000000000a', gen_random_uuid(), 'Mine', 'n', '[]')$$,
  '42501',
  null,
  'a user cannot insert match runs'
);
select throws_ok(
  $$update public.match_runs set title = 'Renamed' where id = '10000000-0000-0000-0000-00000000000a'$$,
  '42501',
  null,
  'a user cannot update match runs'
);
select throws_ok(
  $$delete from public.match_runs where id = '10000000-0000-0000-0000-00000000000a'$$,
  '42501',
  null,
  'a user cannot delete match runs'
);

reset role;
delete from auth.users where id = '00000000-0000-0000-0000-00000000000b';
select is(
  (select count(*)::int from public.match_runs where user_id = '00000000-0000-0000-0000-00000000000b'),
  0,
  'deleting the auth user deletes their match runs'
);

select * from finish();
rollback;
