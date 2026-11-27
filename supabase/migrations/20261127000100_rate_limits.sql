-- App-level rate limiting for signed-in users, in Postgres so there is no extra
-- service to run. Supabase Auth already rate limits sign-up and sign-in per IP;
-- this covers actions inside the app (profile edits now, match runs later).
--
-- Fixed windows keyed on (user, action). Everything lives in the `private`
-- schema, which the Supabase Data API does not expose: only the web server
-- (Kysely, over a direct Postgres connection) calls it, after it has verified
-- the user's session. Limits are set here per action, not by the caller.

create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create table private.rate_limits (
  user_id uuid not null references auth.users (id) on delete cascade,
  action text not null,
  window_start timestamptz not null,
  count integer not null default 1,
  primary key (user_id, action, window_start)
);

-- Returns true if the call is allowed and records it; false once the limit for
-- the current window is used up.
create function private.check_rate_limit(p_user_id uuid, p_action text)
returns boolean
language plpgsql
volatile
set search_path = ''
as $$
declare
  v_limit integer;
  v_window interval;
  v_window_start timestamptz;
  v_count integer;
begin
  if p_user_id is null then
    raise exception 'check_rate_limit requires a user id' using errcode = '22004';
  end if;

  case p_action
    when 'update_profile' then
      v_limit := 10;
      v_window := interval '1 minute';
    else
      raise exception 'unknown rate limit action: %', p_action
        using errcode = '22023';
  end case;

  v_window_start := pg_catalog.date_bin(v_window, pg_catalog.now(), timestamptz '2000-01-01');

  insert into private.rate_limits as r (user_id, action, window_start)
  values (p_user_id, p_action, v_window_start)
  on conflict (user_id, action, window_start)
    do update set count = r.count + 1
  returning r.count into v_count;

  return v_count <= v_limit;
end;
$$;

revoke execute on function private.check_rate_limit(uuid, text) from public, anon, authenticated;
