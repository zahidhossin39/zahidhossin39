#!/usr/bin/env python3
"""Fetch live GitHub contribution & pinned-repository stats via GraphQL.

Uses Python 3 stdlib only (no third-party packages required).
Supports:
  - Live GitHub GraphQL fetch via GITHUB_TOKEN / PROFILE_STATS_TOKEN
  - Offline normalization via --from-raw <graphql-json-path>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"
DEFAULT_LOGIN = "zahidhossin39"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
            weekday
          }
        }
      }
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          url
          stargazerCount
          primaryLanguage { name color }
          latestRelease { tagName }
          releases { totalCount }
          languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
            edges {
              size
              node { name color }
            }
          }
        }
      }
    }
  }
}
"""


def validate_graphql_payload(body: dict[str, Any], login: str) -> dict[str, Any]:
    """Fail fast on GraphQL errors or missing user data so CI never zeroes out stats."""
    if not isinstance(body, dict):
        raise RuntimeError("GitHub GraphQL returned a non-object response.")
    if body.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")
    user = (body.get("data") or {}).get("user")
    if not isinstance(user, dict) or not user:
        raise RuntimeError(f"GitHub GraphQL returned empty or null user for login '{login}'.")
    return body


def fetch_raw_graphql(login: str, token: str, max_attempts: int = 3) -> dict[str, Any]:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        req = urllib.request.Request(
            GRAPHQL_ENDPOINT,
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "zahidhossin39-profile-updater",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return validate_graphql_payload(body, login)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
            last_error = RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {detail}")
            if exc.code < 500 or attempt == max_attempts:
                raise last_error from exc
        except urllib.error.URLError as exc:
            last_error = RuntimeError(f"GitHub GraphQL network error: {exc}")
            if attempt == max_attempts:
                raise last_error from exc
        time.sleep(attempt * 2)
    raise last_error or RuntimeError("GitHub GraphQL request failed.")


def normalize_stats(raw: dict[str, Any], login: str = DEFAULT_LOGIN) -> dict[str, Any]:
    """Transform raw GraphQL JSON into a clean, resilient stats snapshot."""
    user = (raw.get("data") or {}).get("user") or {}
    cal = ((user.get("contributionsCollection") or {}).get("contributionCalendar")) or {}
    raw_weeks = cal.get("weeks") or []

    weekly_totals: list[dict[str, Any]] = []
    all_days: list[dict[str, Any]] = []

    for week in raw_weeks:
        days = week.get("contributionDays") or []
        if not days:
            continue
        w_sum = 0
        w_peak = 0
        w_start = str(days[0].get("date") or "")
        for d in days:
            cnt = max(0, int(d.get("contributionCount") or 0))
            dt = str(d.get("date") or "")
            w_sum += cnt
            if cnt > w_peak:
                w_peak = cnt
            all_days.append({"date": dt, "count": cnt})
        weekly_totals.append({"week_start": w_start, "total": w_sum, "max_day": w_peak})

    total_contribs = max(0, int(cal.get("totalContributions") or sum(d["count"] for d in all_days)))
    active_days = sum(1 for d in all_days if d["count"] > 0)
    peak_day = (
        max(all_days, key=lambda d: (d["count"], d["date"]))
        if all_days
        else {"date": "", "count": 0}
    )

    pinned_nodes = ((user.get("pinnedItems") or {}).get("nodes")) or []
    repos_by_name: dict[str, dict[str, Any]] = {}
    lang_totals: dict[str, dict[str, Any]] = {}
    total_pinned_releases = 0

    for node in pinned_nodes:
        if not isinstance(node, dict) or not node.get("name"):
            continue
        name = str(node["name"])
        rel_count = max(0, int(((node.get("releases") or {}).get("totalCount")) or 0))
        latest_tag = ((node.get("latestRelease") or {}).get("tagName")) or None
        stars = max(0, int(node.get("stargazerCount") or 0))
        total_pinned_releases += rel_count

        repos_by_name[name] = {
            "name": name,
            "stars": stars,
            "releases": rel_count,
            "latest_release": str(latest_tag) if latest_tag else None,
            "url": str(node.get("url") or f"https://github.com/{login}/{name}"),
        }

        edges = ((node.get("languages") or {}).get("edges")) or []
        for edge in edges:
            size = max(0, int(edge.get("size") or 0))
            lnode = edge.get("node") or {}
            lname = str(lnode.get("name") or "")
            if not lname or size <= 0:
                continue
            if lname not in lang_totals:
                lang_totals[lname] = {
                    "name": lname,
                    "bytes": 0,
                    "color": str(lnode.get("color") or "#8b949e"),
                }
            lang_totals[lname]["bytes"] += size

    sorted_langs = sorted(lang_totals.values(), key=lambda x: -int(x["bytes"]))

    return {
        "login": login,
        "contributions": {
            "total": total_contribs,
            "active_days": active_days,
            "peak_day": peak_day,
            "weeks": weekly_totals,
        },
        "summary": {
            "pinned_apps": len(repos_by_name) or 6,
            "pinned_releases": total_pinned_releases,
        },
        "repos": repos_by_name,
        "languages": sorted_langs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch or normalize GitHub profile stats.")
    parser.add_argument("--login", default=DEFAULT_LOGIN, help="GitHub username")
    parser.add_argument("--from-raw", type=Path, default=None, help="Normalize an existing raw GraphQL JSON file")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent / "stats.json",
        help="Output stats JSON path",
    )
    args = parser.parse_args()

    if args.from_raw:
        raw_bytes = args.from_raw.read_bytes()
        raw_text = (
            raw_bytes.decode("utf-16")
            if raw_bytes[:2] in (b"\xff\xfe", b"\xfe\xff")
            else raw_bytes.decode("utf-8-sig")
        )
        raw = json.loads(raw_text)
    else:
        token = os.environ.get("PROFILE_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
        if not token.strip():
            print("ERROR: Set PROFILE_STATS_TOKEN or GITHUB_TOKEN (or pass --from-raw).", file=sys.stderr)
            sys.exit(1)
        raw = fetch_raw_graphql(args.login, token.strip())

    stats = normalize_stats(raw, login=args.login)
    args.out.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(
        f"Wrote {args.out}: {stats['contributions']['total']} contribs, "
        f"{stats['contributions']['active_days']} active days, "
        f"{stats['summary']['pinned_releases']} pinned releases, "
        f"{len(stats['contributions']['weeks'])} weeks."
    )


if __name__ == "__main__":
    main()
