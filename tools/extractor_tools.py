# ─────────────────────────────────────────────
# tools/extractor_tools.py
# ─────────────────────────────────────────────
import requests
from config import SSL_VERIFY


def read_news(country: str) -> dict:
    """Fetch latest news for a country from GDELT (free, no API key needed)."""

    url = "https://api.gdeltproject.org/api/v2/doc/doc"
    params = {
        "query":      f'"{country}" sourcelang:english',
        "mode":       "artlist",
        "maxrecords": 10,
        "format":     "json",
        "timespan":   "1year",
    }

    print(f"[News] Fetching GDELT news for '{country}'")

    response = requests.get(url, params=params, timeout=15, verify=SSL_VERIFY)

    if response.status_code == 200:
        articles = response.json().get("articles", [])
        mapped = [
            {
                "title":        a.get("title", ""),
                "description":  "",
                "content":      "",
                "url":          a.get("url", ""),
                "published_at": a.get("seendate", ""),
            }
            for a in articles
        ]
        return {"data": mapped}

    return {"error": f"GDELT API error: {response.status_code}", "data": []}


def read_wiki(wiki_title: str) -> dict:
    """Fetch full Wikipedia extract for a country (historical context)."""

    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action":       "query",
        "titles":       wiki_title,
        "prop":         "extracts",
        "explaintext":  True,
        "exsentences":  40,        # ~40 sentences of historical context
        "format":       "json",
    }

    print(f"[Wiki] Fetching Wikipedia article: '{wiki_title}'")

    headers = {"User-Agent": "GeoIntelBot/1.0 (research project; Python/requests)"}
    response = requests.get(url, params=params, headers=headers, timeout=10, verify=SSL_VERIFY)

    if response.status_code == 200:
        data  = response.json()
        pages = data.get("query", {}).get("pages", {})
        page  = next(iter(pages.values()), {})

        return {
            "title":   page.get("title", wiki_title),
            "extract": page.get("extract", ""),
        }

    return {"error": f"Wiki API error: {response.status_code}", "title": wiki_title, "extract": ""}
