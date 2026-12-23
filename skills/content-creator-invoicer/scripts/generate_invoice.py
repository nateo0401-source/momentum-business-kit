#!/usr/bin/env python3
"""
generate_invoice.py

Builds a professional PDF invoice from a JSON spec. All money math is done
with Decimal (never float) and every total is recomputed from the line items
so the numbers on the page are always internally consistent.

Usage:
    python3 generate_invoice.py spec.json output.pdf
"""

import sys
import json
from decimal import Decimal, ROUND_HALF_UP

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_RIGHT, TA_LEFT


def money(x):
    """Quantize any numeric value to exactly 2 decimal places, banker-safe."""
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def fmt(x):
    return f"${money(x):,.2f}"


def build_invoice(spec, output_path):
    business = spec["business"]
    client = spec["client"]
    items = spec["line_items"]
    tax_rate_pct = Decimal(str(spec.get("tax_rate_pct", 0)))

    # --- All math happens here, once, in Decimal. The PDF only renders
    # --- the results of this block, so there is a single source of truth
    # --- for every number that appears on the page.
    line_rows = []
    subtotal = Decimal("0.00")
    for item in items:
        qty = Decimal(str(item.get("qty", 1)))
        rate = Decimal(str(item["rate"]))
        amount = money(qty * rate)
        subtotal += amount
        line_rows.append((item["description"], qty, rate, amount))
    subtotal = money(subtotal)

    tax_amount = money(subtotal * tax_rate_pct / Decimal("100"))
    total = money(subtotal + tax_amount)

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="RightAlign", alignment=TA_RIGHT))
    styles.add(ParagraphStyle(name="BizName", fontSize=18, leading=22,
                               fontName="Helvetica-Bold"))
    styles.add(ParagraphStyle(name="InvoiceTitle", fontSize=22, leading=26,
                               fontName="Helvetica-Bold", alignment=TA_RIGHT))
    styles.add(ParagraphStyle(name="SmallGrey", fontSize=9, leading=12,
                               textColor=colors.HexColor("#666666")))
    styles.add(ParagraphStyle(name="SmallGreyRight", fontSize=9, leading=12,
                               textColor=colors.HexColor("#666666"),
                               alignment=TA_RIGHT))

    doc = SimpleDocTemplate(
        output_path, pagesize=letter,
        topMargin=0.6 * inch, bottomMargin=0.6 * inch,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
    )
    story = []

    # Header: business info (left) / "INVOICE" + number (right)
    header_data = [[
        Paragraph(business["name"], styles["BizName"]),
        Paragraph("INVOICE", styles["InvoiceTitle"]),
    ]]
    header_table = Table(header_data, colWidths=[3.8 * inch, 3.2 * inch])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(header_table)

    biz_lines = [business.get("email", ""), business.get("phone", ""), business.get("address", "")]
    biz_lines = [l for l in biz_lines if l]
    meta_lines = [
        f"Invoice #: {spec['invoice_number']}",
        f"Invoice Date: {spec['invoice_date']}",
        f"Due Date: {spec['due_date']}",
    ]
    sub_header = [[
        Paragraph("<br/>".join(biz_lines), styles["SmallGrey"]),
        Paragraph("<br/>".join(meta_lines), styles["SmallGreyRight"]),
    ]]
    sub_header_table = Table(sub_header, colWidths=[3.8 * inch, 3.2 * inch])
    sub_header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(sub_header_table)

    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Spacer(1, 14))

    # Bill To
    bill_lines = [f"<b>Bill To</b>", client["name"]]
    if client.get("email"):
        bill_lines.append(client["email"])
    if client.get("address"):
        bill_lines.append(client["address"])
    story.append(Paragraph("<br/>".join(bill_lines), styles["Normal"]))
    story.append(Spacer(1, 18))

    # Line items table
    table_data = [["Description", "Qty", "Rate", "Amount"]]
    for desc, qty, rate, amount in line_rows:
        qty_str = str(qty).rstrip("0").rstrip(".") if "." in str(qty) else str(qty)
        table_data.append([
            Paragraph(desc, styles["Normal"]),
            qty_str,
            fmt(rate),
            fmt(amount),
        ])

    items_table = Table(table_data, colWidths=[3.4 * inch, 0.6 * inch, 1.1 * inch, 1.1 * inch])
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2f2f2f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
        ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#2f2f2f")),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 12))

    # Totals block
    totals_data = [["Subtotal", fmt(subtotal)]]
    tax_label = f"Tax ({tax_rate_pct}%)" if tax_rate_pct > 0 else "Tax"
    totals_data.append([tax_label, fmt(tax_amount)])
    totals_data.append(["Total Due", fmt(total)])

    totals_table = Table(totals_data, colWidths=[5.2 * inch, 1.1 * inch])
    totals_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#2f2f2f")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(totals_table)

    if spec.get("tax_note"):
        story.append(Spacer(1, 6))
        story.append(Paragraph(spec["tax_note"], styles["SmallGrey"]))

    story.append(Spacer(1, 22))

    # Payment link
    if spec.get("payment_link"):
        story.append(Paragraph(
            f'<b>Pay online:</b> <link href="{spec["payment_link"]}" color="blue">{spec["payment_link"]}</link>',
            styles["Normal"],
        ))
        if spec.get("payment_note"):
            story.append(Spacer(1, 4))
            story.append(Paragraph(spec["payment_note"], styles["SmallGrey"]))
        story.append(Spacer(1, 16))

    if spec.get("notes"):
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 10))
        story.append(Paragraph(spec["notes"], styles["Normal"]))

    doc.build(story)

    return {
        "subtotal": str(subtotal),
        "tax_amount": str(tax_amount),
        "total": str(total),
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 generate_invoice.py spec.json output.pdf")
        sys.exit(1)
    with open(sys.argv[1]) as f:
        spec = json.load(f)
    result = build_invoice(spec, sys.argv[2])
    print(json.dumps(result, indent=2))
