# Operational Dependency Mapper

Annual reports contain the clues an analyst needs to understand supply-chain concentration—but the useful facts are scattered across business descriptions, risk factors, and footnotes. This project turns those disclosures into a compact, source-linked comparison.

![Comparison of NVIDIA and AMD customer concentration, manufacturing partners, and future commitments](visuals/dependency-comparison.png)

## Why this is useful

A company may name a critical manufacturer without saying how much work it performs, or report billions of dollars in commitments without identifying the vendors. Reading either fact alone can create false confidence. The comparison puts names, amounts, dates, and disclosure gaps side by side so an analyst can see what is known—and what still needs diligence.

## What the filings show

- NVIDIA reported three unnamed direct customers representing **12%, 11%, and 11%** of FY2025 revenue. AMD reported that no customer reached 10% of FY2025 net revenue, while one unnamed customer represented about **11% of year-end receivables**.
- Both companies named major manufacturing partners. The filings did not provide partner-level production shares.
- NVIDIA reported **$45.079 billion** of future purchase commitments; AMD reported **$12.166 billion** of future unconditional commitments. These totals cover different obligation mixes and neither filing allocates them by vendor.
- AMD separately disclosed **$2.0 billion** of FY2025 purchases from two Tongfu-affiliated ventures.

The practical follow-up is simple: **which commitments secure capacity that would be difficult to replace?**

## What I built

The Python workflow downloads the pinned filings, extracts candidate passages, narrows them to the relevant sections, and validates a reviewed 13-row comparison. The final records retain filing identities, source locations, exact spans, and checksums so each claim can be traced back to evidence.

The project includes:

- a reviewed comparison in [`data/reviewed/comparison.csv`](data/reviewed/comparison.csv);
- filing identities and source links in [`data/filings.csv`](data/filings.csv);
- reproducible extraction and validation scripts; and
- a presentation-ready summary generated from the reviewed findings.

## Reproduce the analysis

Use Python 3.10 or later. A fresh run downloads NVIDIA's issuer PDF and AMD's issuer HTML; replace the sample contact details with your own.

```powershell
python -m pip install pypdf==6.21.4
python dependencies.py --user-agent "Your Name name@example.com"
python validate.py
```

To regenerate the visual on Windows, install `Pillow==13.0.0` and run `python render_visual.py`. On other systems, pass `--font-dir` with locally available Georgia and Segoe UI font files.

## Scope

This is a curated comparison of 13 disclosures, not an estimate of total dependency risk. NVIDIA's and AMD's fiscal years ended on different dates, and their commitment totals use different definitions. The project identifies better diligence questions; it does not rank the companies or infer undisclosed exposure.

See [METHODS.md](METHODS.md) for source provenance, validation checks, and limitations.
