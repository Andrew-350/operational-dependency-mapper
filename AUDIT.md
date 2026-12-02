# Fixed-sample extraction audit

**Ready within reviewed scope.** The [comparison CSV](data/reviewed/comparison.csv) covers 13 evidence rows, with seven for NVIDIA and six for AMD. It is a fixed set of selected disclosures. Row counts include grouped partner examples and individual customer labels, so they do not measure issuer dependency counts.

## Source and checks

- The [filing manifest](data/filings.csv) links the issuer-hosted inputs and original SEC accessions. The validation pass checked local source hashes against the receipts and frozen evidence rows, matched issuer and fiscal period to the cover, and located [Item 1, Item 1A, and the relevant notes](data/reviewed/section_boundaries.csv). NVIDIA locators use physical PDF pages. AMD locators use one-based paragraphs from HTML normalization.
- All selected passages reopened inside their verified sections. The CSV retains exact, zero-based, end-exclusive spans and SHA-256 checksums for the normalized evidence. PDF pages or HTML paragraphs are joined with a single newline. For AMD’s Note 12, the enclosing range is paragraphs 2740–2765, with the table at 2741–2765. Its exact span is `[316210, 316442)`. Read that slice with line breaks replaced by spaces to recover the passage from a local copy. The paragraph range remains useful independently of offsets.
- NVIDIA’s FY2025 direct-customer shares agree across Item 1A and the financial-statement table on physical PDF p.172. AMD’s 10% is a disclosure threshold. Its approximately 11% is a share of consolidated accounts receivable at December 27, 2025. The $2.0 billion is FY2025 purchasing from the two joint ventures collectively, with their identity confirmed in adjacent Note 7 text.
- The NVIDIA maturity buckets sum to `35,727 + 3,666 + 2,992 + 2,054 + 422 + 218 = 45,079` million dollars. AMD’s buckets sum to `8,498 + 1,099 + 1,216 + 1,197 + 156 + 0 = 12,166` million dollars, interpreting the schedule’s dash as zero. Both are as-of-year-end totals without vendor allocations. Anonymous customer rows carry the source’s labels and no normalized name.

## Retrieval errors and coverage

The broad keyword run returned 105 NVIDIA and 182 AMD candidates. The section-bounded pass retained 64 NVIDIA and 149 AMD candidate windows or paragraphs, which serve as a review queue. The [exclusion log](data/reviewed/negative_candidates.csv) retains ten sampled negatives across both filings, including competition, a table of contents, and general narrative. The [coverage notes](data/reviewed/coverage_notes.csv) document the recovered split-cell table and separately identified disclosures outside the fixed comparison. A window may contain context across a section boundary. The exact evidence spans in the comparison were checked to fall entirely within their labeled sections.

The 13-row audit and ten sampled exclusions do not establish recall or precision for the full queue. Exact SEC-origin source bytes remain unavailable locally after the earlier HTTP 403. NVIDIA’s original filing identity was checked against EDGAR, and the issuer PDF was used for text and page locators. AMD’s issuer HTML contains the pinned accession in its URL.

## Rerun

From the project folder with the verified files already in the cache:

```powershell
python -m pip install pypdf==6.21.4
python dependencies.py
python validate.py
```

If starting without the cache, use `python dependencies.py --user-agent "Your Name name@example.com"` for the extraction step. See the [execution plan](EXECUTION_PLAN.md) for the cache paths and approved fallback retrieval. The validation command rebuilds `data/interim/scoped_candidates.csv` and `data/reviewed/comparison.csv` from the retained [curation input](data/reviewed/dependencies.csv), filing bytes and candidate run. A source hash change requires renewed source review before reusing the curated evidence.
