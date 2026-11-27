-- User profiles: one row per auth.users row, created by a trigger on sign-up.
--
-- Named "profiles" rather than "users" so it is never confused with
-- auth.users, which Supabase Auth owns.
--
-- email is copied from auth.users and kept in sync by triggers, so our own
-- schema holds everything needed to move to another auth provider later.
-- auth.users stays the source of truth: users cannot edit email here.

create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  -- Null only for accounts without an email (e.g. phone sign-in, not enabled).
  email text,
  full_name text,
  avatar_url text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

comment on table public.profiles is
  'Public profile for each auth user. Rows are created by on_auth_user_created.';

create index profiles_email_idx on public.profiles (lower(email));

alter table public.profiles enable row level security;

create policy "Users can read their own profile"
  on public.profiles for select
  to authenticated
  using ((select auth.uid()) = id);

create policy "Users can update their own profile"
  on public.profiles for update
  to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

-- No insert or delete policies: the trigger inserts, and the foreign key
-- cascade deletes. Users may only change their name; email and avatar_url come
-- from Auth and the identity provider.
revoke insert, update, delete on public.profiles from anon, authenticated;
grant update (full_name) on public.profiles to authenticated;

-- Keep updated_at current.
create function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

create trigger profiles_set_updated_at
  before update on public.profiles
  for each row execute function public.set_updated_at();

-- Create the profile when a user signs up. The metadata is user-supplied (email
-- sign-up passes full_name) or comes from Google (full_name / name, avatar_url).
-- This function must never fail: an error here makes auth.signUp fail, so it
-- truncates instead of validating and ignores duplicates.
create function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, email, full_name, avatar_url)
  values (
    new.id,
    new.email,
    left(coalesce(new.raw_user_meta_data ->> 'full_name', new.raw_user_meta_data ->> 'name'), 200),
    left(new.raw_user_meta_data ->> 'avatar_url', 2000)
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

revoke execute on function public.handle_new_user() from public, anon, authenticated;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Keep profiles.email in step with auth.users. Supabase Auth only changes
-- auth.users.email once the user has confirmed the new address.
create function public.handle_user_email_change()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  update public.profiles set email = new.email where id = new.id;
  return new;
end;
$$;

revoke execute on function public.handle_user_email_change() from public, anon, authenticated;

create trigger on_auth_user_email_changed
  after update of email on auth.users
  for each row
  when (old.email is distinct from new.email)
  execute function public.handle_user_email_change();
