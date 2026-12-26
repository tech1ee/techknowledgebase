SELECT name, setting, unit
FROM pg_settings
WHERE name IN ('max_connections', 'superuser_reserved_connections', 'reserved_connections')
ORDER BY name;

SELECT pid, application_name, state, wait_event_type, wait_event,
       clock_timestamp() - query_start AS observed_query_age,
       pg_blocking_pids(pid) AS blocking_pids
FROM pg_stat_activity
WHERE datname = current_database() AND backend_type = 'client backend'
ORDER BY pid;
