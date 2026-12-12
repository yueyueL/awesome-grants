# Directory data

[grants.json](grants.json) is the editorial source. Each record describes one programme or a distinct call. Its position determines the default directory order. The first `type` determines the section in the [complete GitHub directory](directory.md). All labels are searchable on the website.

## Curated fields

| Field | Meaning |
| --- | --- |
| `name`, `organization`, `url` | Programme, sponsor and primary HTTPS source. Keep the programme URL stable when a new round opens. |
| `description` | A short account of the work supported. |
| `eligibility`, `application` | Key restrictions and submission steps, including any host, referee or nomination route. |
| `amount` | Currency, basis, duration and conditions. Distinguish individual awards, total budgets and service quotas. State when no amount is published. |
| `support` | One or more of Cash, Credits, In-kind, Investment or Cryptocurrency. Cash can include a stipend, reimbursement or institutional award. Mixed programmes may offer alternatives. |
| `audience`, `region`, `domains`, `type` | Nonempty label lists. See [allowed values](../src/validate_data.py). Region can indicate host, residence, project or applicant location. Global still has eligibility conditions. |
| `deadline` | Human-readable window, time zone, review cadence or explanation of uncertainty. |
| `verified` | Date the listing was reviewed against sources, in YYYY-MM-DD form. |
| `sources` | Optional additional HTTPS pages, including official instructions, calendars and host guidance. |
| `closes` | Optional YYYY-MM-DD of the next confirmed cutoff. For multistage calls use the first required step. Remove it or advance to a confirmed date when updating the call. |
| `status` | Set to `closed` for an ended or paused intake. Remove when a new application route is confirmed. Absence does not certify that a call is open. |
| `closed_months` | Optional list of whole calendar months when a recurring programme does not accept submissions. January is 1. |

Dates in the calendar are a snapshot. The interactive directory hides elapsed cutoff dates using the UTC day, without inferring times from text. The sponsor’s local deadline controls. Check early, especially for time zones that cross a calendar day.

## Imported notices

[grants_live_master.json](grants_live_master.json) and [last_run_report.json](last_run_report.json) describe a single collection. The snapshot’s `collection_info` lists source names and counts. Each notice has a source, collection time, link, organisation, name and status. Known deadlines and posting dates use YYYY-MM-DD. A notice can have no deadline or require a prior invitation.

The search combines both sources and prefers curated details when URLs or normalised names match. Shared records can be found under either source. Notices without editorial tags cannot match a filter that requires those tags.

## Reuse and history

The website serves exact copies from [assets/data](../assets/data). See [the workflow](../src/README.md) for regeneration. The original compilation is dedicated under [CC0](../LICENSE). External notices and linked documents may have separate terms.

The JSON files in [legacy](legacy/) are frozen 2025 snapshots from an earlier generator. They are excluded from statistics, validation, search and publication. Use the active datasets above for analysis.
