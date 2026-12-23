#!/usr/bin/env python3
"""
generate_questionnaire.py

Builds a branded "Content Discovery Questionnaire" .docx that the user can send to
a new client so they know exactly what to create for them before they start
building a post. Takes a JSON spec and a target path; every section is fixed
(so the questionnaire is always complete and consistent) but the header is
personalized to the client and to the user's business info.

Usage:
    python3 generate_questionnaire.py spec.json output.docx
"""

import sys
import json

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ACCENT = RGBColor(0x1F, 0x4E, 0x5F)   # deep teal — used for headings
MUTED = RGBColor(0x66, 0x66, 0x66)


def set_cell_border_bottom(cell, color="CCCCCC", sz=6):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    tcPr.append(borders)


def add_heading(doc, text, size=15, space_before=18, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = ACCENT
    # thin rule under the heading
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "1F4E5F")
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p


def add_field_line(doc, label, blank_width_chars=40):
    """A question with a single fill-in-the-blank line."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(label + "  ")
    run.font.size = Pt(11)
    blank = p.add_run("_" * blank_width_chars)
    blank.font.size = Pt(11)
    blank.font.color.rgb = MUTED
    return p


def add_field_lines(doc, label, num_lines=2):
    """A question that needs a longer written answer -> ruled lines."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(label)
    run.font.size = Pt(11)
    run.bold = True
    for _ in range(num_lines):
        line = doc.add_paragraph()
        line.paragraph_format.space_after = Pt(10)
        r = line.add_run("_" * 78)
        r.font.size = Pt(11)
        r.font.color.rgb = MUTED


def add_checkboxes(doc, label, options, note=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(label)
    run.font.size = Pt(11)
    run.bold = True
    box_p = doc.add_paragraph()
    box_p.paragraph_format.space_after = Pt(10)
    box_p.paragraph_format.left_indent = Inches(0.15)
    for i, opt in enumerate(options):
        r = box_p.add_run(("☐  " + opt))
        r.font.size = Pt(11)
        if i != len(options) - 1:
            box_p.add_run("      ")
    if note:
        note_p = doc.add_paragraph()
        note_p.paragraph_format.space_after = Pt(10)
        nr = note_p.add_run(note)
        nr.italic = True
        nr.font.size = Pt(9.5)
        nr.font.color.rgb = MUTED


def build_questionnaire(spec, output_path):
    business = spec["business"]
    client = spec["client"]

    doc = Document()

    section = doc.sections[0]
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # --- Header block ---
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title_run = title_p.add_run(business.get("name", "Content Discovery Questionnaire"))
    title_run.bold = True
    title_run.font.size = Pt(20)
    title_run.font.color.rgb = ACCENT

    subtitle_p = doc.add_paragraph()
    subtitle_p.paragraph_format.space_after = Pt(2)
    sub_run = subtitle_p.add_run("Content Discovery Questionnaire")
    sub_run.font.size = Pt(13)
    sub_run.italic = True
    sub_run.font.color.rgb = MUTED

    meta_p = doc.add_paragraph()
    meta_p.paragraph_format.space_after = Pt(14)
    meta_bits = [f"Prepared for: {client.get('business_name', '')}"]
    if spec.get("prepared_date"):
        meta_bits.append(f"Date: {spec['prepared_date']}")
    meta_run = meta_p.add_run("   |   ".join(meta_bits))
    meta_run.font.size = Pt(10)
    meta_run.font.color.rgb = MUTED

    intro_p = doc.add_paragraph()
    intro_p.paragraph_format.space_after = Pt(14)
    intro_text = spec.get(
        "intro_text",
        "Thanks for working with us! The more you share here, the closer we get "
        "your content to feeling exactly like you on the first try -- no back-and-"
        "forth needed. Fill in what you can (a few sentences is plenty), skip "
        "anything that doesn't apply, and send it back whenever it's ready.",
    )
    intro_run = intro_p.add_run(intro_text)
    intro_run.font.size = Pt(11)

    # --- 1. Business Basics ---
    add_heading(doc, "1. Business Basics")
    add_field_line(doc, "Business name:")
    add_field_line(doc, "Industry / niche:")
    add_field_line(doc, "Website:")
    add_field_lines(doc, "Social media handles (Instagram, TikTok, Facebook, etc.):", num_lines=1)

    # --- 2. Brand Identity ---
    add_heading(doc, "2. Brand Identity")
    add_checkboxes(doc, "Do you have brand guidelines, a logo, or specific brand colors/fonts we should use?",
                   ["Yes -- I'll share them", "No", "Not sure"])
    add_checkboxes(
        doc,
        "How would you describe your brand's personality?",
        ["Fun & playful", "Professional & polished", "Luxury & upscale", "Edgy & bold", "Warm & family-friendly"],
    )
    add_field_lines(doc, "Anything else about your brand voice/personality we should know:", num_lines=2)

    # --- 3. Mood & Vibe for This Post ---
    add_heading(doc, "3. Mood & Vibe for This Post")
    add_field_line(doc, "In 3-5 words, how should this post FEEL?")
    add_checkboxes(doc, "Energy level:",
                   ["Calm & minimal", "Bright & energetic", "Bold & dramatic"])
    add_field_lines(doc, "Any specific colors, lighting, or style you're drawn to for this piece:", num_lines=2)

    # --- 4. What Makes You Different ---
    add_heading(doc, "4. What Makes You Different")
    add_field_lines(doc, "What's the #1 reason a customer picks you over anyone else?", num_lines=2)
    add_field_line(doc, "Who are your main competitors?")
    add_field_lines(doc, "Anything about competitor content/marketing you specifically want to avoid looking like:", num_lines=2)

    # --- 5. Audience & Goal ---
    add_heading(doc, "5. Audience & Goal")
    add_field_lines(doc, "Who is this post trying to reach? (age range, type of customer, location, etc.)", num_lines=2)
    add_checkboxes(doc, "What's the goal of this post?",
                   ["Drive sales / a promo", "Build brand awareness", "Announce an event", "Share a testimonial"],
                   note="Circle or check more than one if it applies.")
    add_field_line(doc, "What's the ONE action you want someone to take after seeing it?")

    # --- 6. Platform & Format ---
    add_heading(doc, "6. Platform & Format")
    add_checkboxes(doc, "Which platform(s) is this for?",
                   ["Instagram", "TikTok", "Facebook", "LinkedIn"])
    add_checkboxes(doc, "Preferred format:",
                   ["Reel / short video", "Photo carousel", "Single image", "Story"])

    # --- 7. Caption & Copy ---
    add_heading(doc, "7. Caption & Copy")
    add_checkboxes(doc, "Who's writing the caption?",
                   ["You write it for me", "I'll provide the text", "A mix -- I'll give key points"])
    add_field_lines(doc, "Any hashtags, keywords, or phrases to include (or avoid):", num_lines=2)

    # --- 8. Photos, Video & Other Assets ---
    add_heading(doc, "8. Photos, Video & Other Assets")
    add_field_lines(
        doc,
        "Do you have photos/videos we can use, and how will you send them "
        "(email, text, shared folder link)?",
        num_lines=2,
    )
    add_checkboxes(doc, "Do you have a logo file we can share with us?", ["Yes", "No"])
    add_checkboxes(
        doc,
        "If you don't have usable photos on hand, are you open to us sourcing stock images?",
        ["Yes", "No", "Let's discuss"],
    )

    # --- 9. References & Inspiration ---
    add_heading(doc, "9. References & Inspiration")
    add_field_lines(doc, "Links or screenshots of posts/accounts (yours or others) whose LOOK you love:", num_lines=3)
    add_field_lines(doc, "Any posts or styles you specifically do NOT want us to imitate:", num_lines=2)

    # --- 10. Anything to Avoid ---
    add_heading(doc, "10. Anything to Avoid")
    add_field_lines(
        doc,
        "Words, colors, imagery, or topics to steer clear of (include any legal/compliance notes if you're in a regulated industry):",
        num_lines=3,
    )

    # --- 11. Timing & Approval ---
    add_heading(doc, "11. Timing & Approval")
    add_field_line(doc, "When do you need this posted by?")
    add_field_line(doc, "Who has final sign-off before it goes live?")

    # --- 12. Anything Else ---
    add_heading(doc, "12. Anything Else")
    add_field_lines(doc, "Anything else we should know to get this exactly right:", num_lines=3)

    # --- Footer ---
    doc.add_paragraph()
    footer_p = doc.add_paragraph()
    footer_p.paragraph_format.space_before = Pt(10)
    footer_text = spec.get(
        "footer_text",
        "That's it -- thank you! Send this back whenever it's ready and we'll get "
        "started on content that actually looks and sounds like you.",
    )
    footer_run = footer_p.add_run(footer_text)
    footer_run.italic = True
    footer_run.font.size = Pt(10.5)
    footer_run.font.color.rgb = MUTED

    contact_bits = [business.get(v) for v in ("name", "email", "phone") if business.get(v)]
    if contact_bits:
        contact_p = doc.add_paragraph()
        cr = contact_p.add_run(" | ".join(contact_bits))
        cr.font.size = Pt(9.5)
        cr.font.color.rgb = MUTED

    doc.save(output_path)
    return output_path


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 generate_questionnaire.py spec.json output.docx")
        sys.exit(1)
    with open(sys.argv[1]) as f:
        spec = json.load(f)
    path = build_questionnaire(spec, sys.argv[2])
    print(json.dumps({"output": path}))
