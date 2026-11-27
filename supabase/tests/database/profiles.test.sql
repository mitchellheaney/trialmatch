begin;
select plan(11);

-- Two users, created the way Auth creates them, so the trigger runs.
insert into auth.users (id, email, raw_user_meta_data)
values
  ('00000000-0000-0000-0000-00000000000a', 'a@example.com', '{"full_name": "Alice"}'),
  ('00000000-0000-0000-0000-00000000000b', 'b@example.com', '{"name": "Bob", "avatar_url": "https://example.com/b.png"}');

select is(
  (select full_name from public.profiles where id = '00000000-0000-0000-0000-00000000000a'),
  'Alice',
  'sign-up trigger creates a profile from full_name'
);
select is(
  (select full_name from public.profiles where id = '00000000-0000-0000-0000-00000000000b'),
  'Bob',
  'sign-up trigger falls back to the provider name'
);
select is(
  (select email from public.profiles where id = '00000000-0000-0000-0000-00000000000a'),
  'a@example.com',
  'sign-up trigger copies the email'
);

update auth.users set email = 'alice@example.com' where id = '00000000-0000-0000-0000-00000000000a';
select is(
  (select email from public.profiles where id = '00000000-0000-0000-0000-00000000000a'),
  'alice@example.com',
  'an email change in auth.users is copied to the profile'
);

-- Act as Alice.
set local role authenticated;
select set_config('request.jwt.claims', '{"sub": "00000000-0000-0000-0000-00000000000a", "role": "authenticated"}', true);

select results_eq(
  'select id from public.profiles',
  $$values ('00000000-0000-0000-0000-00000000000a'::uuid)$$,
  'a user can only read their own profile'
);

update public.profiles set full_name = 'Mallory' where id = '00000000-0000-0000-0000-00000000000b';
reset role;
select is(
  (select full_name from public.profiles where id = '00000000-0000-0000-0000-00000000000b'),
  'Bob',
  'a user cannot update another user''s profile'
);
set local role authenticated;

select lives_ok(
  $$update public.profiles set full_name = 'Alice Smith' where id = '00000000-0000-0000-0000-00000000000a'$$,
  'a user can update their own name'
);
select throws_ok(
  $$update public.profiles set avatar_url = 'https://evil.example' where id = '00000000-0000-0000-0000-00000000000a'$$,
  '42501',
  null,
  'a user cannot change their avatar_url'
);
select throws_ok(
  $$update public.profiles set email = 'mallory@example.com' where id = '00000000-0000-0000-0000-00000000000a'$$,
  '42501',
  null,
  'a user cannot change their email in the profile'
);
select throws_ok(
  $$insert into public.profiles (id) values ('00000000-0000-0000-0000-00000000000c')$$,
  '42501',
  null,
  'a user cannot insert profiles'
);

reset role;
delete from auth.users where id = '00000000-0000-0000-0000-00000000000b';
select is(
  (select count(*)::int from public.profiles where id = '00000000-0000-0000-0000-00000000000b'),
  0,
  'deleting the auth user deletes the profile'
);

select * from finish();
rollback;
