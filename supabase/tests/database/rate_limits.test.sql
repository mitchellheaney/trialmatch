begin;
select plan(12);

insert into auth.users (id, email)
values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.com'),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.com');

-- Browser roles (anon and signed-in users) cannot reach the limiter at all.
set local role authenticated;
select throws_ok(
  $$select private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'update_profile')$$,
  '42501',
  null,
  'signed-in API users cannot call the limiter'
);
reset role;
set local role anon;
select throws_ok(
  'select count(*) from private.rate_limits',
  '42501',
  null,
  'anon cannot read the rate limit table'
);
reset role;

-- The web server's connection (table owner) can.
select is(
  (select bool_and(private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'update_profile'))
   from generate_series(1, 10)),
  true,
  'the first 10 profile updates in a window are allowed'
);
select is(
  private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'update_profile'),
  false,
  'the 11th profile update in a window is refused'
);
select is(
  (select bool_and(private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'match'))
   from generate_series(1, 10)),
  true,
  'the first 10 match runs in a window are allowed, after profile updates are used up'
);
select is(
  private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'match'),
  false,
  'the 11th match run in a window is refused'
);
select is(
  (select window_start = date_trunc('hour', now())
   from private.rate_limits
   where user_id = '00000000-0000-0000-0000-00000000000a' and action = 'match'),
  true,
  'match runs are counted per hour'
);
select is(
  (select bool_and(private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'warm_gpu'))
   from generate_series(1, 20)),
  true,
  'the first 20 GPU wakes in a window are allowed, after match runs are used up'
);
select is(
  private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'warm_gpu'),
  false,
  'the 21st GPU wake in a window is refused'
);
select is(
  (select window_start = date_trunc('hour', now())
   from private.rate_limits
   where user_id = '00000000-0000-0000-0000-00000000000a' and action = 'warm_gpu'),
  true,
  'GPU wakes are counted per hour'
);
select throws_ok(
  $$select private.check_rate_limit('00000000-0000-0000-0000-00000000000a', 'anything_else')$$,
  '22023',
  null,
  'unknown actions are rejected'
);
select is(
  private.check_rate_limit('00000000-0000-0000-0000-00000000000b', 'update_profile'),
  true,
  'limits are per user'
);

select * from finish();
rollback;
