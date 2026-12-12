#!/usr/bin/env python3
"""Read explicit funding calls from foundation pages. Preview JSON on stdout."""

import re

if __package__:
    from .live_scrapers import GrantScraper, clean, parse_date, preview, text
else:
    from live_scrapers import GrantScraper, clean, parse_date, preview, text


class NLnetScraper(GrantScraper):
    """One proposal form can serve several funds sharing a deadline."""

    name = "NLnet"
    host = "nlnet.nl"
    url = "https://nlnet.nl/propose/"

    def records(self, limit):
        page = self.page()
        main = page.select_one("#maincolumn")
        if not main:
            raise ValueError("Missing NLnet application area")
        funds = [
            text(option) for option in main.select("form select#call option[value]")
            if option["value"]
        ]
        if not funds:
            return  # No application form during a break between calls.
        heading = next((text(h) for h in main.select("h2") if "Next deadline" in text(h)), "")
        match = re.search(r"([A-Za-z]+) (\d{1,2})(?:\s*(?:st|nd|rd|th))?,? (\d{4})", heading)
        if not match:
            raise ValueError("Cannot identify the NLnet deadline")
        yield self.record(
            "NLnet proposal round", "NLnet Foundation", self.url, "open",
            deadline=parse_date(" ".join(match.groups()), "%B %d %Y"),
            deadline_note=clean(re.sub(r"(\d) (st|nd|rd|th)\b", r"\1\2", heading)),
            description="Funds on this application form: " + ", ".join(funds) + ".",
        )


class WellcomeTrustScraper(GrantScraper):
    """Only include schemes explicitly accepting applications."""

    name = "Wellcome"
    host = "wellcome.org"
    url = "https://wellcome.org/research-funding/schemes"

    def records(self, limit):
        cards = self.page().select("#results article")
        if not cards:
            raise ValueError("Missing Wellcome results list")
        for card in cards:
            status = text(card.select_one(".c-text-card__status")).lower()
            if status not in {"apply anytime", "open to applications"}:
                continue
            link = card.select_one("h3 a[href]")
            amount = next((
                text(label.find_next_sibling()) for label in card.select("h4")
                if text(label) == "Funding amount:"
            ), "")
            yield self.record(
                text(link), "Wellcome", link["href"],
                "apply anytime" if status == "apply anytime" else "open",
                description=text(card.select_one(".c-text-card__description p")),
                amount=amount,
            )


class FAPESPScraper(GrantScraper):
    """Dated notices from the São Paulo Research Foundation, including joint calls."""

    name = "FAPESP"
    host = "fapesp.br"
    url = "https://fapesp.br/calls"

    def records(self, limit):
        # Other accordions repeat the same opportunities under regional headings.
        header = next((
            elem for elem in self.page().select("main .accordion-header")
            if text(elem) == "Open Calls (All)"
        ), None)
        if not header:
            raise ValueError("Missing FAPESP open calls section")
        for link in header.parent.select("h3 a[href]"):
            # Keep the phase (e.g. pre-proposal vs invited full proposal) visible.
            note = clean(str(link.parent.next_sibling))
            if not re.search(r"deadline|closing date", note, re.I):
                continue
            match = re.search(r": ([A-Za-z]+ \d{1,2}, \d{4})(?: \([^)]+\))?$", note)
            if match:
                yield self.record(
                    text(link), "São Paulo Research Foundation (FAPESP)", link["href"], "notice",
                    deadline=parse_date(match.group(1), "%b %d, %Y", "%B %d, %Y"),
                    description=note,
                )


FOUNDATION_SOURCES = (WellcomeTrustScraper, NLnetScraper, FAPESPScraper)


if __name__ == "__main__":
    preview(FOUNDATION_SOURCES)
