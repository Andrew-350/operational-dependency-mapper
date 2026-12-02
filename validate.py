"""Verify the fixed sample and build comparison and scoped candidate CSVs."""

import csv
import hashlib
import json
import re

from pypdf import PdfReader

from dependencies import DATA, KEYWORDS, FilingText


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def index_text(parts):
    offsets = {}
    cursor = 0
    for number, part in parts.items():
        offsets[number] = cursor
        cursor += len(part) + 1
    return offsets, "\n".join(parts.values())


def load_source(filing, reviewed):
    issuer = filing["issuer"]
    path = DATA / "raw" / filing["cik"] / filing["accession"] / filing["local_filename"]
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    receipt = json.loads(path.with_name("receipt.json").read_text(encoding="utf-8"))
    require(digest == receipt["sha256"], f"{issuer}: receipt hash mismatch")
    for row in reviewed:
        require(digest == row["source_file_sha256"], f"{issuer}: reviewed hash mismatch")
        for field in ("fiscal_year", "period_end", "accession"):
            require(row[field] == filing[field], f"{issuer}: mismatched {field}")
        require(row["filing_url"] == filing["primary_url"], f"{issuer}: mismatched SEC URL")

    if issuer == "NVIDIA":
        pdf = PdfReader(path)
        first, last = (int(filing[key]) for key in ("source_page_start", "source_page_end"))
        pages = {i: pdf.pages[i - 1].extract_text() for i in range(first, last + 1)}
        parts = {i: " ".join(page.split()) for i, page in pages.items()}
        require(all(value in parts[93] for value in (
            "FORM 10-K", "NVIDIA CORPORATION", "January 26, 2025"
        )), "NVIDIA: cover mismatch")
        headings = [(96, "Item 1. Business"), (105, "Item 1A. Risk Factors"),
                    (124, "Item 1B. Unresolved Staff Comments"),
                    (164, "Note 12 - Commitments and Contingencies"),
                    (167, "Note 13 - Income Taxes")]
        for i, heading in headings:
            require(heading in pages[i].splitlines(), f"NVIDIA: missing heading {heading}")
    else:
        parser = FilingText()
        parser.feed(content.decode("utf-8-sig"))
        parser.close()
        parts = dict(enumerate(parser.paragraphs(), start=1))
        require("10-K" in parts[4] and "December 27, 2025" in parts[29]
                and parts[35] == "ADVANCED MICRO DEVICES, INC."
                and filing["accession"] in filing["source_url"],
                "AMD: cover or source accession mismatch")
        headings = [(161, "ITEM 1. BUSINESS"), (341, "ITEM 1A. RISK FACTORS"),
                    (589, "ITEM 1B."), (964, "ITEM 8."),
                    (1821, "NOTE 4"), (2042, "NOTE 5"),
                    (2264, "NOTE 7"), (2270, "NOTE 8"),
                    (2731, "NOTE 11"), (2738, "NOTE 12"),
                    (2797, "NOTE 13"), (3601, "ITEM 9.")]
        for i, heading in headings:
            require(parts[i].startswith(heading), f"AMD: missing heading {heading}")
    offsets, text = index_text(parts)
    if issuer == "NVIDIA":
        boundaries = [offsets[i] + parts[i].index(heading) for i, heading in headings]
        a, b, c, d, e = boundaries
        scopes = {"Item 1": (a, b), "Item 1A": (b, c), "Note 12": (d, e)}
    else:
        scopes = {
            section: (offsets[first], offsets[last])
            for section, first, last in [
                ("Item 1", 161, 341), ("Item 1A", 341, 589),
                ("Note 4", 1821, 2042), ("Note 7", 2264, 2270),
                ("Note 11", 2731, 2738), ("Note 12", 2738, 2797),
            ]
        }
    return digest, parts, offsets, text, scopes


def check_commitment(row, quote):
    if row["issuer"] == "AMD":
        cells = re.search(
            r"Fiscal Year 2026 2027 2028 2029 2030 2031 and thereafter Total "
            r"\(In millions\) Unconditional commitments (.+)", quote
        ).group(1)
        values = re.findall(r"\$ ([\d,]+|—)", cells)
    else:
        cells = re.search(
            r"\(In millions\) Fiscal Year: 2026 \$ ([\d,]+) 2027 ([\d,]+) "
            r"2028 ([\d,]+) 2029 ([\d,]+) 2030 ([\d,]+) 2031 and thereafter "
            r"([\d,]+) Total \$ ([\d,]+)", quote
        )
        values = cells.groups()
    numbers = [0 if value == "—" else int(value.replace(",", "")) for value in values]
    require(len(numbers) == 7 and sum(numbers[:-1]) == numbers[-1] == int(row["amount"]),
            f"{row['issuer']}: maturity sum or total mismatch")


def check_measure(row, parts, quote):
    """Tie each interpretation to the relevant value and denominator in context."""
    issuer, topic = row["issuer"], row["topic"]
    amount = row["amount"]
    if topic == "Direct customer revenue":
        match = re.search(r"Customers A, B and C represented (\d+)%, (\d+)% and (\d+)% "
                          r"of total revenue, respectively, for fiscal year 2025", quote)
        label = row["counterparty_text"].split()[-1]
        expected = ("anonymous", "sales", "percent", "total revenue", "FY2025")
        require(label in {"A", "B", "C"} and match and amount == match["ABC".index(label) + 1],
                f"NVIDIA: direct customer {label} mapping")
        table = parts[172].split("The following table summarizes revenue", maxsplit=1)[0]
        require(f"Direct Customer {label} {amount} %" in table
                and "Year Ended Jan 26, 2025 Jan 28, 2024" in table,
                f"NVIDIA: direct customer {label} financial-statement table cross-check")
    elif topic == "ATMP joint-venture purchases":
        match = re.search(r"purchases from the ATMP JV were \$([\d.]+) billion and "
                          r"\$[\d.]+ billion in 2025 and 2024, respectively", quote)
        require(match and match[1] == amount and "two joint ventures" in parts[2266]
                and "Tongfu Microelectronics" in parts[2266], "AMD: ATMP Note 7 linkage")
        expected = ("named", "purchases", "USD billion", "purchases from the ATMP JV", "FY2025")
    elif topic == "Customer revenue threshold":
        require(f"No customer accounted for at least {amount}% of the Company’s "
                "consolidated net revenue in fiscal years 2025" in quote, "AMD: threshold")
        expected = ("aggregate", "sales", "percent",
                    "consolidated net revenue threshold not met", "FY2025")
    elif topic == "Customer receivables":
        require(f"One customer accounted for approximately {amount}%" in quote
                and "total consolidated accounts receivable balance as of December 27, 2025"
                in quote, "AMD: receivables")
        expected = ("anonymous", "receivables", "percent approximate",
                    "total consolidated accounts receivable balance", "2025-12-27")
    elif topic.startswith("Future "):
        check_commitment(row, quote)
        require(row["period_end"] in {"2025-01-26", "2025-12-27"},
                f"{issuer}: unknown commitment date")
        as_of = {"NVIDIA": "January 26, 2025", "AMD": "December 27, 2025"}[issuer]
        require(f"as of {as_of}" in quote, f"{issuer}: commitment date")
        expected = ("aggregate", "purchases", "USD million",
                    "total " + topic.lower(), row["period_end"])
    else:
        role = {
            ("NVIDIA", "Wafer fabrication"): "produce our semiconductor wafers",
            ("NVIDIA", "Memory supply"): "We purchase memory from",
            ("NVIDIA", "Assembly testing and packaging"): "perform assembly, testing and packaging",
            ("AMD", "Wafer fabrication"): "with respect to wafer purchases",
            ("AMD", "Assembly testing and packaging"): "provide ATMP services for our products",
        }
        require(role[(issuer, topic)] in quote, f"{issuer}: missing role for {topic}")
        names = row["normalized_counterparty"].split(" | ")
        for name in names:
            token = {"GlobalFoundries": "GLOBALFOUNDRIES",
                     "Tongfu-affiliated ATMP JVs": "Tongfu"}.get(name, name)
            require(token.lower() in quote.lower(), f"{issuer}: missing name {name}")
        require(not amount, f"{issuer}: unexpected value for {topic}")
        expected = ("named", "purchases", "", "", "FY2025")
    fields = ("named_status", "direction", "unit", "denominator", "period")
    require(tuple(row[key] for key in fields) == expected, f"{issuer}: metric fields for {topic}")
    if row["named_status"] != "named":
        require(not row["normalized_counterparty"], f"{issuer}: inferred identity for {topic}")


def main():
    reviewed = read_csv(DATA / "reviewed" / "dependencies.csv")
    candidates = read_csv(DATA / "interim" / "candidates.csv")
    exclusions = read_csv(DATA / "reviewed" / "negative_candidates.csv")
    by_id = {(row["issuer"], row["paragraph_id"]): row for row in candidates}
    for row in exclusions:
        require((row["issuer"], row["candidate_id"]) in by_id, f"Missing exclusion: {row}")
    require(len(reviewed) == 13, "Expected the 13 fixed comparison rows")
    require(len({(r["issuer"], r["topic"], r["counterparty_text"]) for r in reviewed}) == 13,
            "Duplicate comparison relationship")
    checked, scoped = [], []
    for filing in read_csv(DATA / "filings.csv"):
        issuer = filing["issuer"]
        source_rows = [row for row in reviewed if row["issuer"] == issuer]
        digest, parts, offsets, text, scopes = load_source(filing, source_rows)
        for row in source_rows:
            key = row["paragraph_id"]
            candidate = by_id.get((issuer, key))
            if candidate:
                start, end = (int(candidate[k]) for k in ("char_start", "char_end"))
                require(candidate["file_sha256"] == digest and
                        text[start:end] == candidate["evidence_quote"],
                        f"{issuer} {key}: stale candidate")
            else:
                require((issuer, key) == ("AMD", "2740-2765"), f"Missing candidate: {key}")
                start, end = offsets[2740], offsets[2765] + len(parts[2765])
            exact_start, exact_end = (int(row[k]) for k in ("char_start", "char_end"))
            require(start <= exact_start < exact_end <= end, f"{issuer} {key}: invalid evidence span")
            quote = text[exact_start:exact_end].replace("\n", " ")
            require(hashlib.sha256(quote.encode("utf-8")).hexdigest() == row["evidence_sha256"],
                    f"{issuer} {key}: evidence hash mismatch")
            lower, upper = scopes[row["section"]]
            require(lower <= exact_start < exact_end <= upper, f"{issuer} {key}: wrong section")
            check_measure(row, parts, quote)
            checked.append(row)
        for row in candidates:
            if row["issuer"] != issuer:
                continue
            start, end = (int(row[k]) for k in ("char_start", "char_end"))
            for section, (lower, upper) in scopes.items():
                if start < upper and end > lower and KEYWORDS.search(
                    text[max(start, lower):min(end, upper)]
                ):
                    scoped.append(dict(row, audited_section=section))
        print(f"{issuer}: verified {len(source_rows)} comparison rows and source boundaries")
    require(len(checked) == len(reviewed), "Unmatched reviewed issuer")
    write_csv(DATA / "reviewed" / "comparison.csv", checked)
    write_csv(DATA / "interim" / "scoped_candidates.csv", scoped)
    print(f"Verified {len(exclusions)} exclusion locators. Wrote {len(scoped)} scoped hits.")


if __name__ == "__main__":
    main()
