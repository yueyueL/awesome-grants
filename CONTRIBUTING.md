# Contributing to Awesome Grants

[Report a correction, broken link or new opportunity](https://github.com/yueyueL/awesome-grants/issues/new/choose). Include the official call and the details you checked. Suggestions from underrepresented regions and links to local-language sources are especially welcome. Please follow the [code of conduct](CODE_OF_CONDUCT.md).

## What belongs here

- Funding, scholarships, research placements, open-source sponsorship, travel assistance and computing support with a documented route to apply or be nominated.
- A recurring programme between rounds, clearly marked closed. If a first-stage deadline has passed, an invitation-only second stage does not make the programme open to new applicants.
- Useful free discovery tools, newsletters, institutional opportunities and writing guides in [resources](docs/reference/resources.md).

Leave out sales pages, referral links, paid-only products and announcements without a programme or selection process. Disclose any connection to a sponsor or service in your issue or pull request.

## Update the directory

1. Create a branch. Search [the curated JSON](data/grants.json) for the sponsor, URL and alternate names first.
2. Check the official programme page, current call documents and portal. Record what the award covers, currency, duration, who qualifies and what they need to submit. Include the date and time zone for each required stage. Explicitly flag conflicting information.
3. Edit one record in `data/grants.json`. Follow the [field guide](data/README.md). Use the labels in [the validator](src/validate_data.py). Update `total_grants` and the UTC `generated_at` timestamp.
4. Regenerate and check the files from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 src/enhanced_wiki_generator.py
python3 src/validate_data.py
python3 -m unittest discover -s tests
```

Commit the generated changes with your source record. The generator updates the short navigation line in the README, the [complete directory](data/directory.md), funder index, calendar, feed dashboard and public JSON copies. You do not need to run any network scraper for a curated change.

The README highlights a few examples in each category. If a featured programme changes, check its link and summary there too. Keep each entry to one line and give readers a concrete reason to follow the link.

## Update the site or a guide

Edit the relevant page under `docs/`. Each page declares a permalink. The layout supplies its heading. Check a local build and test the changed pages on small and large screens using the [maintenance guide](src/README.md).

## Open a pull request

Explain the change and link to your sources. Note any blocked sites, unpublished dates or eligibility questions. Include the checks you ran. Original contributions are released under [CC0](LICENSE). Respect the licences of third-party material and write your own summaries.
