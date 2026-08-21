# Cal.com setup

API v2 uses **two** `cal-api-version` values:

- Slots / reservations: `2024-09-04`
- Bookings (create / get / cancel / reschedule): `2024-08-13`  
  Using `2024-09-04` on `POST /v2/bookings` returns `404 Cannot POST /v2/bookings`.

1. Create API key `cal_...` (Cal.com → Settings → Developer → API keys). Put it in `.env` as `CALCOM_API_KEY`.
2. Create an event type for HVAC visits (e.g. 60–90 min). Copy the numeric event type id into `.env` as `CALCOM_DEFAULT_EVENT_TYPE_ID` (also used as scheduler `resource_key`).
3. Slots: `GET /v2/slots`. Holds: `POST /v2/slots/reservations`. Bookings: `POST /v2/bookings` with start in **UTC** (`…Z`).
4. Restart the API after changing env. Voice tools then use live Cal.com (no fixture).
5. This product will not claim a booking without a provider booking id (`book_appointment` → `status=confirmed` + `provider_booking_id`).
