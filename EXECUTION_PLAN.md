# NVIDIA and AMD dependency mapper

**Business question.** Which customer and manufacturing dependencies can an analyst identify or measure from the two FY2025 10-Ks, and where would another hour of diligence help? NVIDIA’s fiscal year ended January 26, 2025. AMD’s ended December 27, 2025. Treat the filings as two company-labeled fiscal years with different end dates.

## Verified inputs

| Issuer and pinned filing | Cached input | Identity check |
|---|---|---|
| NVIDIA, CIK 0001045810, accession 0001045810-25-000023 | `data/raw/0001045810/0001045810-25-000023/filing.pdf` (49,970,589 bytes) | The issuer PDF cover on physical p.93 identifies NVIDIA Corporation, Form 10-K, and January 26, 2025. Its filing signature date matches the February 26, 2025 SEC index. [SEC index](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/0001045810-25-000023-index.htm) · [Issuer download](https://s201.q4cdn.com/141608511/files/doc_financials/2025/annual/NVIDIA-2025-Annual-Report.pdf) |
| AMD, CIK 0000002488, accession 0000002488-26-000018 | `data/raw/0000002488/0000002488-26-000018/filing.html` (2,167,547 bytes) | The issuer URL embeds the accession and the cover identifies Advanced Micro Devices, Inc., Form 10-K, and December 27, 2025. The SEC index lists the original filing. [SEC index](https://www.sec.gov/Archives/edgar/data/2488/000000248826000018/0000002488-26-000018-index.htm) · [Issuer download](https://ir.amd.com/financial-information/sec-filings/content/0000002488-26-000018/amd-20251227.htm) |

Local SHA-256 matched each adjacent `receipt.json`: NVIDIA `757b344ab62ba282f6e44e0702e8ce5f190d88fb23b5e0a2beaf4cb277a395cc` and AMD `00659a559babfc69d0e7d2beba4708a4e3384d28ed99743da6e994fb49ab4e84`. The receipt timestamps reflect initial cache registration, a few minutes after the successful downloads. The local copies have verified filing identity. Byte-level equivalence to SEC originals remains unchecked.

## Retrieval and reproduction

The earlier direct SEC download returned HTTP 403. Issuer downloads initially failed DNS in the sandbox and succeeded with approved network access. NVIDIA’s first issuer CDN HTML result was an XBRL fact rendering without the narrative sections and is unused. The working cache uses the issuer sources above. The [manifest](data/filings.csv) retains the SEC primary URLs for citation.

From this folder, use Python 3.10+ and run these commands. On a clean machine, the script downloads the manifest's issuer copies into the paths above, using the supplied contact identity. When the cache already exists, omit the user-agent argument and run offline. If Python’s download is unavailable but PowerShell network access is available, download the same `source_url` to its manifest path with `Invoke-WebRequest -Uri <source_url> -OutFile <cached_input>` after creating the parent folder. Compare the resulting hashes before reusing the staged locators.

```powershell
python -m pip install pypdf==6.21.4
python dependencies.py --user-agent "Your Name name@example.com"
Get-FileHash data/raw/0001045810/0001045810-25-000023/filing.pdf
Get-FileHash data/raw/0000002488/0000002488-26-000018/filing.html
```

The completed baseline run produced 105 NVIDIA and 182 AMD candidates in `data/interim/candidates.csv`. For NVIDIA, physical PDF pp.93–179 contain the embedded 10-K, while the checkpoint candidate window is pp.92–178. Keep the checkpoint window to reproduce its offsets. If changing it later, regenerate and reattach offsets. Use the [section boundary notes](data/reviewed/section_boundaries.csv) when screening results. AMD’s commitment table is split across HTML cells and needs a table-level check.

## Prioritized evidence handoff

All 13 staged passages were matched to normalized local source text at the listed locators. Candidate offsets identify enclosing windows or paragraphs. The [curation input](data/reviewed/dependencies.csv) carries exact spans, evidence checksums, source hashes, and SEC primary links. The text can be retrieved from the local files.

| Filing locator | What to carry into review |
|---|---|
| NVIDIA Item 1, physical PDF p.101 (filing p.9) | TSMC and Samsung for wafers. SK Hynix, Micron, and Samsung for memory. Hon Hai, Wistron, and Fabrinet for assembly, testing, and packaging. The excerpt provides no partner-level shares. |
| NVIDIA Item 1A, physical PDF p.115 (filing p.23) | Direct Customers A, B, and C accounted for 12%, 11%, and 11% of FY2025 total revenue, respectively. |
| NVIDIA Note 12, physical PDF pp.164–165, table on p.165 | $45,079 million in total future purchase commitments at January 26, 2025. The maturity schedule gives no vendor breakdown. |
| AMD Item 1, HTML paragraphs 283 and 287 | TSMC, GlobalFoundries, UMC, and Samsung in wafer or IC production. Tongfu-affiliated ventures, SPIL, and KYEC in assembly, test, marking, and packaging. |
| AMD Notes 4 and 11, HTML paragraphs 2016 and 2736 | No customer met the 10% FY2025 consolidated net revenue threshold. An unnamed customer accounted for about 11% of the December 27, 2025 consolidated accounts receivable balance. |
| AMD Note 7, HTML paragraphs 2266–2267 | $2.0 billion in FY2025 purchases from the two Tongfu-affiliated ventures collectively. The filing gives no spend split per venture or share of total spending. |
| AMD Note 12, HTML paragraphs 2740–2765 | $12,166 million in future unconditional commitments at December 27, 2025. Scope includes wafers, substrates, cloud services, software, and technology licenses. The table gives no vendor breakdown. |

## Next execution pass

1. Rebuild the candidate CSV. Screen all in-scope hits and verify the Item and note boundaries. Reuse the [ten staged exclusions](data/reviewed/negative_candidates.csv) across both issuers to check false positives and keep a short error log.
2. Reopen every final row against the SEC filing link and its exact local passage or table. Verify accession, relationship direction, names, values, period, currency, and denominator. Check the maturity table sums, and distinguish threshold from measured share, receivables from sales, and annual purchases from future commitments. Preserve anonymous identities and unallocated totals. Freeze the reviewed records after this pass.
3. Produce one static, screenshot-ready HTML page for a nontechnical hiring manager. Use a two-issuer comparison table covering customer concentration, foundries, memory, assembly and testing, and commitments, with dates and source links at the point of use. Frame the finding around the gap between identifying a partner and measuring exposure. The diligence action is to ask what portion of the large unallocated commitments secures hard-to-replace capacity. Keep the method, reproduction, and error review in the technical files.

For the completed fixed-sample checks and portfolio deliverables, see the [audit](AUDIT.md) and [case study](CASE_STUDY.md). Exact local SEC-origin bytes and exhaustive evaluation of all candidate hits remain outside this handoff.
