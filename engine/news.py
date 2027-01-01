"""One day's news from the Guardian Open Platform, cached on disk."""
import json, time, urllib.error, urllib.parse, urllib.request
from .common import ROOT, need, read_json, write_json

SECTIONS = {
    "sports": "sport|football",
    "entertainment": "film|music|tv-and-radio|culture",
    "current_affairs": "politics|business|technology|world",
}


class Guardian:
    def __init__(self, cfg):
        self.cfg, self.key = cfg, need("GUARDIAN_API_KEY")

    def day(self, date):
        """List of articles: id, topic, headline, body, url, published_date."""
        n, w = self.cfg["articles_per_topic"], self.cfg["words_per_article"]
        path = ROOT / "cache" / "news" / f"{date}-{n}-{w}.json"
        if path.exists():
            return read_json(path)
        articles = []
        for topic, sections in SECTIONS.items():
            found = []
            for r in self._search(date, sections):
                body = r.get("fields", {}).get("bodyText", "").split()
                # The date filter is checked again here because the validator requires an exact match.
                if r["webPublicationDate"][:10] == date and len(body) >= 150:
                    found.append({"topic": topic, "headline": r["webTitle"].split(" | ")[0].strip(),
                                  "body": " ".join(body[:w]), "url": r["webUrl"], "published_date": date})
            if len(found) < 4:
                raise SystemExit(f"Only {len(found)} usable {topic} articles on {date}.")
            articles += found[:n]
            time.sleep(1.1)
        for i, a in enumerate(articles):
            a["id"] = f"A{i + 1}"
        write_json(path, articles)
        return articles

    def _search(self, date, sections):
        url = "https://content.guardianapis.com/search?" + urllib.parse.urlencode({
            "section": sections, "from-date": date, "to-date": date, "type": "article",
            "show-fields": "bodyText", "page-size": 50, "order-by": "newest", "api-key": self.key})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=60) as r:
                    return json.load(r)["response"]["results"]
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    raise SystemExit("The Guardian API rejected GUARDIAN_API_KEY.") from None
            except (urllib.error.URLError, TimeoutError):
                pass
            time.sleep(2 ** attempt)
        raise SystemExit(f"Could not reach the Guardian API for {date}.")
