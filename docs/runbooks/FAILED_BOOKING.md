# Failed booking

1. Confirm tool response was `temporary_failure` or `unavailable`, never a spoken “you're booked”.
2. Check `appointment_holds` and Cal.com reservation UID.
3. Check `appointments.status` for `ambiguous` / `failed`.
4. Retry is safe when `idempotency_key` matches.
5. If Cal.com is down, save callback lead and notify staff — do not create a Jobber visit as a fake booking.
