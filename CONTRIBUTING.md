# Contributing to Awesome Grants

Thank you for your interest in improving Awesome Grants! This repository helps researchers, developers, and builders find funding opportunities.

By participating in this project, you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## 🎯 Quick Start

The easiest way to contribute is to:

1. **Click "Edit this page on GitHub"** at the bottom of any page on the [website](https://yueyuel.github.io/awesome-grants/)
2. Make your changes directly in GitHub's editor
3. Submit a pull request with a brief description

We'll review and merge your contribution!

## 📝 What to Contribute

### 1. Add New Grants

If you know of a grant that's missing:

- **Where to add it**: Add it to the page that fits best. One good place is enough; maintainers can cross-list it.
  - Main list: `README.md`
  - By audience: `docs/audience/` (students, postdocs, faculty, etc.)
  - By region: `docs/regions/` (us, eu, uk, canada, etc.)
  - By identity: `docs/diversity-inclusion/` (women-in-stem, lgbtq, disability, etc.)
  - AI research awards, API credits and cloud credits: `docs/ai/README.md`

- **Optional: add it to Search too.** The [Search](https://yueyuel.github.io/awesome-grants/docs/search) and *By Organization* pages are built from `data/grants.json`. If you're comfortable editing JSON, add an entry there (see [Data format](#-data-format) below). If not, skip this step and a maintainer will do it.

- **Required information**:
  ```markdown
  ### [Grant Name](https://official-website.com)
  
  **Organization**: Organization Name
  **Amount**: $X,XXX or funding description
  **Deadline**: Month (annually) or specific date
  **Eligibility**: Who can apply
  
  Brief 1-2 sentence description highlighting unique features.
  ```

### 2. Update Existing Grants

If a grant has changed:

- **Outdated amounts**: Update the funding amount
- **New deadlines**: Update deadline information
- **Broken links**: Fix or replace URLs
- **Additional info**: Add eligibility details or program changes

### 3. Fix Broken Links

If you find a broken link:

1. Search for the grant's new page
2. Update the URL
3. If the grant is discontinued, note it or remove it

### 4. Improve Documentation

Help make information clearer:

- Add missing eligibility criteria
- Clarify confusing descriptions
- Add tags for easier searching
- Improve formatting

## 📂 Repository Structure

```
awesome-grants/
├── README.md                          # Main list (shown on GitHub)
├── index.md                           # Website home page
├── docs/
│   ├── search/README.md               # Search page (reads data/grants.json)
│   ├── ai/README.md                   # AI research awards and compute credits
│   ├── organizations/README.md        # Generated from data/grants.json, don't edit by hand
│   ├── audience/                      # By career stage
│   │   ├── students/README.md
│   │   ├── postdocs/README.md
│   │   ├── faculty/README.md
│   │   ├── oss/README.md
│   │   └── indie/README.md
│   ├── regions/                       # By geography
│   │   ├── us/README.md
│   │   ├── eu/README.md
│   │   ├── uk/README.md
│   │   ├── canada/README.md
│   │   ├── australia/README.md
│   │   ├── asia-pacific/README.md
│   │   └── global/README.md
│   ├── diversity-inclusion/           # By identity
│   │   ├── women-in-stem/README.md
│   │   ├── lgbtq/README.md
│   │   ├── disability/README.md
│   │   ├── first-gen/README.md
│   │   ├── institutional/README.md
│   │   └── international/README.md
│   ├── types/                         # By grant type
│   ├── domains/                       # By research domain
│   └── reference/                     # FAQ, deadline calendar, guides, Live Dashboard
├── data/grants.json                   # Curated dataset (copied to assets/data/ for the website)
└── src/                               # Scrapers, page generator, data validator
```

## 📊 Data Format

Each entry in `data/grants.json` looks like this:

```json
{
  "name": "NSF Graduate Research Fellowship Program (GRFP)",
  "organization": "National Science Foundation",
  "url": "https://www.nsfgrfp.org/",
  "amount": "$37,000/year stipend + $12,000 cost of education",
  "audience": ["Students / PhD"],
  "region": ["US"],
  "type": ["Fellowships"],
  "domains": ["Computer Science & AI", "Life Sciences & Biomedicine"],
  "deadline": "October (annually)",
  "description": "One or two plain sentences on who it's for and what it funds."
}
```

The Search filters are built from these labels, so please use the existing values:

- **audience**: `Students / PhD`, `Postdocs / ECRs`, `Faculty / PI`, `OSS maintainers`, `Indie builders / microgrants`
- **region**: `Global`, `US`, `EU`, `UK`, `Asia-Pacific`, `Other`
- **type**: `Fellowships`, `Research Project Grants`, `OSS Grants`, `Microgrants`, `Travel & Conference Grants`, `Compute Credits`, `Startup Program`
- **domains**: `Computer Science & AI`, `Data & Math`, `Engineering & Physical Sciences`, `Environment & Earth`, `Humanities & Arts`, `Life Sciences & Biomedicine`, `Open Tech / OSS / Internet`, `Social Sciences & Policy`

After editing, update `total_grants`, copy the file to `assets/data/grants.json`, and run `python3 src/validate_data.py`. The same check runs automatically on your pull request.

## ✅ Contribution Guidelines

### Format

- Use **Markdown** formatting
- Follow existing grant entry templates
- Include all required fields (Name, Organization, Amount, Deadline, Eligibility)
- Link to official application pages, not news articles

### Quality Standards

- **Verify information**: Check the official website
- **Be specific**: Include exact amounts and deadlines
- **Stay current**: Only add active programs
- **No promotions**: Focus on factual information
- **Say if you're involved**: If you run, work for, or are paid by the program you're adding, mention it in the pull request

### Grant Inclusion Criteria

We include grants that are:

✅ **Open application processes** (anyone can apply)
✅ **Recurring programs** (annual or rolling)
✅ **Legitimate funding** (from recognized organizations)
✅ **Well-documented** (clear eligibility and amounts)

We typically exclude:

❌ Nomination-only programs (unless very prestigious)
❌ One-time competitions
❌ Institution-specific internal funding
❌ Prizes without application process
❌ New tools, newsletters, and services, paid or free (the list focuses on funding programs; [External Resources](docs/reference/resources.md) keeps a short, maintainer-picked list of established search platforms)
❌ Links with referral or tracking parameters (for example `?ref=` or `utm_`)

## 🔄 Pull Request Process

1. **Fork** the repository
2. **Create a branch** for your changes (e.g., `add-nsf-grfp`)
3. **Make your changes** following the format guidelines
4. **Test links** to ensure they work
5. Use descriptive commit messages, e.g. "Add NLnet grant to OSS section", not "update".
6. **Submit a pull request** with:
   - Clear title (e.g., "Add NSF GRFP to students section")
   - Brief description of what you changed
   - Why the change is helpful

We review pull requests as soon as we can. Thanks for your patience!

## 🐛 Report Issues

Found a problem but don't want to fix it yourself?

[Open an issue](https://github.com/yueyueL/awesome-grants/issues/new/choose) with:

- Page/section affected
- What's wrong
- What it should be (if known)

## 💬 Questions?

- **General questions**: [Open an issue](https://github.com/yueyueL/awesome-grants/issues/new/choose)
- **Bug reports**: [Open an issue](https://github.com/yueyuel/awesome-grants/issues)
- **Quick edits**: Click "Edit this page on GitHub" at the bottom of any page on the website.

## 📜 License

By contributing, you agree that your contributions will be licensed under CC0 1.0 Universal (public domain).

---

**Thank you for helping make grant information more accessible!** 🙌

Your contributions help researchers worldwide find the funding they need to pursue important work.
