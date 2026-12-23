# Creating a real Square invoice for the payment link

The user wants every finished invoice to include a real, clickable payment link (not a
placeholder) that takes their client to a page showing the exact amount owed —
including any tax — before they pay. They already has a Square account connected, so
use the `mcp__Square__*` tools rather than inventing a generic "send me money" link.

## Why this needs a confirm-before-write step

Square's own tool description is explicit: don't call create/publish/send methods
unless the seller has explicitly confirmed the exact action after seeing a draft in
the current conversation. "Make an invoice" on its own is not enough confirmation —
The user needs to see the numbers first. This matters doubly here because a published
Square invoice can email the client automatically — that's irreversible in the sense
that the client has now seen a bill. So the sequence is always: build the draft PDF
first with the real numbers → show it to the user → only then touch Square.

## Recommended call sequence

1. `mcp__Square__get_workflow_info()` (no args) to see if a dedicated invoicing
   workflow exists — check for anything invoice-related before assembling raw calls.
2. `mcp__Square__get_service_info({"service": "invoices"})` to see available methods
   and any agent hints for the invoices service (and `"orders"` if the invoice needs
   an underlying order/catalog line items rather than ad-hoc line items).
3. `mcp__Square__get_type_info({"service": "invoices", "method": "create"})` (and
   `"publish"`) to see the exact request shape before calling anything — Square's
   invoice payloads are picky about required fields (location_id, an order or ad-hoc
   line items, a customer with at least an email or phone, due date, etc.).
4. You'll likely need a customer on file first. If the client doesn't already exist
   as a Square customer, check `mcp__Square__get_service_info({"service": "customers"})`
   for how to create one — you'll need at least a name and email/phone to send an
   invoice to.
5. Create the invoice in **draft/unpublished** state first via
   `mcp__Square__make_api_request` with `service: "invoices"`, `method: "create"`,
   passing the same line items, quantities, and tax treatment already shown to the user
   in the PDF draft — the Square invoice and the PDF must always agree on the
   numbers. Never let Square compute different totals than the PDF; if Square's
   tax/rounding produces a different total than the Decimal math in
   `scripts/generate_invoice.py`, stop and reconcile before going further.
6. Only call `publish` (or whatever the actual send/finalize method is called) after
   the user has explicitly said to send it — a simple "looks good" in response to a
   draft is confirmation enough; radio silence or "build the invoice" alone is not.
7. Read the `public_url` (or equivalent) off the created/published invoice response
   — that's the real payment link. Feed it into `payment_link` in the invoice spec
   and re-run `scripts/generate_invoice.py` to produce the final PDF with the real
   link baked in, instead of the placeholder used for the draft preview.

## If Square isn't cooperating

If a required field is unclear from `get_type_info`, don't guess blindly at payload
shape — mistakes here mean either a failed API call or, worse, a malformed invoice
reaching a real client. Ask the user for the missing piece (e.g. client email/phone) if
it's genuinely something only they'd know, rather than inventing a placeholder.
