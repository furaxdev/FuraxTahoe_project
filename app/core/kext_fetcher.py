"""Downloads OpenCore + kexts from their official GitHub releases.

Real network calls to api.github.com and github.com, no vendored
binaries kept in this repo (see the project's README/roadmap for
the reasoning: a lean git history over working fully offline).

Uses the GitHub REST API's /releases/latest endpoint and selects the
RELEASE (not DEBUG) .zip asset by suffix rather than hardcoding file
names, since at least one of these projects (VoodooPS2Controller)
keeps its historical asset name after the repo itself was renamed.
"""
from __future__ import annotations

import json
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

GITHUB_API = "https://api.github.com/repos/{owner}/{repo}/releases/latest"
USER_AGENT = "FuraxTahoe-kext-fetcher"


@dataclass
class ReleaseAsset:
    owner: str
    repo: str
    tag: str
    asset_name: str
    download_url: str


class FetchError(RuntimeError):
    pass


# (owner, repo) pairs. VoodooPS2Controller's repo was renamed to
# "VoodooPS2" upstream but its release asset still starts with the
# old "VoodooPS2Controller-" prefix - fetch by repo name, not asset name.
SOURCES = [
    ("acidanthera", "OpenCorePkg"),
    ("acidanthera", "Lilu"),
    ("acidanthera", "VirtualSMC"),
    ("acidanthera", "WhateverGreen"),
    ("acidanthera", "AppleALC"),
    ("acidanthera", "VoodooPS2"),
    ("acidanthera", "IntelMausi"),
]

ProgressCallback = Callable[[str], None]


def _get_json(url: str) -> dict:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 403:
            # GitHub's unauthenticated API limit is 60 requests/hour.
            # This project makes 7 calls per fetch_all() run, so a few
            # retries in the same hour (e.g. while iterating during
            # development) can exhaust it - worth calling out
            # explicitly rather than leaving a bare "HTTP 403".
            raise FetchError(
                f"GitHub API rate limit likely exceeded (HTTP 403) for {url}. "
                f"Unauthenticated requests are capped at 60/hour; wait a bit "
                f"and try again."
            ) from exc
        raise FetchError(f"GitHub API error for {url}: HTTP {exc.code}") from exc
    except URLError as exc:
        raise FetchError(f"Network error reaching {url}: {exc.reason}") from exc


def resolve_latest_release(owner: str, repo: str) -> ReleaseAsset:
    """Finds the latest stable RELEASE .zip asset for a repo."""
    data = _get_json(GITHUB_API.format(owner=owner, repo=repo))
    tag = data.get("tag_name", "unknown")

    assets = data.get("assets", [])
    release_assets = [
        a for a in assets
        if a["name"].lower().endswith("-release.zip")
    ]
    if not release_assets:
        raise FetchError(f"No RELEASE .zip asset found for {owner}/{repo} ({tag})")

    asset = release_assets[0]
    return ReleaseAsset(
        owner=owner,
        repo=repo,
        tag=tag,
        asset_name=asset["name"],
        download_url=asset["browser_download_url"],
    )


def _download_file(url: str, dest: Path) -> None:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=60) as resp, open(dest, "wb") as fh:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
    except HTTPError as exc:
        raise FetchError(f"Download failed for {url}: HTTP {exc.code}") from exc
    except URLError as exc:
        raise FetchError(f"Network error downloading {url}: {exc.reason}") from exc


def fetch_all(cache_dir: Path, on_progress: ProgressCallback | None = None) -> dict[str, Path]:
    """Downloads and extracts every source into cache_dir/<repo>/.

    Returns a dict mapping repo name -> extracted directory path.
    Idempotent: skips re-downloading if the zip for that tag is
    already present.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    extracted: dict[str, Path] = {}

    for owner, repo in SOURCES:
        if on_progress:
            on_progress(f"Checking latest release for {owner}/{repo}…")

        release = resolve_latest_release(owner, repo)
        zip_path = cache_dir / f"{repo}-{release.tag}.zip"
        extract_dir = cache_dir / repo

        if not zip_path.exists():
            if on_progress:
                on_progress(f"Downloading {release.asset_name}…")
            _download_file(release.download_url, zip_path)
        elif on_progress:
            on_progress(f"{release.asset_name} already cached.")

        if extract_dir.exists():
            import shutil
            shutil.rmtree(extract_dir)
        extract_dir.mkdir(parents=True)

        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract_dir)

        extracted[repo] = extract_dir

    return extracted
