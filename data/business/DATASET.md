# Synthetic small-business sample spreadsheets

These files are **made-up** and exist so the "Chat with Your Spreadsheet" demo
can be run without any real customer, patient, or employee records.

There are no personal names, phone numbers, emails, street addresses, or
member IDs. Staff are labeled only as "Tech A", "Stylist B", "Provider A",
"Hygienist 1", and so on. Cities listed for HVAC service areas are just
region labels (Tampa, Brandon, Valrico, Riverview, Plant City).

| File | Business (fictional) | What's in it |
| --- | --- | --- |
| `hvac_service_calls.csv` | Bay Breeze HVAC | Calls by hour, missed vs answered, job type, revenue |
| `salon_bookings_revenue.xlsx` and `salon_bookings_revenue.csv` | Palm & Pine Salon | Bookings, service type, completed / no-show / cancelled, revenue |
| `dental_appointments.csv` | Oak Street Family Dental | Appointments by provider and hour, no-shows, late cancels, billed amount |

Dates fall in August–October 2026. Amounts and volumes are invented.

Regenerate the files with:

```bash
python -m spreadsheet_chat.datasets
```
