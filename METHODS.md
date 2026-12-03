# Methods and provenance

## Sources

The fixed sample uses NVIDIA's FY2025 10-K for the year ended January 26, 2025 and AMD's FY2025 10-K for the year ended December 27, 2025. [`data/filings.csv`](data/filings.csv) pins each issuer, CIK, accession, period, SEC original, issuer-hosted copy, and local input path.

The working inputs were NVIDIA's issuer-hosted annual-report PDF and AMD's issuer-hosted 10-K HTML. Their locally verified SHA-256 hashes were:

- NVIDIA: `757b344ab62ba282f6e44e0702e8ce5f190d88fb23b5e0a2beaf4cb277a395cc`
- AMD: `00659a559babfc69d0e7d2beba4708a4e3384d28ed99743da6e994fb49ab4e84`

Issuer, form, period, and accession were checked against the filing covers and SEC filing indexes. Byte-level equivalence to the SEC-hosted originals was not established because direct SEC retrieval returned HTTP 403 in the original environment.

## Workflow

1. `dependencies.py` downloads or reuses the pinned inputs, normalizes their text, and produces a broad keyword candidate set.
2. Candidate passages are limited to the relevant Item 1, Item 1A, and financial-statement note boundaries.
3. Reviewed records in [`data/reviewed/dependencies.csv`](data/reviewed/dependencies.csv) preserve issuer, relationship, period, value, source location, exact span, evidence checksum, and filing URL.
4. `validate.py` checks source hashes, section boundaries, spans, dates, measurement definitions, and table arithmetic, then rebuilds [`data/reviewed/comparison.csv`](data/reviewed/comparison.csv).

The initial run found 105 NVIDIA and 182 AMD candidates. Section bounding retained 64 NVIDIA windows and 149 AMD paragraphs for review. The published comparison is a deliberately selected 13-row evidence set, not the full candidate queue.

## Validation notes

- NVIDIA's three direct-customer percentages agree between Item 1A and the financial statements.
- AMD's 10% figure is a reporting threshold; its approximately 11% figure is a share of year-end receivables, not sales.
- AMD's $2.0 billion represents purchases during FY2025 from two ventures collectively.
- NVIDIA's maturity buckets sum to $45.079 billion; AMD's sum to $12.166 billion. Both are year-end totals without vendor allocation, but their scopes differ.
- Exact evidence passages were reopened inside verified sections. The project records zero-based, end-exclusive normalized-text spans and SHA-256 checksums.
- Ten sampled exclusions cover competition language, table-of-contents matches, and general narrative. This check does not establish full-queue precision or recall.

## Limits

The comparison reflects two issuers, different fiscal year-ends, and one curated review. Grouped partner examples and customer labels should not be interpreted as counts of total dependencies. Filing text and cached source documents are excluded from version control; source content remains subject to its respective holder's rights.
