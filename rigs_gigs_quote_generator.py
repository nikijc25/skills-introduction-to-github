#!/usr/bin/env python3
"""
RIGS & GIGS — Branded Quote PDF Generator (v1)
Produces high-quality HTML→PDF quotes matching the RASCAL/Barings/Gilham style.
Uses WeasyPrint for pixel-perfect rendering.
"""

import json
import sys
import os
from weasyprint import HTML
from datetime import datetime, timedelta
import base64

# ── BRAND SYSTEM ──
BRAND = {
    "crimson": "#FF006E",
    "indigo": "#0A0E27",
    "purple_light": "#F7F4FE",
    "teal": "#0F6E56",
    "teal_light": "#E1F5EE",
    "dark": "#1a1a2e",
    "mid": "#6b7280",
    "light": "#e5e7eb",
    "white": "#ffffff",
    "bg": "#ffffff",
}

def load_logo_base64(path="logo_black_on_white.png"):
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

def generate_quote_html(quote_data):
    """Generate the full HTML for a quote."""
    q = quote_data
    logo_b64 = load_logo_base64()

    # Calculate pricing tiers
    items_html = ""
    subtotal = 0
    for item in q["items"]:
        line_total = item["qty"] * item["unit_price"]
        subtotal += line_total
        price_15 = round(line_total * 0.85, 2)
        price_30 = round(line_total * 0.70, 2)

        desc_detail = f'<div class="item-detail">{item.get("detail", "")}</div>' if item.get("detail") else ""

        items_html += f"""
        <tr>
            <td class="col-desc">
                <div class="item-name">{item.get("code", "")}{', ' if item.get("code") else ''}{item["name"]}</div>
                {desc_detail}
            </td>
            <td class="col-num">{item["qty"]}</td>
            <td class="col-num">£{item["unit_price"]:.2f}</td>
            <td class="col-num">£{line_total:.2f}</td>
            <td class="col-num col-15">£{price_15:.2f}</td>
            <td class="col-num col-30">£{price_30:.2f}</td>
        </tr>"""

    # Totals
    vat_rate = q.get("vat_rate", 0.20)
    vat_applies = q.get("vat_applies", True)

    total_standard = subtotal
    total_15 = round(subtotal * 0.85, 2)
    total_30 = round(subtotal * 0.70, 2)
    saving_15 = round(subtotal - total_15, 2)
    saving_30 = round(subtotal - total_30, 2)

    if vat_applies:
        vat_standard = round(total_standard * vat_rate, 2)
        vat_15 = round(total_15 * vat_rate, 2)
        vat_30 = round(total_30 * vat_rate, 2)
        inc_standard = round(total_standard + vat_standard, 2)
        inc_15 = round(total_15 + vat_15, 2)
        inc_30 = round(total_30 + vat_30, 2)
        vat_label = f"VAT @ {int(vat_rate*100)}%"
    else:
        vat_standard = vat_15 = vat_30 = 0
        inc_standard = total_standard
        inc_15 = total_15
        inc_30 = total_30
        vat_label = ""

    # Quote variant (dry_hire, party, wedding, b2b)
    variant = q.get("variant", "party")

    # Variant-specific messaging
    variant_cta = {
        "dry_hire": "Reply to confirm your kit. We'll schedule delivery.",
        "party": "Reply with your preferred option. We hold the dates as soon as you confirm.",
        "wedding": "Reply with your preferred option. Your date is held as soon as we receive confirmation.",
        "b2b": "Reply to accept or request adjustments. We'll confirm within the hour.",
    }

    cta = variant_cta.get(variant, variant_cta["party"])

    # Notes section
    notes_html = ""
    if q.get("notes"):
        notes_html = f"""
        <div class="notes-block">
            <div class="notes-label">NOTE</div>
            <div class="notes-title">{q['notes'].get('title', '')}</div>
            <div class="notes-body">{q['notes'].get('body', '')}</div>
        </div>"""

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Roboto+Condensed:ital,wght@0,300;0,400;0,700;1,400&family=Space+Mono&display=swap');

@page {{
    size: A4;
    margin: 20mm 18mm 18mm 18mm;
    @bottom-center {{
        content: "";
    }}
}}

* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
    font-family: 'Roboto Condensed', sans-serif;
    font-size: 10pt;
    color: {BRAND["dark"]};
    line-height: 1.4;
    background: {BRAND["bg"]};
}}

/* ── HEADER ── */
.header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 6mm;
    padding-bottom: 4mm;
    border-bottom: 3px solid {BRAND["crimson"]};
}}
.logo img {{
    height: 28mm;
    width: auto;
}}
.org-info {{
    text-align: right;
    font-size: 8pt;
    color: {BRAND["mid"]};
    line-height: 1.5;
}}
.org-info strong {{
    color: {BRAND["indigo"]};
    font-size: 8.5pt;
}}

/* ── TITLE BLOCK ── */
.quote-type {{
    font-family: 'Space Mono', monospace;
    font-size: 7pt;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: {BRAND["mid"]};
    margin-bottom: 1mm;
}}
.quote-title {{
    font-family: 'Anton', sans-serif;
    font-size: 18pt;
    color: {BRAND["indigo"]};
    line-height: 1.1;
    margin-bottom: 2mm;
}}
.quote-subtitle {{
    font-size: 10pt;
    color: {BRAND["mid"]};
    font-style: italic;
    margin-bottom: 5mm;
}}

/* ── META GRID ── */
.meta-grid {{
    display: flex;
    justify-content: space-between;
    margin-bottom: 6mm;
    gap: 4mm;
}}
.meta-block {{
    flex: 1;
}}
.meta-label {{
    font-family: 'Space Mono', monospace;
    font-size: 6.5pt;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: {BRAND["crimson"]};
    margin-bottom: 1mm;
    font-weight: 700;
}}
.meta-value {{
    font-size: 9pt;
    color: {BRAND["indigo"]};
    font-weight: 700;
}}
.meta-detail {{
    font-size: 8pt;
    color: {BRAND["mid"]};
    line-height: 1.4;
}}

/* ── INTRO LETTER ── */
.intro {{
    font-size: 9.5pt;
    color: {BRAND["dark"]};
    line-height: 1.6;
    margin-bottom: 6mm;
    max-width: 85%;
}}

/* ── TABLE ── */
.items-table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 4mm;
    font-size: 8.5pt;
}}
.items-table thead th {{
    background: {BRAND["indigo"]};
    color: white;
    font-family: 'Space Mono', monospace;
    font-size: 6.5pt;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    padding: 3mm 2mm;
    text-align: left;
    font-weight: 400;
}}
.items-table thead th.col-num {{
    text-align: right;
}}
.items-table thead th.col-30 {{
    background: {BRAND["teal"]};
}}
.items-table thead th.col-15 {{
    background: #1a365d;
}}
.items-table .subhead td {{
    font-size: 6.5pt;
    color: {BRAND["mid"]};
    font-style: italic;
    padding: 1.5mm 2mm;
    background: #f9fafb;
    border-bottom: 1px solid {BRAND["light"]};
}}
.items-table .subhead td.col-30 {{
    background: {BRAND["teal_light"]};
}}
.items-table tbody td {{
    padding: 2.5mm 2mm;
    border-bottom: 1px solid #f0f0f0;
    vertical-align: top;
}}
.col-num {{ text-align: right; }}
.col-30 {{ background: rgba(225, 245, 238, 0.3); }}
.item-name {{ font-weight: 700; color: {BRAND["indigo"]}; font-size: 9pt; }}
.item-detail {{ font-size: 8pt; color: {BRAND["mid"]}; margin-top: 1mm; line-height: 1.4; }}

/* ── TOTALS ── */
.totals-row {{
    display: flex;
    justify-content: flex-end;
    margin-bottom: 2mm;
}}
.totals-table {{
    width: 65%;
    border-collapse: collapse;
    font-size: 9pt;
    margin-left: auto;
}}
.totals-table td {{
    padding: 1.5mm 2mm;
}}
.totals-table .label {{ text-align: right; color: {BRAND["mid"]}; }}
.totals-table .amount {{ text-align: right; font-weight: 700; }}
.totals-table .total-row td {{
    border-top: 2px solid {BRAND["crimson"]};
    padding-top: 3mm;
    font-size: 11pt;
    font-weight: 700;
    color: {BRAND["indigo"]};
}}
.totals-table .total-row .col-30 {{
    color: {BRAND["teal"]};
}}

/* ── OPTIONS BLOCK ── */
.options-grid {{
    display: flex;
    gap: 3mm;
    margin: 6mm 0;
}}
.option-card {{
    flex: 1;
    border: 1px solid {BRAND["light"]};
    border-radius: 3mm;
    padding: 4mm;
    text-align: center;
}}
.option-card.best {{
    border: 2px solid {BRAND["teal"]};
    background: {BRAND["teal_light"]};
}}
.option-label {{
    font-family: 'Space Mono', monospace;
    font-size: 6.5pt;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: {BRAND["mid"]};
    margin-bottom: 2mm;
}}
.option-card.best .option-label {{
    color: {BRAND["teal"]};
    font-weight: 700;
}}
.option-price {{
    font-family: 'Anton', sans-serif;
    font-size: 20pt;
    color: {BRAND["indigo"]};
    line-height: 1;
    margin-bottom: 1mm;
}}
.option-card.best .option-price {{
    color: {BRAND["teal"]};
}}
.option-vat {{
    font-size: 7.5pt;
    color: {BRAND["mid"]};
}}
.option-terms {{
    font-size: 7.5pt;
    color: {BRAND["mid"]};
    margin-top: 2mm;
    padding-top: 2mm;
    border-top: 1px solid {BRAND["light"]};
    line-height: 1.4;
}}
.option-card.best .option-terms {{
    border-top-color: {BRAND["teal"]};
}}
.option-saving {{
    font-size: 8pt;
    font-weight: 700;
    color: {BRAND["teal"]};
    margin-top: 1.5mm;
}}

/* ── NOTES ── */
.notes-block {{
    border-left: 3px solid {BRAND["crimson"]};
    padding: 3mm 4mm;
    margin: 5mm 0;
    background: #fef7f0;
}}
.notes-label {{
    font-family: 'Space Mono', monospace;
    font-size: 6.5pt;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: {BRAND["crimson"]};
    font-weight: 700;
    margin-bottom: 1mm;
}}
.notes-title {{
    font-weight: 700;
    font-size: 9.5pt;
    color: {BRAND["indigo"]};
    margin-bottom: 2mm;
}}
.notes-body {{
    font-size: 8.5pt;
    color: {BRAND["dark"]};
    line-height: 1.5;
}}

/* ── FOOTER STRIP ── */
.footer-grid {{
    display: flex;
    gap: 4mm;
    margin-top: 6mm;
    padding-top: 4mm;
    border-top: 1px solid {BRAND["light"]};
}}
.footer-block {{
    flex: 1;
}}
.footer-label {{
    font-family: 'Space Mono', monospace;
    font-size: 6.5pt;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: {BRAND["indigo"]};
    font-weight: 700;
    margin-bottom: 1.5mm;
}}
.footer-value {{
    font-size: 8.5pt;
    color: {BRAND["mid"]};
    line-height: 1.5;
}}
.footer-value strong {{
    color: {BRAND["indigo"]};
}}

/* ── LEGAL FOOTER ── */
.legal {{
    margin-top: 5mm;
    padding-top: 3mm;
    border-top: 2px solid {BRAND["crimson"]};
    font-family: 'Space Mono', monospace;
    font-size: 6pt;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: {BRAND["mid"]};
    text-align: center;
    line-height: 1.8;
}}
</style>
</head>
<body>

<!-- HEADER -->
<div class="header">
    <div class="logo">
        <img src="data:image/png;base64,{logo_b64}" alt="RIGS &amp; GIGS">
    </div>
    <div class="org-info">
        <strong>RIGS &amp; GIGS AV HIRE LTD</strong><br>
        The Sound House<br>
        165 Saltram Crescent, Maida Hill<br>
        London W9 3JU
    </div>
</div>

<!-- TITLE -->
<div class="quote-type">A U D I O · V I S U A L · H I R E · L O N D O N</div>
<div class="quote-title">{q["title"]}</div>
<div class="quote-subtitle">{q.get("subtitle", "")}</div>

<!-- META GRID -->
<div class="meta-grid">
    <div class="meta-block">
        <div class="meta-label">Quote details</div>
        <div class="meta-value">{q["quote_number"]}</div>
        <div class="meta-detail">Issued · {q["date"]}</div>
        <div class="meta-detail">Expires · {q["expiry"]}</div>
    </div>
    <div class="meta-block">
        <div class="meta-label">Event</div>
        <div class="meta-value">{q["event"]["name"]}</div>
        <div class="meta-detail">Date · {q["event"].get("date", "TBC")}</div>
        <div class="meta-detail">{q["event"].get("venue", "")}</div>
    </div>
    <div class="meta-block">
        <div class="meta-label">Prepared for</div>
        <div class="meta-value">{q["client"]["name"]}</div>
        <div class="meta-detail">{q["client"].get("company", "")}</div>
        <div class="meta-detail">{q["client"].get("email", "")}</div>
        <div class="meta-detail">{q["client"].get("phone", "")}</div>
    </div>
    <div class="meta-block">
        <div class="meta-label">Prepared by</div>
        <div class="meta-value">Rigs &amp; Gigs</div>
        <div class="meta-detail">hire@rigsandgigs.com</div>
        <div class="meta-detail">0800 002 9605</div>
        <div class="meta-detail">rigsandgigs.com</div>
    </div>
</div>

<!-- INTRO -->
{'<div class="intro">' + q.get("intro", "") + '</div>' if q.get("intro") else ""}

<!-- LINE ITEMS TABLE -->
<table class="items-table">
<thead>
    <tr>
        <th class="col-desc">Description</th>
        <th class="col-num">Qty</th>
        <th class="col-num">Unit</th>
        <th class="col-num">Standard</th>
        <th class="col-num col-15">15% Off</th>
        <th class="col-num col-30">30% Off</th>
    </tr>
    <tr class="subhead">
        <td colspan="3"></td>
        <td class="col-num">50% deposit due</td>
        <td class="col-num">Full pay by Fri / 7 days</td>
        <td class="col-num col-30">Full pay within 2 days</td>
    </tr>
</thead>
<tbody>
    {items_html}
</tbody>
</table>

<!-- TOTALS -->
<table class="totals-table">
    <tr>
        <td class="label">Subtotal (ex VAT)</td>
        <td class="amount">£{total_standard:.2f}</td>
        <td class="amount col-15">£{total_15:.2f}</td>
        <td class="amount col-30">£{total_30:.2f}</td>
    </tr>
    {"<tr><td class='label'>" + vat_label + "</td><td class='amount'>£" + f"{vat_standard:.2f}" + "</td><td class='amount'>£" + f"{vat_15:.2f}" + "</td><td class='amount col-30'>£" + f"{vat_30:.2f}" + "</td></tr>" if vat_applies else ""}
    <tr class="total-row">
        <td class="label">TOTAL {'inc VAT' if vat_applies else ''}</td>
        <td class="amount">£{inc_standard:.2f}</td>
        <td class="amount">£{inc_15:.2f}</td>
        <td class="amount col-30">£{inc_30:.2f}</td>
    </tr>
</table>

<!-- OPTIONS CARDS -->
<div class="options-grid">
    <div class="option-card">
        <div class="option-label">Standard</div>
        <div class="option-price">£{inc_standard:,.2f}</div>
        <div class="option-vat">{'inc. VAT (20%)' if vat_applies else 'No VAT'}</div>
        <div class="option-terms">50% deposit on booking<br>Balance 7 days before event</div>
    </div>
    <div class="option-card">
        <div class="option-label">15% Off</div>
        <div class="option-price">£{inc_15:,.2f}</div>
        <div class="option-vat">{'inc. VAT (20%)' if vat_applies else 'No VAT'}</div>
        <div class="option-terms">Full payment by Friday<br>Or within 7 days of quote</div>
        <div class="option-saving">You save £{round(inc_standard - inc_15, 2):,.2f}</div>
    </div>
    <div class="option-card best">
        <div class="option-label">30% Off · Best Value</div>
        <div class="option-price">£{inc_30:,.2f}</div>
        <div class="option-vat">{'inc. VAT (20%)' if vat_applies else 'No VAT'}</div>
        <div class="option-terms">Full payment within 2 days</div>
        <div class="option-saving">You save £{round(inc_standard - inc_30, 2):,.2f}</div>
    </div>
</div>

{notes_html}

<!-- FOOTER STRIP -->
<div class="footer-grid">
    <div class="footer-block">
        <div class="footer-label">Next step</div>
        <div class="footer-value"><strong>Reply with your preferred option.</strong> {cta}</div>
    </div>
    <div class="footer-block">
        <div class="footer-label">Payment terms</div>
        <div class="footer-value">50% deposit to confirm. Balance due 7 days before event. BACS preferred.</div>
    </div>
    <div class="footer-block">
        <div class="footer-label">Talk to a human</div>
        <div class="footer-value"><strong>0800 002 9605</strong><br>hire@rigsandgigs.com</div>
    </div>
</div>

<!-- LEGAL -->
<div class="legal">
    RIGS &amp; GIGS AV HIRE LTD · EST. 2012 · CO 16177208 · VAT 152 8941 23 · RIGSANDGIGS.COM
</div>

</body>
</html>"""

    return html


def generate_pdf(quote_data, output_path):
    """Generate a branded PDF quote."""
    html_content = generate_quote_html(quote_data)

    # Save HTML for debugging
    html_path = output_path.replace(".pdf", ".html")
    with open(html_path, "w") as f:
        f.write(html_content)

    # Generate PDF
    HTML(string=html_content).write_pdf(output_path)
    print(f"Quote PDF generated: {output_path}")
    return output_path


# ── TEST: Generate a sample quote ──
if __name__ == "__main__":
    sample_quote = {
        "variant": "b2b",
        "quote_number": "QU-2026-0054",
        "title": "Summer Party · 20 Old Bailey · 25 June",
        "subtitle": "DJ Gracie, three hours.",
        "date": "28 May 2026",
        "expiry": "4 June 2026",
        "vat_applies": True,
        "vat_rate": 0.20,
        "client": {
            "name": "Chloe Aylmer",
            "company": "Barings · Capital Markets, SRM",
            "email": "Chloe.Aylmer@barings.com",
            "phone": "+44 (0)7815 640 869",
        },
        "event": {
            "name": "Summer Party · Pride Drinks",
            "date": "Thu 25 June 2026, 17:00–20:00",
            "venue": "Barings, 20 Old Bailey, London EC4M 7BF",
        },
        "intro": "Hi Chloe — lovely to meet you. Quote below for the Summer Party / Pride Month Drinks on Thursday 25 June. I've matched the format Barings has had with us before — RCF active tops on stands for DJ Gracie's set, plus our sound tech onsite for setup, the duration of the DJ slot, and derig.",
        "items": [
            {
                "code": "AUD-109",
                "name": "RCF ART 732-A · Active 12″ Speaker",
                "detail": "2,100W active tops. Plenty of headroom for a DJ set on the trading floor.",
                "qty": 2,
                "unit_price": 70.00,
            },
            {
                "code": "STD-003",
                "name": "K&M Speaker Stand · Tripod",
                "detail": "Heavy-duty tripod stands with safety pin.",
                "qty": 2,
                "unit_price": 10.00,
            },
            {
                "code": "SVC-001",
                "name": "Delivery, Load-In & Setup",
                "detail": "1× Sound Tech. Setup ready ahead of doors and patch DJ in.",
                "qty": 3,
                "unit_price": 60.00,
            },
            {
                "code": "SVC-002",
                "name": "Collect, Breakdown & Load-Out",
                "detail": "1× Sound Tech. Strike and pack-down after the set.",
                "qty": 2,
                "unit_price": 60.00,
            },
        ],
        "notes": {
            "title": "About the standing Barings rate.",
            "body": "15% off standard hire rates applied as Barings' standing client rate, same as your previous quote (QU-02401192). The 30% option is available for immediate full payment.",
        },
    }

    generate_pdf(sample_quote, "sample_quote_v1.pdf")
