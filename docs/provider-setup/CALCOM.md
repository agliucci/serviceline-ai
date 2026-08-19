# Cal.com setup

API v2, header `cal-api-version: 2024-09-04`.

1. Create API key `cal_...`.  
2. Create event types for HVAC visit lengths. Store event type id as scheduler `resource_key`.  
3. Slots: `GET /v2/slots`. Holds: `POST /v2/slots/reservations`. Bookings: `POST /v2/bookings`.  
4. This product will not claim a booking without a provider booking id.
