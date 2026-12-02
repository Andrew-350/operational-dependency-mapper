"""Retrieve candidate passages from the two fixed FY2025 10-K sources.

The SEC URLs remain the citation targets.  When SEC delivery is unavailable, the
manifest can point to an issuer-hosted copy of the same filing; the cache receipt
records both URLs, the accession, and the downloaded file hash.
"""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
BLOCKS = {"div", "p", "br", "li", "h1", "h2", "h3", "h4", "table", "tr", "td", "th", "hr"}
HIDDEN = {"script", "style", "ix:header", "ix:hidden"}
KEYWORDS = re.compile(
    r"\b(?:customers?|suppliers?|foundr(?:y|ies)|fabricat\w*|manufactur\w*|"
    r"assembl\w*|packag\w*|purchases?|purchase\s+(?:obligations?|commitments?)|"
    r"concentrations?|receivables|TSMC|Samsung|SK Hynix|Micron|Hon Hai|Wistron|"
    r"Fabrinet|GLOBALFOUNDRIES|UMC|Tongfu|SPIL|KYEC)\b", re.I
)
VALUES = re.compile(r"\$\s*\d[\d,.]*(?:\s+(?:million|billion))?|\b\d+(?:\.\d+)?\s*%", re.I)
ITEM = re.compile(
    r"^item\s+(1A|1B|1C|1|2|3|4|5|6|7A|7|8|9A|9B|9C|9)\.?\s+"
    r"(?:business|risk factors|unresolved staff comments|cybersecurity|properties|"
    r"legal proceedings|mine safety|market for|reserved|selected financial data|"
    r"management|quantitative|financial statements|changes in|controls and procedures|"
    r"other information|disclosure regarding)\b", re.I
)
NOTE = re.compile(r"^note\s+(\d+)\s*[-–—.]", re.I)


class FilingText(HTMLParser):
    """Keep text in document order and preserve inline tag boundaries."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = []

    def handle_starttag(self, tag, attrs):
        if tag in HIDDEN:
            self.hidden.append(tag)
        elif not self.hidden and tag in BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
        elif tag in BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(re.sub(r"\s+", " ", data))

    def paragraphs(self):
        lines = "".join(self.parts).splitlines()
        return [" ".join(line.split()) for line in lines if line.strip()]


def cache_filing(filing, user_agent):
    folder = DATA / "raw" / filing["cik"] / filing["accession"]
    source_format = filing.get("source_format", "html").lower()
    document = folder / filing.get("local_filename", f"filing.{source_format}")
    source_url = filing.get("source_url") or filing["primary_url"]
    if not document.exists():
        if not user_agent:
            raise ValueError("Supply --user-agent with your name and contact email for source access.")
        request = Request(source_url, headers={"User-Agent": user_agent})
        with urlopen(request, timeout=30) as response:
            content = response.read()
        if source_format == "pdf" and not content.startswith(b"%PDF"):
            raise ValueError("The source response did not look like a PDF filing.")
        if source_format == "html" and b"<html" not in content[:4096].lower():
            raise ValueError("The source response did not look like an HTML filing.")
        folder.mkdir(parents=True, exist_ok=True)
        document.write_bytes(content)
    content = document.read_bytes()
    receipt = {
        "issuer": filing["issuer"],
        "cik": filing["cik"],
        "accession": filing["accession"],
        "form": "10-K",
        "fiscal_year": filing["fiscal_year"],
        "period_end": filing["period_end"],
        "accepted_et": filing["accepted_et"],
        "primary_sec_url": filing["primary_url"],
        "source_url": source_url,
        "source_provenance": filing.get("source_provenance", "SEC primary filing"),
        "source_format": source_format,
        "local_filename": document.name,
        "source_page_start": filing.get("source_page_start", ""),
        "source_page_end": filing.get("source_page_end", ""),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(content).hexdigest(),
    }
    receipt_path = folder / "receipt.json"
    if receipt_path.exists():
        prior = json.loads(receipt_path.read_text(encoding="utf-8"))
        if prior.get("sha256") != receipt["sha256"]:
            raise ValueError(f"Cached filing hash differs from its receipt: {document}")
        receipt["retrieved_at"] = prior.get("retrieved_at", receipt["retrieved_at"])
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return document, content


def _pdf_candidate_rows(filing, content, document_hash):
    """Yield compact keyword windows with physical PDF page locators."""

    reader = PdfReader(DATA / "raw" / filing["cik"] / filing["accession"] / filing["local_filename"])
    offset = 0
    page_start_limit = int(filing.get("source_page_start") or 1)
    page_end_limit = int(filing.get("source_page_end") or len(reader.pages))
    for page_number, page in enumerate(reader.pages, start=1):
        if page_number < page_start_limit or page_number > page_end_limit:
            continue
        page_text = " ".join((page.extract_text() or "").split())
        page_start = offset
        offset += len(page_text) + 1
        matches = list(KEYWORDS.finditer(page_text))
        if not matches:
            continue
        # Merge overlapping 900-character windows so each candidate remains readable.
        windows = []
        for match in matches:
            start = max(0, match.start() - 350)
            end = min(len(page_text), match.end() + 550)
            if windows and start <= windows[-1][1]:
                windows[-1] = (windows[-1][0], max(windows[-1][1], end))
            else:
                windows.append((start, end))
        for window_number, (start, end) in enumerate(windows, start=1):
            quote = page_text[start:end]
            terms = sorted({term.lower() for term in KEYWORDS.findall(quote)})
            yield {
                "issuer": filing["issuer"], "accession": filing["accession"],
                "filing_url": filing["primary_url"], "item": "", "note": "",
                "paragraph_id": f"pdf-{page_number}-{window_number}",
                "page_number": page_number,
                "char_start": page_start + start, "char_end": page_start + end,
                "file_sha256": document_hash, "keywords": " | ".join(terms),
                "value_mentions": " | ".join(VALUES.findall(quote)),
                "evidence_quote": quote, "review_status": "unreviewed",
            }


def candidate_rows(filing, content):
    document_hash = hashlib.sha256(content).hexdigest()
    if filing.get("source_format", "html").lower() == "pdf":
        yield from _pdf_candidate_rows(filing, content, document_hash)
        return
    parser = FilingText()
    parser.feed(content.decode("utf-8-sig", errors="replace"))
    parser.close()
    item = note = ""
    offset = 0
    for number, paragraph in enumerate(parser.paragraphs(), start=1):
        start, offset = offset, offset + len(paragraph) + 1
        heading = ITEM.match(paragraph)
        note_heading = NOTE.match(paragraph)
        if heading and len(paragraph) < 140:
            item, note = heading[1].upper(), ""
        elif note_heading and item == "8" and len(paragraph) < 140:
            note = note_heading[1]
        matches = sorted({term.lower() for term in KEYWORDS.findall(paragraph)})
        if matches and len(paragraph) >= 35 and (item in {"1", "1A"} or item == "8" and note):
            yield {
                "issuer": filing["issuer"], "accession": filing["accession"],
                "filing_url": filing["primary_url"], "item": item, "note": note,
                "paragraph_id": number, "char_start": start, "char_end": offset - 1,
                "page_number": "",
                "file_sha256": document_hash, "keywords": " | ".join(matches),
                "value_mentions": " | ".join(VALUES.findall(paragraph)),
                "evidence_quote": paragraph, "review_status": "unreviewed",
            }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--user-agent", help="SEC request identity, including your contact email")
    args = cli.parse_args()
    with (DATA / "filings.csv").open(newline="", encoding="utf-8") as file:
        filings = list(csv.DictReader(file))
    candidates = []
    for filing in filings:
        try:
            _, content = cache_filing(filing, args.user_agent)
            rows = list(candidate_rows(filing, content))
        except (OSError, ValueError) as exc:
            cli.exit(1, f"{filing['issuer']}: {exc}\n")
        if not rows:
            cli.exit(1, f"{filing['issuer']}: no candidates found. Check the filing headings.\n")
        candidates.extend(rows)
        print(f"{filing['issuer']}: {len(rows)} unreviewed candidates")
    output = DATA / "interim" / "candidates.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(candidates[0]))
        writer.writeheader()
        writer.writerows(candidates)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
