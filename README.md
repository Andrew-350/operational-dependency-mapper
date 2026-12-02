# Operational Dependency Mapper

This two-filing pilot maps disclosed customer and manufacturing dependencies in NVIDIA’s and AMD’s FY2025 10-Ks. Start with the [one-page case study](CASE_STUDY.md) or the [comparison graphic](visuals/dependency-comparison.png).

## Reproduce the comparison

Run from the repository root with Python 3.10 or later. On a fresh clone the first script downloads the two issuer copies in the [filing manifest](data/filings.csv). Replace the sample contact details with your own. With a populated cache, run `python dependencies.py` for offline extraction.

```powershell
python -m pip install pypdf==6.21.4
python dependencies.py --user-agent "Your Name name@example.com"
python validate.py
```

The baseline writes keyword candidates. The validation script rebuilds the [13-row comparison](data/reviewed/comparison.csv) by checking local file and passage hashes, source spans, sections, fiscal dates, values, and measurement definitions against the selected evidence. See the [audit](AUDIT.md) for exclusions, table reconciliation and coverage limits. To regenerate the PNG on Windows, install `Pillow==13.0.0` and run `python render_visual.py`. On other systems, pass `--font-dir` pointing to a directory with locally available Georgia and regular and bold Segoe UI font files.

## Source access and redistribution

The input files are [NVIDIA’s issuer-hosted annual report](https://s201.q4cdn.com/141608511/files/doc_financials/2025/annual/NVIDIA-2025-Annual-Report.pdf) and [AMD’s issuer-hosted 10-K HTML](https://ir.amd.com/financial-information/sec-filings/content/0000002488-26-000018/amd-20251227.htm). The manifest links the [NVIDIA SEC original](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm) and [AMD SEC original](https://www.sec.gov/Archives/edgar/data/2488/000000248826000018/amd-20251227.htm). The [retrieval handoff](EXECUTION_PLAN.md) gives exact cache paths, expected file hashes, and manual download instructions.

This repository distributes the project code, original graphic, factual data and source locators. Issuer filings, cached receipts, generated candidate passages and verbatim excerpts are kept out of version control. Filing content remains subject to the rights of its respective holders.

The two fiscal years end on different dates. The 13 examples are a curated comparison, and neither the volume of matches nor the comparison rows estimate total disclosure coverage or rank issuer risk.
