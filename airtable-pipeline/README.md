# Airtable Lead Pipeline + Monday Brief

A five-table Airtable base that follows a business from first contact to finished content, plus a weekly Claude task that reads it and says what to do next.

```mermaid
flowchart LR
  L[Leads<br>scored 1-20] --> E[Email Log<br>every touch]
  L -->|won| C[Clients]
  C --> K[Content Calendar]
  O[Sales Objectives] --> B((Monday brief))
  L --> B
  E --> B
  K --> B
```

## What's here

| File | What it's for |
|---|---|
| `schema.json` | Every table, field, dropdown option and link |
| `sales-objectives.csv` | Starter targets to import |
| `monday-brief.md` | The prompt for the weekly brief |

## Set it up

1. Connect Airtable to Claude.
2. Give Claude `schema.json` and say: "Create this base in my Airtable workspace." If it can't add the Total Score formula, add it by hand: `{Fit Score} + {Intent Score}`.
3. Import `sales-objectives.csv` into the Sales Objectives table.
4. Schedule the prompt in `monday-brief.md` for Monday mornings.

## How to use it

- Log every outreach touch in Email Log with a Follow-Up Due date, so nothing goes cold.
- When a lead says yes, set it to Won, add a Clients record and link the original lead.
- Raise the targets as you start hitting them.
