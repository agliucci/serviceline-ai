# Failed webhook

1. Signature failures: do not process; alert on rate of 401s (possible secret rotation or attack).
2. `webhook_events.process_status=failed` — inspect redacted error, retry from platform admin.
3. Duplicate `event_hash` must no-op.
4. Stripe meter identifier is `usage_records.id` — retrying usage submit is safe.
