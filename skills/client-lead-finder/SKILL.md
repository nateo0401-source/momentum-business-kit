---
name: client-lead-finder
description: Finds small-business leads who are good prospects for content creation / social media services, scores each one 1-20 (fit + intent), and logs them into the user's Airtable "Lead Pipeline" base. Use this whenever the user asks to find leads, find clients, find prospects, build a lead list, prospect for clients, or wants new business leads for their content/social media/AI automation service. Trigger even if they just say "find me some leads" or name an industry/city without more detail.
---

# Client Lead Finder

Finds small businesses that are good targets for a content-creation / social-media service, scores them, and logs them into Airtable.

## The business this is for

The user runs a content creation service that sells to small businesses (e.g. gyms, restaurants, contractors, local retail). A "good lead" is a business that:
- Is the right *type* and *size* to plausibly pay for ongoing content/social media help (FIT)
- Visibly needs it — weak or stale online presence (INTENT)

This skill does NOT find leads for the user's own company to be a client of someone else — it finds prospects the user can pitch their service to.

## Step 1: Get the search parameters

Ask the user (one question, batch if possible):
- What industry/business type? (default to: gyms, restaurants, contractors, salons/spas, dentists/medical offices — these are common content-starved local businesses)
- What city/region?
- How many leads? (default: 10)

Don't over-ask — if the user already gave industry + location in their message, just confirm count and move on.

## Step 2: Find candidate businesses

Use `places_search` (preferred — gives address, website, rating, review count in one call) and/or `web_search` to find businesses matching the criteria. Pull more candidates than needed (aim for ~2x the target count) since some will score low and get dropped.

For each candidate, try to gather:
- Business name, website, location, contact info (if findable — Google Business listing, site contact page)
- Social media presence: Instagram/Facebook activity, posting frequency, follower count
- Website quality: last-updated signals, mobile-friendliness, presence of video/photo content
- Review count + rating (proxy for business size/establishment)

Use `web_fetch` on the business's website and social profiles when a quick look would clarify the score — don't over-research a single lead for more than 1-2 fetches.

## Step 3: Score each lead (1-20 total)

**Fit Score (0-10)** — could this business plausibly become a paying client?
| Signal | Points |
|---|---|
| Industry is a strong content-services fit (service business, visual/local appeal) | 0-3 |
| Looks established (reviews >20, multiple years in business, real storefront/location) | 0-3 |
| Likely has *some* marketing budget (not a brand-new one-person operation) | 0-2 |
| Local / reachable for the user to service | 0-2 |

**Intent Score (0-10)** — how visibly do they need content help?
| Signal | Points |
|---|---|
| Social media is inactive, inconsistent, or absent (no posts in 30+ days, or no account) | 0-4 |
| Website is dated, generic, or has no photo/video content | 0-3 |
| Competitors in the same area visibly outpace them on social/content | 0-2 |
| No signs of running paid ads or working with an agency already | 0-1 |

Total Score = Fit + Intent (1-20). Don't agonize over precision — these are directional scores to help the user prioritize who to call first, not a scientific instrument.

## Step 4: Check for duplicates, then log to Airtable

Base: "Lead Pipeline", table: "Leads". Look both up by name with `Airtable:search_bases` and `Airtable:list_tables_for_base`. The schema is in `airtable-pipeline/schema.json` in this repo.

Before adding, use `Airtable:search_records` (query: company name, fields: ALL_SEARCHABLE_FIELDS) to check if the lead is already in the base. Skip duplicates — don't re-add.

For new leads, use `Airtable:create_records_for_table` with fields:
- Company Name
- Website
- Industry
- Location
- Contact Name / Contact Email / Contact Phone (whatever you found — leave blank if not found, don't guess)
- Fit Score, Intent Score (Total Score is a formula field — don't write to it directly)
- Status: "New"
- Source: how you found them (e.g. "Google Maps search - gyms Worcester MA")
- Date Added: today's date

## Step 5: Report back to the user

Summarize in chat (don't just dump the formula field reasoning) — a short table: Company | Score | one-line reason they're a good fit. Sort highest score first. Tell them how many were added vs. skipped as duplicates.

## Notes
- If `places_search` and `web_search` both come up thin for a niche industry/location combo, say so rather than inventing leads. Never fabricate contact info or scores — every lead must trace back to something actually found.
- If the user wants to adjust the scoring weights or target industries permanently, update this file rather than re-asking every time.
