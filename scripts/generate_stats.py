#!/usr/bin/env python3
"""Generate self-hosted SVG GitHub statistics cards with zero external runtime dependencies."""

from __future__ import annotations

import html
import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = "aayushinamdeo31"
API_BASE = "https://api.github.com"

LANG_COLORS = {
    "JavaScript": "#F7DF1E",
    "Python": "#3B82F6",
    "HTML": "#E34F26",
    "CSS": "#38BDF8",
    "Jupyter Notebook": "#F59E0B",
    "Java": "#EA580C",
    "TypeScript": "#3178C6",
    "Shell": "#34D399",
}


def gh_get(path: str, token: str | None) -> dict | list:
    req = urllib.request.Request(f"{API_BASE}{path}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", f"{USERNAME}-profile-stats")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_svg(user: dict, repos: list[dict], lang_bytes: dict[str, int]) -> str:
    public_repos = user.get("public_repos", len(repos))
    followers = user.get("followers", 0)
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    total_forks = sum(r.get("forks_count", 0) for r in repos)
    created_year = (user.get("created_at") or "2018")[:4]
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]

    # Stacked bar segments
    bar_width = 376
    x_cursor = 0.0
    stacked_rects = []
    legend_rows = []

    for idx, (lang, count) in enumerate(top_langs):
        pct = (count / total_bytes) * 100
        seg_w = (count / total_bytes) * bar_width
        color = LANG_COLORS.get(lang, "#94A3B8")
        stacked_rects.append(
            f'<rect x="{x_cursor:.1f}" y="0" width="{max(seg_w, 2):.1f}" height="10" fill="{color}"/>'
        )
        x_cursor += seg_w

        row_y = idx * 24
        legend_rows.append(
            f'<g transform="translate(0, {row_y})">'
            f'<circle cx="5" cy="-4" r="4.5" fill="{color}"/>'
            f'<text x="18" y="0" fill="#EEECE5" font-size="12.5">{html.escape(lang)}</text>'
            f'<text x="376" y="0" text-anchor="end" fill="#848279" font-family="ui-monospace, monospace" font-size="12">{pct:.1f}%</text>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 220" width="900" height="220" role="img" aria-label="GitHub Stats and Top Languages for {USERNAME}">
  <defs>
    <clipPath id="langBarClip">
      <rect x="0" y="0" width="{bar_width}" height="10" rx="5"/>
    </clipPath>
  </defs>

  <!-- Left Card: GitHub Snapshot -->
  <rect x="0" y="0" width="438" height="220" rx="14" fill="#0C0E11" stroke="#EDEBE4" stroke-opacity="0.14"/>
  <text x="24" y="34" fill="#34D399" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700">GITHUB TELEMETRY · @{USERNAME}</text>
  <line x1="24" y1="48" x2="414" y2="48" stroke="#EDEBE4" stroke-opacity="0.10"/>

  <g transform="translate(24, 78)" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif">
    <text x="0" y="0" fill="#848279" font-size="12">Public Repositories</text>
    <text x="390" y="0" text-anchor="end" fill="#EEECE5" font-family="ui-monospace, monospace" font-size="14" font-weight="700">{public_repos}</text>

    <text x="0" y="30" fill="#848279" font-size="12">Total Stars Earned</text>
    <text x="390" y="30" text-anchor="end" fill="#FBBF24" font-family="ui-monospace, monospace" font-size="14" font-weight="700">{total_stars}</text>

    <text x="0" y="60" fill="#848279" font-size="12">Total Forks</text>
    <text x="390" y="60" text-anchor="end" fill="#EEECE5" font-family="ui-monospace, monospace" font-size="14" font-weight="700">{total_forks}</text>

    <text x="0" y="90" fill="#848279" font-size="12">Followers · Member Since</text>
    <text x="390" y="90" text-anchor="end" fill="#34D399" font-family="ui-monospace, monospace" font-size="13.5" font-weight="700">{followers} · {created_year}</text>
  </g>
  <text x="24" y="200" fill="#5D5B55" font-family="ui-monospace, monospace" font-size="10">Auto-synced via GitHub Actions · {updated}</text>

  <!-- Right Card: Top Languages -->
  <rect x="462" y="0" width="438" height="220" rx="14" fill="#0C0E11" stroke="#EDEBE4" stroke-opacity="0.14"/>
  <text x="486" y="34" fill="#34D399" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700">PUBLIC REPOSITORY LANGUAGES</text>
  <line x1="486" y1="48" x2="876" y2="48" stroke="#EDEBE4" stroke-opacity="0.10"/>

  <g transform="translate(486, 66)" clip-path="url(#langBarClip)">
    <rect x="0" y="0" width="{bar_width}" height="10" fill="#1C2129"/>
    {''.join(stacked_rects)}
  </g>

  <g transform="translate(486, 100)" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif">
    {''.join(legend_rows)}
  </g>
</svg>
"""


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or None
    user = gh_get(f"/users/{USERNAME}", token)
    repos = gh_get(f"/users/{USERNAME}/repos?per_page=100&type=owner", token)

    lang_bytes: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        langs = gh_get(f"/repos/{USERNAME}/{repo['name']}/languages", token)
        for lang, b in langs.items():
            lang_bytes[lang] = lang_bytes.get(lang, 0) + int(b)

    svg = build_svg(user, repos, lang_bytes)
    out_path = os.path.join(os.path.dirname(__file__), "..", "assets", "github-stats.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {out_path} ({len(repos)} repos, {len(lang_bytes)} languages)")


if __name__ == "__main__":
    main()
