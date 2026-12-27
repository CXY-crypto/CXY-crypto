import html
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

owner = "CXY-crypto"
url = f"https://api.github.com/users/{owner}/repos?type=owner&sort=pushed&per_page=100"
headers = {"Accept": "application/vnd.github+json", "User-Agent": "CXY-profile-updater"}
token = os.getenv("GITHUB_TOKEN")
if token: headers["Authorization"] = f"Bearer {token}"
repos = json.load(urlopen(Request(url, headers=headers), timeout=30))
repos = [r for r in repos if r.get("private") is False and not r.get("fork") and not r.get("archived") and r.get("owner", {}).get("login", "").lower() == owner.lower() and r.get("html_url", "").startswith(f"https://github.com/{owner}/") and r.get("name", "").lower() != owner.lower()]
# Only reviewed repositories are included; add new names after review.
repos = [r for r in repos if r.get("name", "").lower() in {"obsidian-backup-check", "timer-countdown-kelompok-"}]
def clean(value): return html.escape(" ".join((value or "").split()), quote=True)
rows = [f'<li><a href="{clean(r["html_url"])}">{clean(r["name"])}</a>{(" — " + clean(r["description"])) if r.get("description") else ""} <small>({(clean(r["language"]) + " · ") if r.get("language") else ""}pushed {clean((r.get("pushed_at") or "")[:10])})</small></li>' for r in repos[:6]]
path = Path("README.md")
readme = path.read_text(encoding="utf-8")
start, end = "<!-- PUBLIC_REPOS:START -->", "<!-- PUBLIC_REPOS:END -->"
if readme.count(start) != 1 or readme.count(end) != 1 or readme.index(start) > readme.index(end): raise RuntimeError("Invalid README markers")
before, rest = readme.split(start)
_, after = rest.split(end)
path.write_text(before + start + "\n<ul>\n" + "\n".join(rows) + "\n</ul>\n" + end + after, encoding="utf-8")
