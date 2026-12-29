# Lab 8 - Domain types and taint map (Task 8)

**Empty group:** adding an expense to a group without members returns 409 and stores nothing.

**Shares:** amounts are split in integer cents. Leftover cents go to the first members by user id, so the shares always sum to the total.

## Taint map

All fields come from the client (TB1). They can cross into SQL (TB2, always bound parameters), files (TB3), the currency service (TB4) and the webhook (TB5). The types are in [schemas.py](../app/schemas.py).

| Field | Gates | Sinks |
|---|---|---|
| `amount`, `currency` | `Amount` and `Currency`, then `Money` - admin refund takes any `float` | Arithmetic in cents, SQL, currency service (`currency` only), webhook (`amount` only) |
| `payer` | `MemberName` | SQL |
| `filename`, receipt content | PNG or JPEG only, max 5 MB, server picks the name | File write |
| `webhook_url` | `HttpsUrl` - the domain can point to an internal address | External call |
| `group_id` | `GroupID` for add expense and settle, otherwise `int` | SQL, webhook |
| `email`, `payer_email`, `from_user`, `to_user`, `user_email` | `Email` - not checked in login and admin refund | SQL, webhook, log |
| Group `name`, `description` | `GroupName` - `description` has no limit | SQL |
| Receipt `name` (download) | - | File read |
| Report body | Max 1 MB, `ReportIn` | Row count |
| `password`, `Authorization` header | MD5, token check - password is logged, `alg=none` is accepted | SQL, log |
