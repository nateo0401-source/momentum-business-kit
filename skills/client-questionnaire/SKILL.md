---
name: client-questionnaire
description: Generates a branded "Content Discovery Questionnaire" Word doc (.docx) that the user sends to a new or existing client so they know exactly what to create for them -- their brand, mood/vibe, competitors and differentiators, target audience, platform/format, assets and references, and everything else needed to build the post -- plus a short ready-to-send email/text draft to go with it. Always use this skill whenever the user says things like "make a questionnaire for [client]," "client intake," "new client questionnaire," "send [client] the brief form," "content discovery form," "figure out what they want," or hands off a client/business name wanting to know what to ask them before starting their content -- even if they don't spell out every question themselves. This skill is for producing the actual intake questionnaire document and send-message, not for building the finished post itself (that's p-editor) or for billing (that's content-creator-invoicer).
---

# Client Questionnaire

The user is a one-person content creator / social media manager. Before they can build
a post for a client, they need to know their brand, their vibe, and what they
actually want -- otherwise they're guessing. This skill is the "discovery call in a
document": a clean questionnaire they send the client to fill out, so the answers
are on paper (and in the client's own words) before they ever open CapCut, Canva,
or P-editor.

## What it produces

Two things, every time:

1. **A `.docx` questionnaire** — branded with the user's business info, personalized
   to the client's business name, with 12 fixed sections covering everything
   needed to build content that actually fits them (see "The questions" below).
2. **A short send message** — an email or text draft, in the user's
   voice (same tone used by the `client-emailer` skill), that says "here's a
   quick form so we nail your first post" and attaches/links the questionnaire.

## Step 1 — Get the essentials

You only need two things to generate a questionnaire: **the client's business
name** and **the user's business info** (name, email, phone for the footer/branding).

For the user's business info, check for `Invoice_Business_Info.json` in the
**Content Creator** folder on their device first (the `content-creator-invoicer`
skill creates this on the first real invoice). If it exists, reuse it silently —
don't re-ask, and don't ask the user to choose between business names; whatever's in that file is the one to use for
consistency across every client-facing document. If it doesn't exist yet, ask
the user once for their business name + contact info, and offer to save it to that
same file so future invoices and questionnaires both skip the question.

For the client, the user is casual and often just gives a name ("send Sal's Auto
Detailing the intake form") — that's enough, no need to interrogate them further.
If they mention a contact person or preferred send channel (email vs. text),
grab that too since it shapes the send-message draft.

## Step 2 — Generate the questionnaire

Build a JSON spec and run `scripts/generate_questionnaire.py`. It does all the
document layout itself — headings, checkboxes, fill-in lines — so every
questionnaire is complete and consistently formatted; you only supply the
personalization.

```
python3 scripts/generate_questionnaire.py spec.json output.docx
```

Spec shape:

```json
{
  "business": {"name": "Your Business", "email": "you@example.com", "phone": "(555) 555-0100"},
  "client": {"business_name": "Sal's Auto Detailing"},
  "prepared_date": "July 1, 2026"
}
```

`intro_text` and `footer_text` are optional overrides if a particular client
needs different framing (e.g. a returning client vs. a brand-new one) — the
script has good defaults for a first-time client, so only pass these if there's
a real reason to change the wording.

### The questions

The 12 sections are fixed in the script on purpose — they're the result of
thinking through everything actually needed to build a post without a
back-and-forth: business basics, brand identity, mood/vibe for this specific
post, what makes the client different from competitors (and which competitors
to know about), audience and goal, platform and format, who's writing the
caption, what photo/video assets exist (and how they'll get to the user — mention
the `P-editor Media` folder workflow if the client will be sending the user raw
files), references/inspiration (including what NOT to imitate), things to
avoid, timing and who signs off, and a catch-all for anything else. Don't trim
sections to make the document shorter — a client skipping a question costs
nothing, but the user having to chase down a missing answer later costs a lot more
of their time than one more line on a form.

If a particular client conversation surfaces a need for an extra question that
doesn't fit the 12 sections (e.g. a franchise needing corporate approval, or a
regulated industry needing a disclaimer field), it's fine to add a short
one-off question to the generated file by hand after generation, or extend the
script if the user wants it to become a standard question going forward.

## Step 3 — Verify the output

Render it and actually look at it before sending anything to the user — a
questionnaire with broken formatting undermines the professional impression:

```bash
python3 ../docx/scripts/office/soffice.py --headless --convert-to pdf output.docx
pdftoppm -jpeg -r 100 output.pdf page
```

Then `Read` the resulting `page-*.jpg` files. Check that the client's business
name and the user's business info actually landed in the header/footer, and that
nothing overflows a line oddly.

## Step 4 — Draft the send message

Write a short email or text (the user's choice, or ask if it's not obvious from
context) that:

- Opens direct and warm, not corporate — personal and professional,
  not stiff.
- Explains in one line why the form helps ("so I nail the vibe on the first
  try instead of guessing").
- Sets a light expectation on time (a few sentences per question is plenty —
  this shouldn't feel like homework).
- Attaches or references the questionnaire file.

Keep it to a few sentences — this is a cover note, not the pitch itself.

## Step 5 — Deliver

Send the user both files: the `.docx` questionnaire (`SendUserFile`) and the
message draft (as chat text, so they can copy/edit it before sending). Offer to
save the questionnaire into a `Client-Questionnaires/` folder inside the
**Content Creator** folder on their device (create it the first time it's
needed, same pattern as `Finished-invoices/`), named
`Questionnaire_<ClientName>_<YYYY-MM-DD>.docx` with spaces/punctuation
stripped from the client name.

## A note on tone

The user prefers not to deal with the mechanics — they want to hand a client's name off and get back a
ready-to-send form, not fill one out themselves. Keep your own questions to them
minimal (business info + client name is usually all you need) and default
sensibly on everything else.
