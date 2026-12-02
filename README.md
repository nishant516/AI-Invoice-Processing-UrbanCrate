# AI Invoice Processing – UrbanCrate

AI-powered invoice processing for UrbanCrate: **Unstract** extracts invoice data into **Supabase (Postgres)**, and a **Streamlit** dashboard shows spend, vendor, warehouse and item analytics.

## Problem

Supplier invoices arrive as PDFs with different layouts. Typing them into a system by hand is slow and error-prone, and it makes spend analysis difficult. This project turns invoice PDFs into structured data and live analytics automatically.

## How it works

```
Invoice PDF → Unstract Prompt Studio → Supabase (Postgres) → Streamlit dashboard
```

1. **Extraction:** Each invoice PDF is processed in Unstract Prompt Studio, with one prompt per field.
2. **Storage:** The extracted fields are stored in a Supabase PostgreSQL table (`public.invoices`).
3. **Analytics:** The Streamlit app reads the table and shows KPIs, charts and data-quality checks.

## Extracted fields

| Field | Description |
|---|---|
| `invoice_number` | Unique invoice identifier (Invoice No., Bill No., Tax Invoice No., etc.) |
| `vendor_name` | The seller/supplier that issued the invoice, not the Bill To company |
| `invoice_date` | Issue date. Numeric dates are read day-first (DD/MM/YYYY) and stored as YYYY-MM-DD |
| `warehouse` | Destination warehouse from the Ship To city: Bhiwandi DC, Gurugram DC or Bengaluru DC |
| `line_items` | JSON array with description, HSN/SAC, quantity, unit, unit rate and amount |

## Dashboard features

- **KPIs:** invoice count, total spend, average invoice value, number of vendors, line items
- **Overview:** spend share by warehouse and monthly spend by warehouse
- **Vendors:** top vendors by spend, with share of total
- **Items:** top items by spend, and a price comparison of the same item across vendors
- **Data quality:** missing fields and possible duplicate invoices
- **Filters:** date range, warehouse and vendor, plus CSV download

## Tech stack

Unstract (Prompt Studio) · Supabase / PostgreSQL · Python · Pandas · Plotly · SQLAlchemy · Streamlit

## Live links

- **Live dashboard:** https://7dx5gyska6yxavnsezfmwv.streamlit.app/

## Project structure

```
├── app.py              # Streamlit dashboard
├── requirements.txt    # Python dependencies
└── README.md
```

## Run locally

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Create `.streamlit/secrets.toml` with your own database connection:

   ```toml
   DB_URL = "postgresql+psycopg2://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
   ```

   If the password has special characters, URL-encode them (for example `@` becomes `%40`).

3. Start the app:

   ```bash
   streamlit run app.py
   ```

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub.
2. On [share.streamlit.io](https://share.streamlit.io), create an app from the repository with `app.py` as the main file.
3. Under **Advanced settings → Secrets**, add the `DB_URL` line shown above.
4. Deploy.

## Adding a new invoice

1. Run the invoice PDF through the Unstract Prompt Studio project and check the output against the PDF.
2. Add the five fields as a new row in the Supabase `invoices` table, either manually or by CSV import.
3. Open the dashboard and click **Refresh data**.

## Security

- Database credentials are kept only in Streamlit Secrets or a local `secrets.toml`. They are never committed to this repository.
- Use a read-only database user for the dashboard where possible.

## Notes

- Always check extracted values against the original invoice. Coverage means a value was found, not that it is correct.
- Dates are read day-first (Indian format). Without this rule, 05/06/2026 could be misread as 6 May.

