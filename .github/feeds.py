"""Only public sources. Keep author information and private projects out of the profile."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
import json
import os
import re
import time
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

import activity

OWNER = "Fuya0"
BLOG = "https://fuya0.github.io/blog/"
REPOS = {"foodstage": "foodstage-combine", "dotodo": "dotodo", "esports": "esports"}
TZ = timezone(timedelta(hours=8))


def get(url):
    host = urlsplit(url).hostname
    headers = {"User-Agent": "Fuyao-public-profile/1"}
    if host == "api.github.com":
        headers["Accept"] = "application/vnd.github+json"
        if os.getenv("GITHUB_ACTIONS") and os.getenv("GH_TOKEN"):
            headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=18) as response:
                if urlsplit(response.url).hostname != host:
                    raise ValueError("Unexpected source")
                return response.read().decode()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def clean(s):
    s = "".join(c if c.isprintable() else " " for c in s)
    return " ".join(s.split())[:150]


class Archive(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag != "a" or "article-sort-item-title" not in attrs.get("class", "").split():
            return
        url = attrs.get("href", "")
        match = re.fullmatch(r"/blog/(\d{4}/\d\d/\d\d)/[\w./%~-]+/", url)
        if match and ".." not in url:
            stamp = date.fromisoformat(match[1].replace("/", "-"))
            self.current = dict(date=stamp.isoformat(), url=BLOG + url[6:], title="")

    def handle_data(self, text):
        if self.current is not None:
            self.current["title"] += text

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            item, self.current = self.current, None
            item["title"] = clean(item["title"])
            if item["title"]:
                self.items[item["url"]] = item


def posts():
    archive = Archive()
    archive.feed(get(BLOG + "archives/"))
    archive.close()
    if len(archive.items) < 3:
        raise ValueError("Unexpected blog archive format")
    return sorted(archive.items.values(), key=lambda item: item["date"], reverse=True)[:3]


def project(name):
    slug = REPOS[name]
    base = f"https://api.github.com/repos/{OWNER}/{slug}"
    repo = json.loads(get(base))
    if repo["private"] or repo["visibility"] != "public" or repo["full_name"] != f"{OWNER}/{slug}":
        raise ValueError("This project is no longer a public Fuya0 repository")
    entry = json.loads(get(base + "/commits?per_page=1"))[0]
    sha = entry["sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Bad commit identifier")
    commit = entry["commit"]
    when = datetime.fromisoformat(commit["committer"]["date"].replace("Z", "+00:00"))
    return dict(
        sha=sha,
        date=when.astimezone(TZ).date().isoformat(),
        subject=clean(commit["message"].partition("\n")[0]),
        forks=int(repo["forks_count"]),
        url=f"https://github.com/{OWNER}/{slug}/commit/{sha}",
    )


def calendar():
    os.environ["GITHUB_REPOSITORY_OWNER"] = OWNER
    for attempt in range(3):
        try:
            days = sorted(activity.fetch(), key=lambda row: row["date"])
            activity.draw(days, False)  # Validate the full year before replacing any assets.
            return days
        except (ValueError, OSError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def fetch():
    with ThreadPoolExecutor(4) as pool:
        blog = pool.submit(posts)
        days = pool.submit(calendar)
        projects = dict(zip(REPOS, pool.map(project, REPOS)))
        return dict(posts=blog.result(), days=days.result(), projects=projects)
