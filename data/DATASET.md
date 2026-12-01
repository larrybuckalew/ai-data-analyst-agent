# Sample dataset (synthetic, no PII)

`florida_health_plan_premiums_sample.csv` is a **made-up** 2026 file of
ACA Marketplace and Medicare Advantage plan premiums for selected Florida
counties.

- Counties, metal levels, and premium *ranges* are loosely inspired by
  public marketplace concepts, but every issuer name, plan name, premium,
  deductible, MOOP, and star rating is fictional.
- There are no people, members, addresses, or client records in this file.
- It exists so the portfolio demo can be run without any real insurance data.

Regenerate it with:

```bash
. .venv/bin/activate
python -m analyst.dataset
```
