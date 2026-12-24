begin;
select plan(7);

select has_table('private', 'match_cache', 'private.match_cache exists');

select is(
  (select relrowsecurity from pg_class where oid = 'private.match_cache'::regclass),
  true,
  'match_cache has row level security enabled'
);

select is(
  (select count(*)::int
   from information_schema.role_table_grants
   where table_schema = 'private'
     and table_name = 'match_cache'
     and grantee in ('anon', 'authenticated')),
  0,
  'anon and authenticated hold no privileges on match_cache'
);

select throws_ok(
  $$insert into private.match_cache (note_sha256, agent_run_id, title, trials)
    values ('not-a-hash', gen_random_uuid(), 'x', '[]')$$,
  '23514',
  null,
  'the key must be a lowercase SHA-256 hex digest'
);
select throws_ok(
  $$insert into private.match_cache (note_sha256, agent_run_id, title, trials)
    values (repeat('a', 64), gen_random_uuid(), 'x', '{}')$$,
  '23514',
  null,
  'trials must be a JSON array'
);

set local role authenticated;
select throws_ok(
  'select count(*) from private.match_cache',
  '42501',
  null,
  'signed-in API users cannot read the cache'
);
reset role;
set local role anon;
select throws_ok(
  'select count(*) from private.match_cache',
  '42501',
  null,
  'anon cannot read the cache'
);
reset role;

select * from finish();
rollback;
