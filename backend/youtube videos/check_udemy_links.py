"""List every Udemy link in data/curated_links.json with its HTTP status.

    python check_udemy_links.py

404 = the slug is wrong: search the title on udemy.com and paste the real URL
into the JSON. 403 = Udemy blocked this script (normal) - open the link in a browser.
"""
import json, os, urllib.error, urllib.request

path = os.path.join(os.path.dirname(__file__), "..", "data", "curated_links.json")
seen = {}
for skill, e in json.load(open(path, encoding="utf-8"))["udemy"].items():
    url = e["url"]
    if url not in seen:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            seen[url] = urllib.request.urlopen(req, timeout=15).status
        except urllib.error.HTTPError as ex:
            seen[url] = ex.code
        except Exception as ex:
            seen[url] = type(ex).__name__
    print(f"{seen[url]!s:>6}  {skill:<18} {url}")
