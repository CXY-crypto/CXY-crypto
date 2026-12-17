import html
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime

USERS = ["CXY-crypto"]
MAX_REPOS = 6
README_PATH = "README.md"
START_MARKER = "<!-- AUTO-PROJECTS:START -->"
END_MARKER = "<!-- AUTO-PROJECTS:END -->"


def escape_badge(text: str) -> str:
    cleaned = text.replace("-", "--").replace("_", "__")
    return urllib.parse.quote(cleaned, safe="")


def fetch_repos(username: str) -> list[dict]:
    url = f"https://api.github.com/users/{username}/repos?type=owner&sort=pushed&per_page=30"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "readme-auto-updater",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    repos = []
    for repo in data:
        if repo.get("private") or repo.get("fork") or repo.get("archived"):
            continue
        if repo.get("name", "").lower() == username.lower():
            continue
        repos.append(repo)
    return repos


def format_date(iso_str: str | None) -> str:
    if not iso_str:
        return "-"
    try:
        dt = datetime.strptime(iso_str[:10], "%Y-%m-%d")
        return dt.strftime("%d %b %Y")
    except ValueError:
        return iso_str[:10]


def render_card(repo: dict, index: int) -> str:
    name = repo.get("name", "Untitled")
    safe_name = html.escape(name)
    repo_url = html.escape(repo.get("html_url", "#"), quote=True)
    raw_desc = " ".join((repo.get("description") or "").split())
    if raw_desc:
        safe_desc = html.escape(raw_desc)
    else:
        safe_desc = "<i>Belum ada deskripsi repositori.</i>"

    lang = repo.get("language")
    stars = repo.get("stargazers_count", 0)
    updated = format_date(repo.get("pushed_at"))

    badges = [
        f'        <a href="{repo_url}">\n'
        f'          <img src="https://img.shields.io/badge/Source-GitHub-6D28D9?style=flat-square&labelColor=09090B&logo=github&logoColor=white" alt="GitHub" />\n'
        f'        </a>'
    ]
    if lang:
        safe_lang = html.escape(lang, quote=True)
        badge_lang = escape_badge(lang)
        badges.append(
            f'        <img src="https://img.shields.io/badge/{badge_lang}-0891B2?style=flat-square&labelColor=09090B" alt="{safe_lang}" />'
        )
    if stars > 0:
        badges.append(
            f'        <img src="https://img.shields.io/badge/Stars-{stars}-4F46E5?style=flat-square&labelColor=09090B" alt="Stars" />'
        )

    badges_html = "\n".join(badges)
    return (
        '    <td width="50%" valign="top">\n'
        f'      <p align="center"><sub>AUTO {index:02d} &nbsp;&middot;&nbsp; UPDATED {updated.upper()}</sub></p>\n'
        f'      <h3 align="center"><a href="{repo_url}">{safe_name}</a></h3>\n'
        '      <p align="center">\n'
        f'{badges_html}\n'
        '      </p>\n'
        f'      <p align="left">{safe_desc}</p>\n'
        '    </td>'
    )


def build_section(repos: list[dict]) -> str:
    if not repos:
        return (
            '<div align="center">\n'
            '  <p><i>Belum ada repositori publik lain selain profil ini. '
            'Proyek publik baru akan muncul otomatis di sini.</i></p>\n'
            '</div>'
        )

    rows = []
    for i in range(0, len(repos), 2):
        left = render_card(repos[i], i + 1)
        if i + 1 < len(repos):
            right = render_card(repos[i + 1], i + 2)
        else:
            right = '    <td width="50%"></td>'
        rows.append(f"  <tr>\n{left}\n{right}\n  </tr>")

    table_body = "\n".join(rows)
    return f'<table width="100%">\n{table_body}\n</table>'


def main() -> None:
    all_repos = []
    for user in USERS:
        all_repos.extend(fetch_repos(user))

    all_repos.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    selected = all_repos[:MAX_REPOS]

    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    start_idx = content.find(START_MARKER)
    end_idx = content.find(END_MARKER)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise ValueError("Marker AUTO-PROJECTS tidak ditemukan atau tidak berurutan di README.md")

    generated = build_section(selected)
    updated_content = (
        content[: start_idx + len(START_MARKER)]
        + "\n"
        + generated
        + "\n"
        + content[end_idx:]
    )

    if updated_content != content:
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated_content)


if __name__ == "__main__":
    main()
