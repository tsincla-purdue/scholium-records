# Reporting and interoperability

Use the installed CLI from the project root. The quickstart shows how to
prepare a profile outside the checkout.

~~~sh
scholium export --profile profiles/thomas-sinclair --format ris --out build/works.ris
scholium export --profile profiles/thomas-sinclair --format bibtex --out build/works.bib
scholium export --profile profiles/thomas-sinclair --format json --out build/works.json
scholium export --profile profiles/thomas-sinclair --format csv --out build/works.csv
scholium export --profile profiles/thomas-sinclair --format annual-report --year 2026 --out build/report.md
scholium export --profile profiles/thomas-sinclair --format elements --year 2026 --out build/elements
scholium export --profile profiles/thomas-sinclair --format faculty-success --year 2026 --out build/faculty-success
~~~

## Annual accounting

Use **--year YYYY** or both **--start-date YYYY-MM-DD** and
**--end-date YYYY-MM-DD**. Endpoints are inclusive. A year-only date
qualifies when the complete year fits inside the window. An overlapping
year of insufficient precision or an undated event needs review.

The main dated-work totals count each work once, in this order.

1. **Newly made public** uses a documented first-public assertion on a
   qualifying work-level event with a date in the window.
2. **Substantively developed** uses dated discovery, substantive-development,
   or explanatory-development milestones.
3. **Other documented activity** includes other dated dissemination,
   verification, adoption, record keeping, and observations.
   Unclassified activity is flagged for review.

Journal-publication events have a separate event count. A subsequent journal
version of a preprint may be reportable during a different window. Work
entries include the complete significance narrative, contributor roles,
scoped identifiers, dissemination and event history, validation assertions,
and engagement snapshots. Reports label historical context, future events,
unknown dates, and actionable review items. Engagement snapshots are shown
individually. An unknown observation is not counted as zero.

The primary work group follows research, teaching, service, then outreach,
with all activities and profile labels visible in the entry. Use
**--include-private** only for a local annual Markdown report. Keep its
output outside shared artifacts. Public projections strip private evidence
and exclude draft, withdrawn, and private works.

## Institutional bundles

Both bundles contain **report.md**, **manual-entry.md**, and **manifest.json**.
Elements also writes **candidates.ris** and Faculty Success writes
**candidates.bib**. Use the manual packet for reportable works with no
candidate or to review details omitted by the candidate. It includes a
broad activity suggestion, full narrative, contributor information, dates
and precision, identifiers, scoped event evidence, and reasons for manual
entry. It groups archival and administrative-only activity separately from
current-window contributions. It distinguishes work that was previously
public from work with a documented earlier report. Confirm fields and
duplicates with the institution before entering an item.

Paper candidates use an eligible **journal-publication** event in the
reporting window, with known container title, explicit authorship and
reliably encodable names. Multiple events that might qualify for the same
window trigger review. Candidate IDs join the stable work ID and event ID.
Use both in a deduplication ledger, including when a target parser drops the
key. Event-level citation metadata takes precedence over work metadata.
The manifest records date precision, candidate eligibility, mapped and
omitted fields, warnings, and verification status.

The 2026 pilot reports Ladybugs' dated source snapshot under other
documented activity and preserves the unknown first release date. The
institutional files contain no pilot journal candidates. The fictional
Rivermere article produces one candidate in 2026. Its 2025 preprint
already accounted for the first public dissemination.

Vendor documentation access was attempted on December 7, 2026. The cloud
proxy blocked the [Symplectic support portal](https://support.symplectic.co.uk/)
and [Watermark Faculty Success support](https://support.watermarkinsights.com/hc/en-us/search?query=BibTeX).
The generated mappings are generic and unverified. Purdue's field names,
permissions, and authorized import workflow require official documentation
and a maintainer-approved sandbox test. The tool operates offline and
performs no institutional submissions.

## Portable projections

YAML and Markdown are canonical. JSON exports the selected public profile,
record fields, ordered author references, events, and source narrative. The
flat CSV has one row per listed public work. It includes identifiers, title,
type, state, lifecycle, summary, inception date, activities, contributor
and author data, dissemination, preferred URL, DOI, and tags. It uses
semicolon-joined activities and tags, JSON cells for contributor, author and
event arrays, and blank scalar cells when values are unknown. Formula-like
text receives an apostrophe for spreadsheet safety. JSON preserves the
canonical text.

Generic RIS/BibTeX use one stable key per work and prefer a unique journal
event for a paper. Otherwise they use an asserted first-public event or a
single eligible work-level release or preprint when unambiguous. Cite the
selected event's date and context. A citation date describes that event
alone. Work-level URL/DOI fields can supply a fallback. RIS maps
journal articles to **JOUR**, data to **DATA**, software to **COMP**,
and interactive resources and living expositions to **ELEC**.
Other types use **GEN**. BibTeX uses **article** where a journal mapping is
available and **misc** elsewhere. The serializers preserve Unicode,
escape control punctuation and distinguish ordered personal from literal
organizational author names. Unknown authorship, explicit empty authorship
and unencodable names omit the machine author field. Human-facing reports
and canonical data retain the full contributor list and roles. Classic
BibTeX importers may ignore the optional full date field.

## Future crosswalks

For DataCite, use explicit authors as candidates for **creators** and
preserve other explicit roles in **contributors**. Project work IDs and
related identifiers with their supported scope. Use a relevant verified
dissemination event for the required publication year and publisher.
Software, datasets, text, and interactive resources have different
DataCite types. Manual review is needed for ambiguous mappings or missing
required fields. Future offline adapters include DataCite, ORCID, Zenodo,
CSL-JSON and printable formats. DOI registration remains outside this scope.
