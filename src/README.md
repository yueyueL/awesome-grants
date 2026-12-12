# Maintenance guide

Run commands from the repository root. Use Python 3.9 or newer with dependencies from [requirements.txt](../requirements.txt). See [contributing](../CONTRIBUTING.md) for initial setup.

## Curated changes

```sh
python3 src/enhanced_wiki_generator.py
python3 src/enhanced_wiki_generator.py --check
python3 src/validate_data.py
python3 -m unittest discover -s tests
```

The generator checks the active inputs first. It updates the navigation line between the README markers, [full Markdown directory](../data/directory.md), three static reference pages and both served datasets. The README selections are edited by hand. The check mode compares the expected bytes without writing. The validator checks labels, links, dates, duplicates, report totals and both site copies. The tests use offline examples. Run `python3 src/validate_data.py --review` to surface elapsed cutoffs, dates in the next 14 days and listings last checked at least 180 days ago. The weekly job includes this list in its run summary.

## Refresh the funding feeds

```sh
python3 src/master_scraper.py
python3 src/enhanced_wiki_generator.py
python3 src/validate_data.py
```

The master scraper collects posted research and NIH notices from Grants.gov, NSF RSS notices, UKRI, Wellcome, NLnet and FAPESP. It discards repeated notices and elapsed known deadlines. Data is a sample, usually capped at 50 entries per source. A posted notice can still be restricted to prior applicants.

- Run `python3 src/live_scrapers.py` or `python3 src/foundation_scrapers.py` to preview JSON on stdout.
- Use `python3 src/master_scraper.py --max-per-source 5 --output /tmp/grants-preview.json --report /tmp/grants-preview-report.json` for a smaller isolated run.
- If a previously successful feed fails, a major public feed is empty or all results disappear, the refresh stops and retains the published files. Review the console report before retrying. An empty foundation feed can mean that there are no calls.
- For a new source, implement the interface in [live_scrapers.py](live_scrapers.py), register the scraper in the appropriate source tuple and add an offline fixture to [the tests](../tests/test_scrapers.py).

The weekly workflow proposes changes on `auto/data-refresh`. The repository must allow GitHub Actions to create pull requests. Check the report, dates and a sample of links before merging. A source refresh never verifies curated listings.

## Build and test GitHub Pages

Install Ruby 3.4 with Bundler and Node 24. The static site uses standard Jekyll templates, local fonts and browser JavaScript. Node is only needed for tests.

```sh
bundle install
bundle exec jekyll build --strict_front_matter
python3 src/check_site.py
bundle exec jekyll serve
```

Open [the local directory](http://127.0.0.1:4000/awesome-grants/). With that server running, use another terminal to run the browser tests.

```sh
npm ci
npx playwright install chromium
npm test
```

Set `SITE_URL` to a different local URL, including the trailing slash, or `CHROME_CHANNEL=chrome` to test with installed Chrome. The browser tests cover desktop and phone layouts, search, storage, missing datasets, keyboard navigation and automated accessibility checks.

The build check follows local page and asset links, checks fragments and verifies category presets. [Link Check](../.github/workflows/link-check.yml) checks newly introduced external URLs on pull requests and the full set weekly. `python3 src/link_targets.py` prints the targets at HEAD. Append `--check link-report.md` to run the same checks with curl. Requests to one host run in sequence. The first attempt uses HTTP/1.1. After a timeout, HTTP/2 stream error or transient server error, curl negotiates the protocol for one retry. A 403 or 429 response is inconclusive and needs a manual check. Timeouts and HTTP/2 stream errors after a retry appear as warnings on pull requests. The weekly check uses `--strict-transport` to include them in the tracking issue.
