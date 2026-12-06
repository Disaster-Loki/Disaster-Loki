#!/usr/bin/env python3
"""
Fetch live GitHub profile telemetry for Disaster-Loki and regenerate
assets/github-telemetry.svg (Balanced Dark Slate & Crimson Accent UI) + README repo markers.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Disaster-Loki")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

ROOT_DIR = Path(__file__).resolve().parent.parent
SVG_OUT = ROOT_DIR / "assets" / "github-telemetry.svg"
README_PATH = ROOT_DIR / "README.md"

FALLBACK_USER = {
    "public_repos": 21,
    "followers": 13,
    "following": 21,
}
FALLBACK_LANGS = [
    ("C", 6),
    ("Java", 4),
    ("C++", 2),
    ("PHP", 2),
    ("JavaScript", 2),
    ("TypeScript", 1),
    ("Python", 1),
    ("CSS", 1),
    ("HTML", 1),
]
FALLBACK_STARS = 8

# High-contrast, clean palette (Crimson accent + clean slate/silver neutrals)
PALETTE = [
    "#EF4444",  # Crimson Red
    "#F8FAFC",  # Crisp White
    "#94A3B8",  # Cool Slate
    "#B91C1C",  # Deep Red
    "#64748B",  # Muted Slate
    "#475569",  # Dark Slate
]


def fetch_json(url: str) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Disaster-Loki-Profile-Updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_stats() -> dict:
    try:
        user = fetch_json(f"https://api.github.com/users/{USERNAME}")
        repos: list[dict] = []
        page = 1
        while True:
            batch = fetch_json(
                f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&page={page}"
            )
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1

        public_repos = int(user.get("public_repos", len(repos)))
        followers = int(user.get("followers", 0))
        total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
        lang_counts: dict[str, int] = {}
        for r in repos:
            lang = r.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + 1
        sorted_langs = sorted(lang_counts.items(), key=lambda x: (-x[1], x[0]))
        return {
            "public_repos": public_repos,
            "followers": followers,
            "total_stars": total_stars,
            "langs": sorted_langs,
            "source": "live",
        }
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        print(f"[warn] GitHub API unavailable ({exc}); using fallback snapshot.", file=sys.stderr)
        return {
            "public_repos": FALLBACK_USER["public_repos"],
            "followers": FALLBACK_USER["followers"],
            "total_stars": FALLBACK_STARS,
            "langs": FALLBACK_LANGS,
            "source": "fallback",
        }


def build_svg(stats: dict) -> str:
    now_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    public_repos = stats["public_repos"]
    total_stars = stats["total_stars"]
    followers = stats["followers"]
    langs: list[tuple[str, int]] = stats["langs"] or [("C", 1)]

    total_lang_repos = sum(c for _, c in langs) or 1
    top_langs = langs[:5]
    others_count = sum(c for _, c in langs[5:])
    if others_count > 0:
        top_langs.append(("Other", others_count))

    top_lang_name = html.escape(top_langs[0][0])

    bar_x = 42.0
    bar_total_w = 1116.0
    bar_rects = []
    legend_items = []

    cursor_x = bar_x
    for idx, (lang_name, count) in enumerate(top_langs):
        pct = (count / total_lang_repos) * 100.0
        seg_w = (count / total_lang_repos) * bar_total_w
        if idx == len(top_langs) - 1:
            seg_w = max(0.0, (bar_x + bar_total_w) - cursor_x)
        color = PALETTE[idx % len(PALETTE)]
        safe_name = html.escape(lang_name)

        bar_rects.append(
            f'<rect x="{cursor_x:.1f}" y="220" width="{max(seg_w - 2, 2):.1f}" height="10" rx="2" fill="{color}"/>'
        )
        cursor_x += seg_w

        lx = 42 + idx * 186
        legend_items.append(
            f'<g transform="translate({lx}, 252)">'
            f'<rect x="0" y="2" width="11" height="11" rx="2" fill="{color}"/>'
            f'<text x="18" y="12" class="mono" font-size="14" fill="#E2E8F0">{safe_name} '
            f'<tspan fill="#94A3B8">{pct:.1f}%</tspan></text>'
            f"</g>"
        )

    return f"""<svg width="100%" viewBox="0 0 1200 306" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub Telemetry for Disaster-Loki — {public_repos} Public Repositories">
  <defs>
    <linearGradient id="telBg" x1="0" y1="0" x2="1200" y2="306" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0B0E14"/>
      <stop offset="100%" stop-color="#0E1219"/>
    </linearGradient>
    <linearGradient id="kpiFeatured" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#191116"/>
      <stop offset="100%" stop-color="#141820"/>
    </linearGradient>
    <style>
      .mono {{ font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, Menlo, monospace; }}
      .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    </style>
  </defs>

  <!-- Outer Card -->
  <rect x="1.5" y="1.5" width="1197" height="303" rx="8" fill="url(#telBg)" stroke="#30363D" stroke-width="1.5"/>

  <!-- Top Telemetry Bar (+2px) -->
  <circle cx="30" cy="28" r="4.5" fill="#EF4444">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="46" y="33" class="mono" font-size="14" font-weight="700" letter-spacing="1.4" fill="#F8FAFC">
    LIVE TELEMETRY // <tspan fill="#94A3B8">@{html.escape(USERNAME.upper())}</tspan>
  </text>
  <text x="1170" y="33" text-anchor="end" class="mono" font-size="13" letter-spacing="0.8" fill="#94A3B8">
    AUTO-SYNC ACTIVE  <tspan fill="#475569">|</tspan>  UPDATED: {now_str}
  </text>
  <line x1="24" y1="48" x2="1176" y2="48" stroke="#262C36" stroke-width="1"/>

  <!-- KPI 1: PUBLIC REPOSITORIES (+2px) -->
  <g transform="translate(24, 66)">
    <rect width="276" height="118" rx="6" fill="url(#kpiFeatured)" stroke="#DC2626" stroke-opacity="0.7" stroke-width="1.4"/>
    <rect width="276" height="3" rx="1" fill="#EF4444"/>
    <text x="18" y="30" class="mono" font-size="13" font-weight="700" letter-spacing="1.2" fill="#FCA5A5">PUBLIC REPOSITORIES</text>
    <text x="18" y="82" class="sans" font-size="48" font-weight="800" fill="#F8FAFC">{public_repos}</text>
    <rect x="134" y="56" width="124" height="24" rx="4" fill="#231217" stroke="#7F1D1D" stroke-width="1"/>
    <circle cx="147" cy="68" r="3.5" fill="#EF4444">
      <animate attributeName="opacity" values="1;0.3;1" dur="1.6s" repeatCount="indefinite"/>
    </circle>
    <text x="158" y="72" class="mono" font-size="11.5" font-weight="700" fill="#FCA5A5">AUTO-SYNCED</text>
    <text x="18" y="106" class="sans" font-size="13.5" fill="#94A3B8">Auto-updates on new repos</text>
  </g>

  <!-- KPI 2: TOTAL STARS (+2px) -->
  <g transform="translate(316, 66)">
    <rect width="276" height="118" rx="6" fill="#141820" stroke="#262C36" stroke-width="1.2"/>
    <text x="18" y="30" class="mono" font-size="13" font-weight="700" letter-spacing="1.2" fill="#94A3B8">TOTAL STARS</text>
    <text x="18" y="82" class="sans" font-size="48" font-weight="800" fill="#F8FAFC">{total_stars}</text>
    <text x="18" y="106" class="sans" font-size="13.5" fill="#94A3B8">Across public repositories</text>
  </g>

  <!-- KPI 3: FOLLOWERS (+2px) -->
  <g transform="translate(608, 66)">
    <rect width="276" height="118" rx="6" fill="#141820" stroke="#262C36" stroke-width="1.2"/>
    <text x="18" y="30" class="mono" font-size="13" font-weight="700" letter-spacing="1.2" fill="#94A3B8">GITHUB FOLLOWERS</text>
    <text x="18" y="82" class="sans" font-size="48" font-weight="800" fill="#F8FAFC">{followers}</text>
    <text x="18" y="106" class="sans" font-size="13.5" fill="#94A3B8">Developer community</text>
  </g>

  <!-- KPI 4: PRIMARY LANGUAGE (+2px) -->
  <g transform="translate(900, 66)">
    <rect width="276" height="118" rx="6" fill="#141820" stroke="#262C36" stroke-width="1.2"/>
    <text x="18" y="30" class="mono" font-size="13" font-weight="700" letter-spacing="1.2" fill="#94A3B8">TOP REPO LANGUAGE</text>
    <text x="18" y="80" class="sans" font-size="40" font-weight="800" fill="#F8FAFC">{top_lang_name}</text>
    <text x="18" y="106" class="sans" font-size="13.5" fill="#94A3B8">{len(langs)} active languages</text>
  </g>

  <!-- Language Distribution Bar (+2px) -->
  <text x="42" y="210" class="mono" font-size="13.5" font-weight="700" letter-spacing="1.2" fill="#CBD5E1">
    REPOSITORY LANGUAGE DISTRIBUTION
  </text>
  <rect x="42" y="224" width="1116" height="11" rx="2" fill="#212630"/>
  {"".join(bar_rects).replace('y="220"', 'y="224"').replace('height="10"', 'height="11"')}
  <rect x="42" y="224" width="84" height="11" rx="2" fill="#FFFFFF" opacity="0.14">
    <animate attributeName="x" values="42;1074;42" dur="7s" repeatCount="indefinite"/>
  </rect>
  {"".join(legend_items)}
</svg>
"""


def update_readme_marker(public_repos: int) -> None:
    if not README_PATH.exists():
        return
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(<!-- PUBLIC_REPOS_START -->).*?(<!-- PUBLIC_REPOS_END -->)",
        re.DOTALL,
    )
    replacement = f"\\1<strong>{public_repos} Public Repositories</strong>\\2"
    new_content, count = pattern.subn(replacement, content)
    if count > 0 and new_content != content:
        README_PATH.write_text(new_content, encoding="utf-8")


def main() -> int:
    stats = collect_stats()
    SVG_OUT.parent.mkdir(parents=True, exist_ok=True)
    SVG_OUT.write_text(build_svg(stats), encoding="utf-8")
    update_readme_marker(stats["public_repos"])
    print(
        f"[update_stats] source={stats['source']} public_repos={stats['public_repos']} "
        f"stars={stats['total_stars']} followers={stats['followers']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
