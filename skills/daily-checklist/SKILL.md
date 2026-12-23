---
name: daily-checklist
description: Runs the user's daily social-media check-in. Pulls the latest posts for every social profile on their watch list (via the xpoz connector) and surfaces any NEW comments since the last run so nothing goes unanswered, then asks whether any new profiles should be added to the list. Use this whenever the user says "daily checklist", "run my checklist", "check my comments", "any new comments", "check my socials", "social check-in", "run my daily", or otherwise wants to review recent comment activity across their tracked social accounts. Trigger even if they phrase it loosely like "check my pages" or "what's new on my socials."
---

# Daily Checklist

A once-a-day routine that keeps the user on top of comment activity across the social profiles they care about. For each profile on the watch list, it pulls recent posts and flags comments that are new since the last time the checklist ran — so the user can reply fast and never miss engagement.

## The business this is for

The user runs a content-creation / social-media service and also manages their own and clients' social presence. Responding quickly to comments drives reach and makes clients happy, so a fast daily sweep of "what's new to reply to" is valuable. This skill is that sweep.

## How the data works (important context)

Social data comes from the **xpoz** connector, which reads **public** profiles by handle — there is no login/OAuth step. So "connecting a profile" simply means adding its username/handle and platform to the watch list. If a profile is private, xpoz can't read it; note that to the user rather than failing silently.

xpoz tools are loaded on demand — call `tool_search` (e.g. `tool_search(query="xpoz instagram posts by user")`) to load the exact tool + parameters before using it. Do not guess parameter names.

Rough tool map by platform (confirm names/params via `tool_search` at runtime):
- **Instagram**: resolve user with `getInstagramUser` → recent posts with `getInstagramPostsByUser` → comments per post with `getInstagramCommentsByPostId`
- **TikTok**: `getTiktokUser` → `getTiktokPostsByUser` → `getTiktokCommentsByPostId`
- **X / Twitter**: `getTwitterUser` → `getTwitterPostsByAuthor` → `getTwitterPostComments`
- **Reddit** (optional): `getRedditUser` → the user's recent posts → `getRedditPostWithCommentsById`

## Where the watch list lives

The watch list and last-checked timestamps are stored in **Airtable** so they persist between runs. Base name: **"Social Media Monitor"**, table: **"Profiles"**.

Fields:
- `Platform` (single select: Instagram, TikTok, X, Reddit)
- `Handle` (the @username, no leading @ needed)
- `Profile URL` (optional)
- `Owner` (optional — e.g. "Mine" or the client's name, so the user knows whose page it is)
- `Last Checked` (date/time — when the profile was last checked)
- `Seen Comment IDs` (long text — comment IDs already shown, one per line; this is what decides what's "new")
- `Active` (checkbox — skip unchecked profiles)
- `Notes` (optional)

## Step 1 — Locate (or create) the watch list

Use `tool_search` to load Airtable tools, then:
1. `search_bases` for "Social Media Monitor". If found, get the base + "Profiles" table IDs.
2. If it does NOT exist, this is a first run — create the base/table with the fields above using `create_base` / `create_table`, tell the user you've set it up, and treat the watch list as empty.

Never hard-code IDs — always resolve them by name each run, because the base may be created fresh.

## Step 2 — Ask about new profiles to add (ALWAYS, every run)

This happens on every run, before checking comments — it is a defining feature of the skill. Ask the user, plainly:

> "Any new profiles to add to the checklist before I run it?"

If yes, collect for each: platform + handle (and optionally owner/label). Quickly validate each handle exists by resolving it with the matching xpoz `get<Platform>User` tool. If it resolves, add a row with `Active` = true and `Last Checked` and `Seen Comment IDs` left blank (blank means "first check"; see Step 3). If it doesn't resolve or is private, tell the user and don't add it.

If the user says no, continue.

Also honor removals/pauses if the user asks ("drop X", "pause the client Y page") by unchecking `Active` or deleting the row.

## Step 3 — Check each active profile for new comments

For every `Active` profile:
1. Load the right xpoz tools for its platform (`tool_search`).
2. Resolve the profile and pull its **recent posts** (default: last ~5 posts, or posts from roughly the last 7 days — whichever is smaller — to keep it fast).
3. For each recent post, pull its **comments**.
4. Keep only comments that are **new**, meaning their ID isn't in the profile's `Seen Comment IDs`.
   - Compare IDs, not dates. In testing, Instagram comments came back from xpoz with blank dates, so a date cutoff can't be trusted. Show a comment's time only if the tool returned one.
   - If `Seen Comment IDs` is blank (first run), this is the starting point: show up to 10 comments from posts made in the last 48 hours, and say that everything after this run will be strictly new.
   - Ask for up to 300 comments per post, and compare how many came back with the post's own `commentCount`. xpoz may return only some of them (in one test, 17 of 79). When it falls short, say so: "showing 17 of 79, check the app for the rest."
   - Posts can come back in greater numbers than the limit you asked for. Sort by date and keep the newest 5.
5. Collect: platform, profile, which post (short description or link), commenter handle, comment text, and time.

Be efficient — cap total xpoz calls sensibly (e.g. don't pull comments for dozens of old posts). If a profile has many posts, focus on the most recent ones.

## Step 4 — Save what was seen

For each profile checked successfully, set `Last Checked` to now and `Seen Comment IDs` to the IDs of **every** comment fetched this run, including the ones not shown. Replace the old list so it only covers the recent posts and doesn't keep growing. If a post couldn't be read this run, keep its old IDs. Don't update either field for a profile that failed.

## Step 5 — Report back

Give the user a clean, scannable summary in chat, grouped by profile, newest first. Suggested format:

```
Daily Checklist — <date>

@handle (Instagram) — 3 new comments
  • "comment text…" — @commenter, on <post ref>
  • …

@handle (TikTok) — no new comments

Summary: X new comments across Y profiles.
```

Keep comment text short (trim long ones). If there's nothing new anywhere, say so cheerfully and briefly. Where it's easy, flag comments that look like they need a reply (questions, complaints, DMs-worthy) so the user knows where to focus first.

## Notes & edge cases

- **Private or renamed profiles**: report them as "couldn't read" rather than silently skipping, so the user can fix the handle.
- **Rate limits / errors from xpoz**: report which profiles you couldn't check and keep going with the rest. Don't update `Last Checked` or `Seen Comment IDs` for ones that failed.
- **First run with an empty list**: after Step 2, if the list is still empty, tell the user there's nothing to check yet and that they can add profiles anytime.
- **Don't fabricate**: only report comments that xpoz actually returned. Never invent commenter names or text.
- **Permanent changes**: if the user wants to change defaults (e.g. always check the last 10 posts, or always include Reddit), update this file rather than re-asking each run.
