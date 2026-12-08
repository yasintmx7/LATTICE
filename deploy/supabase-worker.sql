-- Manual production bootstrap, separate from portable schema migrations.
-- Enable pg_cron, pg_net and Vault in Supabase first. Store these named secrets in
-- Vault through the dashboard: lattice_worker_url (full HTTPS /internal/worker/tick URL)
-- and lattice_worker_token (same random secret as the backend environment).
-- Never paste actual secrets in this tracked file.
-- pg_net temporarily queues decrypted authorization: restrict the queue explicitly.
REVOKE ALL ON net.http_request_queue FROM PUBLIC, anon, authenticated;
REVOKE ALL ON net.http_request_queue FROM lattice_api, lattice_auth, lattice_worker;

SELECT cron.schedule(
  'lattice-bounded-worker', '* * * * *',
  $worker$
    SELECT net.http_post(
      url := (SELECT decrypted_secret FROM vault.decrypted_secrets WHERE name='lattice_worker_url'),
      headers := jsonb_build_object('Content-Type','application/json','Authorization',
        'Bearer ' || (SELECT decrypted_secret FROM vault.decrypted_secrets WHERE name='lattice_worker_token')),
      body := '{}'::jsonb,
      timeout_milliseconds := 50000
    );
  $worker$
);
-- Disable with: SELECT cron.unschedule('lattice-bounded-worker');
-- Verify cron.job_run_details and net._http_response as admin; never expose them publicly.
