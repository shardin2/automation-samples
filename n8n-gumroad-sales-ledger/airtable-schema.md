# Airtable table: `Sales Ledger`

Create one table with these fields (names must match exactly). Primary field: `Dedupe Key`.

| Field | Airtable type | Notes |
|---|---|---|
| Dedupe Key | Single line text (primary) | `sale:<id>` or `refund:<id>`; upsert match column |
| Event | Single select | `sale`, `refund` (others allowed: `dispute`, `dispute_won`) |
| Sale ID | Single line text | |
| Event Time | Date with time (UTC) | from Gumroad `sale_timestamp` |
| Product | Single line text | |
| Product ID | Single line text | |
| Buyer Email | Email | |
| Buyer Name | Single line text | |
| Amount USD | Currency ($) | cents / 100 |
| Listing Currency | Single line text | |
| Offer Code | Single line text | |
| Country | Single line text | |
| License Key | Single line text | |
| Test | Checkbox | test pings are stored but flagged |
| Refunded Flag | Checkbox | |
| Retry Count | Number | Gumroad retry attempt, 0 if first delivery |
| Signature | Single line text | `verified` / `api` |
| Source | Single select | `webhook`, `reconcile` |
| Received At | Date with time | |

Optional: a formula field `Net USD` = `IF({Event}='refund', -{Amount USD}, {Amount USD})` and a grouped view by Product for a sales summary.
