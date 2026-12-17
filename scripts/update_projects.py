import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = "CXY-crypto"
MAX_LANGS = 8
OUTPUT_DIR = Path("assets")
DARK_SVG = OUTPUT_DIR / "top-langs-dark.svg"
LIGHT_SVG = OUTPUT_DIR / "top-langs-light.svg"

LANG_COLORS = {
    "Go": "#00ADD8",
    "C++": "#F34B7D",
    "C": "#555555",
    "Python": "#3572A5",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "Shell": "#89E051",
    "PHP": "#4F5D95",
    "Java": "#B07219",
    "Kotlin": "#A97BFF",
    "Rust": "#DEA584",
    "Ruby": "#701516",
    "Dart": "#00B4AB",
    "Swift": "#F05138",
    "C#": "#178600",
    "Jupyter Notebook": "#DA5B0B",
    "Vue": "#41B883",
    "SCSS": "#C6538C",
    "SQL": "#E38C00",
    "PLpgSQL": "#336790",
    "Lua": "#000080",
    "Assembly": "#6E4C13",
    "Makefile": "#427819",
    "Dockerfile": "#384D54",
    "YAML": "#CB171E",
    "Batchfile": "#C1F12E",
    "PowerShell": "#012456",
    "JSON": "#292929",
    "Markdown": "#083FA1",
}

FALLBACK_COLORS = [
    "#6D28D9",
    "#0891B2",
    "#4F46E5",
    "#059669",
    "#D97706",
    "#DC2626",
    "#7C3AED",
    "#0284C7",
]

THEMES = {
    "dark": {
        "bg": "#09090B",
        "border": "#4C1D95",
        "title": "#C084FC",
        "text": "#E2E8F0",
        "muted": "#94A3B8",
        "track": "#1E293B",
    },
    "light": {
        "bg": "#FFFFFF",
        "border": "#DDD6FE",
        "title": "#4C1D95",
        "text": "#0F172A",
        "muted": "#475569",
        "track": "#E2E8F0",
    },
}


def api_get(url: str, token: str | None = None) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "cxy-top-langs-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_repos(token: str | None, include_private: bool) -> list[dict]:
    repos: list[dict] = []
    page = 1
    while True:
        if include_private:
            url = f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}"
        else:
            url = f"https://api.github.com/users/{USERNAME}/repos?type=owner&per_page=100&page={page}"

        batch = api_get(url, token)
        if not isinstance(batch, list) or not batch:
            break

        for repo in batch:
            owner = (repo.get("owner") or {}).get("login", "")
            if owner.lower() != USERNAME.lower():
                continue
            if repo.get("fork"):
                continue
            if (repo.get("name") or "").lower() == USERNAME.lower():
                continue
            repos.append(repo)

        if len(batch) < 100:
            break
        page += 1

    return repos


def aggregate_languages(repos: list[dict], token: str | None) -> list[tuple[str, int]]:
    totals: dict[str, int] = {}
    errors = 0

    for repo in repos:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        try:
            data = api_get(lang_url, token)
        except urllib.error.HTTPError as exc:
            errors += 1
            print(f"::warning::Gagal membaca bahasa dari 1 repo (HTTP {exc.code}) — cek izin GH_STATS_TOKEN.")
            continue

        if not isinstance(data, dict):
            continue

        for lang, byte_count in data.items():
            if isinstance(byte_count, int) and byte_count > 0:
                totals[lang] = totals.get(lang, 0) + byte_count

    if repos and errors == len(repos):
        raise RuntimeError("Gagal membaca data bahasa dari seluruh repositori. Periksa izin GH_STATS_TOKEN.")

    sorted_langs = sorted(totals.items(), key=lambda item: (-item[1], item[0].lower()))
    return sorted_langs[:MAX_LANGS]


def get_color(lang: str, idx: int) -> str:
    return LANG_COLORS.get(lang, FALLBACK_COLORS[idx % len(FALLBACK_COLORS)])


def truncate_label(label: str, max_len: int = 12) -> str:
    if len(label) <= max_len:
        return label
    return label[: max_len - 1] + "…"


def render_svg(items: list[tuple[str, int]], mode: str) -> str:
    t = THEMES[mode]
    width = 360
    height = 168
    bar_x = 24
    bar_y = 48
    bar_w = 312
    bar_h = 9
    total = sum(count for _, count in items)

    header = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Most Used Languages">'
    )
    frame = (
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
        f'rx="11.5" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
    )
    title = (
        f'  <text x="24" y="34" fill="{t["title"]}" '
        f'font-family="\'Segoe UI\', Ubuntu, \'Helvetica Neue\', Sans-Serif" '
        f'font-size="17" font-weight="700">Most Used Languages</text>'
    )

    if not items or total <= 0:
        empty_bar = (
            f'  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" '
            f'rx="4.5" ry="4.5" fill="{t["track"]}"/>'
        )
        empty_text = (
            f'  <text x="{width // 2}" y="106" text-anchor="middle" fill="{t["muted"]}" '
            f'font-family="\'Segoe UI\', Ubuntu, \'Helvetica Neue\', Sans-Serif" '
            f'font-size="12.5">No language data yet.</text>'
        )
        return "\n".join([header, frame, title, empty_bar, empty_text, "</svg>", ""])

    defs = (
        "  <defs>\n"
        f'    <clipPath id="bar-clip-{mode}">\n'
        f'      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4.5" ry="4.5"/>\n'
        "    </clipPath>\n"
        "  </defs>"
    )

    segments = [
        f'  <g clip-path="url(#bar-clip-{mode})">',
        f'    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{t["track"]}"/>',
    ]
    cum = 0.0
    prev_x = float(bar_x)
    for idx, (lang, count) in enumerate(items):
        cum += count
        if idx == len(items) - 1:
            end_x = float(bar_x + bar_w)
        else:
            end_x = bar_x + (cum / total) * bar_w
        seg_w = round(end_x - prev_x, 2)
        if seg_w > 0:
            color = get_color(lang, idx)
            segments.append(
                f'    <rect x="{prev_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{color}"/>'
            )
            prev_x += seg_w
    segments.append("  </g>")

    legend = []
    for idx, (lang, count) in enumerate(items):
        row = idx // 2
        col = idx % 2
        x = 24 if col == 0 else 188
        y = 78 + row * 22
        pct = (count / total) * 100
        color = get_color(lang, idx)
        safe_label = html.escape(truncate_label(lang), quote=True)
        legend.append(f'  <circle cx="{x + 5}" cy="{y - 4}" r="4.5" fill="{color}"/>')
        legend.append(
            f'  <text x="{x + 15}" y="{y}" '
            f'font-family="\'Segoe UI\', Ubuntu, \'Helvetica Neue\', Sans-Serif" font-size="11.5">'
            f'<tspan fill="{t["text"]}" font-weight="600">{safe_label}</tspan> '
            f'<tspan fill="{t["muted"]}">{pct:.2f}%</tspan></text>'
        )

    parts = [header, defs, frame, title, *segments, *legend, "</svg>", ""]
    return "\n".join(parts)


def main() -> None:
    custom_token = os.environ.get("GH_STATS_TOKEN", "").strip()
    include_private = bool(custom_token)
    token = custom_token or os.environ.get("GITHUB_TOKEN", "").strip() or None

    if not include_private:
        print("::warning::GH_STATS_TOKEN belum diisi; hanya membaca repositori publik.")

    repos = fetch_repos(token, include_private)
    mode_label = "public + private" if include_private else "public only"
    print(f"Total repos dipindai: {len(repos)} (mode: {mode_label})")

    top_langs = aggregate_languages(repos, token)
    print(f"Jumlah bahasa terdeteksi: {len(top_langs)}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DARK_SVG.write_text(render_svg(top_langs, "dark"), encoding="utf-8")
    LIGHT_SVG.write_text(render_svg(top_langs, "light"), encoding="utf-8")


if __name__ == "__main__":
    main()
