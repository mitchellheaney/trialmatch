-- Adds a limit for waking the GPU encoders when a user opens /match. Each wake
-- keeps a T4 billing for up to 5 minutes, so a script must not be able to
-- keep one up; 20 an hour still covers a user returning to /match several
-- times. `create or replace` keeps the function's revoked execute grants.

create or replace function private.check_rate_limit(p_user_id uuid, p_action text)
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
    when 'match' then
      v_limit := 10;
      v_window := interval '1 hour';
    when 'warm_gpu' then
      v_limit := 20;
      v_window := interval '1 hour';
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
