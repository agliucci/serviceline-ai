# Jobber capability matrix

**API version:** `X-JOBBER-GRAPHQL-VERSION: 2025-04-16`  
**Docs date:** 18 August 2026  
**Auth:** OAuth 2.0 authorization code + PKCE S256. Access token 60 minutes. Refresh token rotation must persist the new refresh token.

This product is a **private/custom integration** unless the owner completes Jobber App Marketplace review. Marketplace approval is not claimed.

| Operation | Status | Notes |
| --- | --- | --- |
| OAuth connect/disconnect | Fully supported | `appDisconnect` + `APP_DISCONNECT` webhook |
| Token refresh + rotation | Fully supported | Redis lock per connection; persist rotated refresh token |
| `account { id name }` | Fully supported | Store provider account id |
| `clientCreate` / client update | Fully supported | Map contacts; phone search before create |
| Requests create | Fully supported (`requestCreate` on 2025-04-16) | After confirmed Cal.com booking; assessment schedule uses local date/time + timezone |
| `jobCreate` | Partially supported | Prefer `requestCreate` for voice bookings; jobCreate needs invoicing/property |
| `visitCreate` / `visitEdit` | Partially supported | Sync after Cal.com confirm; **not** exclusive-slot authority |
| Availability / hold | Unsupported in Jobber API | Performed by Cal.com |
| Quotes / invoices / payments | Unsupported in v1 | Do not collect cards on the call |
| App Marketplace listing | Unsupported until review | Private apps OK |

Webhook verification: `X-Jobber-Hmac-SHA256` Base64 HMAC-SHA256 of raw body with OAuth client secret. Respond within 1 second; process async.
