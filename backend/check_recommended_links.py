"""Check every URL in data/curated_links.json -> "recommended" (run on your own machine).

    python check_recommended_links.py

Prints OK / BLOCKED / BROKEN / UNREACHABLE (no network) per link. Coursera, Medium and YouTube sometimes answer 403/429 to
scripts even when the page is fine, so those show as BLOCKED: open them once in a browser.
Only BROKEN (404/410/DNS errors) means the link needs replacing. Nothing is modified.
"""
import json, os, urllib.request, urllib.error

PATH = os.path.join(os.path.dirname(__file__), "..", "data", "curated_links.json")
UA = {"User-Agent": "Mozilla/5.0 (link-check)"}

def check(url):
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, headers=UA, method=method)
            with urllib.request.urlopen(req, timeout=15) as r:
                return "OK", r.status
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return "BROKEN", e.code
            if method == "GET":
                return "BLOCKED", e.code
        except Exception as e:  # DNS, timeout...
            if method == "GET":
                return "UNREACHABLE", type(e).__name__
    return "BLOCKED", "?"

seen = {}
for skill, items in json.load(open(PATH, encoding="utf-8"))["recommended"].items():
    for it in items:
        seen.setdefault(it["url"], (it["ref"], it["title"]))
for url, (ref, title) in sorted(seen.items(), key=lambda kv: kv[1][0]):
    state, code = check(url)
    print(f"#{ref:<2} {state:<8} {code!s:<6} {title}  {url}")
