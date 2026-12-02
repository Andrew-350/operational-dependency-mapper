"""Render the portfolio graphic from the verified comparison CSV."""

import csv
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
INK, MUTED, PAPER, LINE = "#142735", "#40596a", "#f4f2ec", "#d5deda"
TEAL, RUST = "#14635a", "#963e2e"


def render(font_dir):
    with (ROOT / "data/reviewed/comparison.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    issuers = tuple(dict.fromkeys(row["issuer"] for row in rows))

    def find(issuer, topic):
        return next(row for row in rows if row["issuer"] == issuer and row["topic"] == topic)

    def names(issuer, topic):
        return find(issuer, topic)["normalized_counterparty"].replace(" | ", ", ")

    def billions(issuer, topic):
        row = find(issuer, topic)
        value = Decimal(row["amount"])
        return f"${value / 1000:.3f}B" if row["unit"] == "USD million" else f"${value:.1f}B"

    counts = ", ".join(f"{row['amount']}%" for row in rows if row["topic"] == "Direct customer revenue")
    threshold = find("AMD", "Customer revenue threshold")["amount"]
    receivables = find("AMD", "Customer receivables")["amount"]
    nv_total = billions("NVIDIA", "Future purchase commitments")
    amd_total = billions("AMD", "Future unconditional commitments")
    amd_purchases = billions("AMD", "ATMP joint-venture purchases")

    image = Image.new("RGB", (1500, 895), PAPER)
    draw = ImageDraw.Draw(image)

    def place(x, y, text, size=23, color=INK, face="segoeui.ttf"):
        font = ImageFont.truetype(str(font_dir / face), size)
        draw.text((x, y), text, font=font, fill=color, anchor="lt")

    draw.rectangle((0, 0, 1500, 10), fill=TEAL)
    place(70, 48, "OPERATIONAL DEPENDENCY MAPPER  /  FY2025 FILINGS", 20, TEAL, "segoeuib.ttf")
    place(70, 93, "What NVIDIA and AMD disclose", 62, INK, "georgia.ttf")
    place(71, 181, "Customer concentration, manufacturing partners and future commitments", 27, MUTED)

    left, middle, right, end = 70, 316, 890, 1430
    draw.rectangle((left, 237, end, 319), fill=INK)
    place(left + 21, 266, "Disclosure", 22, "#ffffff", "segoeuib.ttf")
    for issuer, x in zip(issuers, (middle, right)):
        period = "Jan 26, 2025" if issuer == "NVIDIA" else "Dec 27, 2025"
        place(x, 251, issuer, 26, "#ffffff", "segoeuib.ttf")
        place(x, 287, f"Fiscal year ended {period}", 19, "#d5e5e6")

    entries = [
        ("Customer\nconcentration", (counts + " of FY2025 revenue", "Three unnamed direct customers"),
         (f"Below {threshold}% of FY2025 net revenue for each customer",
          f"About {receivables}% of year-end receivables from one customer")),
        ("Wafer\nfabrication", (names("NVIDIA", "Wafer fabrication"), "Partner-level share unavailable in Item 1"),
         (names("AMD", "Wafer fabrication"), "Product and process roles disclosed in Item 1")),
        ("Assembly\nand testing", (names("NVIDIA", "Assembly testing and packaging"), "Partners named in Item 1"),
         (f"{amd_purchases} in FY2025 purchases", "Two Tongfu-affiliated ventures, combined")),
        ("Future\ncommitments", (f"{nv_total} in total purchase commitments", "At year-end, with no vendor breakdown"),
         (f"{amd_total} in total unconditional commitments", "At year-end, with no vendor breakdown")),
    ]
    for i, (label, nv, amd) in enumerate(entries):
        top = 319 + i * 95
        draw.rectangle((left, top, end, top + 95), fill="#ffffff" if i % 2 == 0 else "#eaf0ee")
        for n, line in enumerate(label.splitlines()):
            place(left + 21, top + 20 + n * 26, line, 22, INK, "segoeuib.ttf")
        for x, (headline, detail) in zip((middle, right), (nv, amd)):
            place(x, top + 21, headline, 21, TEAL if i < 3 else RUST, "segoeuib.ttf")
            place(x, top + 52, detail, 19, MUTED)
        draw.line((left, top + 95, end, top + 95), fill=LINE)

    place(70, 735, "DILIGENCE QUESTION", 19, RUST, "segoeuib.ttf")
    place(70, 773, "Which commitments secure capacity that would be difficult to replace?", 31, INK, "georgia.ttf")
    place(70, 838, "Sources  NVIDIA 10-K, Items 1 and 1A and Note 12  •  AMD 10-K, Item 1 and Notes 4, 7, 11 and 12", 19, MUTED)
    (ROOT / "visuals").mkdir(exist_ok=True)
    image.save(ROOT / "visuals/dependency-comparison.png")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-dir", type=Path, default=Path("C:/Windows/Fonts"),
                        help="Directory with Georgia and regular and bold Segoe UI fonts")
    render(parser.parse_args().font_dir)
