"""Regenerate the public profile and its theme-specific live artwork. Standard library only."""

from pathlib import Path
from xml.etree import ElementTree as ET
from html import escape as esc
import hashlib
import subprocess
import sys
import re
import unicodedata

import activity
import feeds
from feeds import BLOG, REPOS

ROOT = Path(__file__).resolve().parents[1]
CDN = "https://cdn.jsdelivr.net/gh/Fuya0/Fuya0@main/"
projects = list(REPOS) + ["fuya-engine"]
titles = ["FoodStage", "DoTodo", "Playbook", "Fuya-Engine"]
rows_static = [
    ["summit"],
    ["profile"],
    ["website", "mail"],
    ["projects"],
    projects[:2],
    projects[2:],
    ["paper"],
    ["doi"],
    ["calendar"],
    ["city"],
]
original_art = {"summit", "website", "mail", "projects", "city"}
names = ["news-" + str(i) for i in range(3)]
articles = ["post-" + str(i) for i in range(3)]
rows = (
    rows_static[:6]
    + [["updates"]]
    + [[k] for k in names]
    + [["blog"]]
    + [[k] for k in articles]
    + rows_static[6:]
)
dynamic = set(names + articles + ["updates", "blog", "calendar"])
out = ROOT / "art" / "plus"
email = "xijudeneihe@zju.edu.cn"
paper = "Regional mapping of soil Cd and associated risk assessment using multidimensional spatial context fusion network"
doi = "10.1016/j.jhazmat.2026.144602"
base_urls = dict(
    website=BLOG,
    mail="mailto:" + email,
    projects="https://github.com/Fuya0?tab=repositories",
    paper="https://www.sciencedirect.com/science/article/pii/S0304389426035831",
    doi="https://doi.org/" + doi,
    blog=BLOG + "archives/",
)
base_urls.update({k: "https://github.com/Fuya0/" + v for k, v in REPOS.items()})
counter = '<img height="23" alt="Profile views" src="https://komarev.com/ghpvc/?username=Fuya0&amp;label=Profile%20views&amp;color=7652cb&amp;style=flat-square">'

sans = "'Segoe UI',-apple-system,BlinkMacSystemFont,Arial,'Microsoft YaHei','PingFang SC',sans-serif"
mono = "'Cascadia Mono',Consolas,'Liberation Mono',monospace"


def txt(x, y, value, size, color, weight=400, font=sans, extra=""):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" font-size="{size}" font-weight="{weight}" {extra}>{esc(str(value))}</text>'


def path(d, fill, stroke, width, opacity=1, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" opacity="{opacity}" {extra}/>'


def rect(x, y, w, h, color, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'


def circle(x, y, r, color, opacity=1, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" opacity="{opacity}" {extra}/>'


def at(x, y, svg):
    return f'<g transform="translate({x} {y})">{svg}</g>'


def urlText(x, y, t, size, color):
    return txt(x, y, t, size, color, 500, sans, 'text-anchor="end"')


def asset(key, tag):
    return (ROOT / "art" if key in original_art else out) / f"{key}-{tag}.svg"


def static_info():
    # The visible biography and its text alternative always come from the same illustration.
    static = {}
    for row in rows:
        for key in row:
            if key not in dynamic:
                static[key] = ET.parse(asset(key, "day")).getroot().attrib["aria-label"]
    bio = static["profile"].split(" · ")[1].split(" / ")
    if len(bio) != 5:
        raise ValueError("Check the biography in profile-day.svg")
    return static, bio


def markup(alts, urls, files):
    def piece(k, number):
        def src(suffix):
            target = asset(k, suffix)
            public = CDN + target.relative_to(ROOT).as_posix()
            if target in files:
                public += "?v=" + hashlib.sha256(files[target]).hexdigest()[:12]
            return public

        media = [
            "(max-width: 650px) and (prefers-color-scheme: dark)",
            "(max-width: 650px)",
            "(prefers-color-scheme: dark)",
        ]
        tags = "".join(
            f'<source media="{cond}" srcset="{src(theme)}">'
            for cond, theme in zip(media, ["night-sm", "day-sm", "night"])
        )
        p = (
            "<picture>"
            + tags
            + f'<img align="middle" alt="{esc(alts[k])}" width="{100//number}%" src="{src("day")}"></picture>'
        )
        if k in names + articles:
            p = p.replace('align="middle"', 'align="top"')
        return '<a href="' + esc(urls[k]) + '">' + p + "</a>" if k in urls else p

    return (
        '<p align="center">'
        + "<br>".join("".join(piece(k, len(row)) for k in row) for row in rows)
        + "</p>"
    )


def text_version(alts, urls, bio):
    def anchor(k, label=None):
        return '<a href="' + esc(urls[k]) + '">' + esc(label or alts[k]) + "</a>"

    s = "<details><summary>文字版与项目链接</summary><ul>"
    s += "".join("<li>" + esc(t) + "</li>" for t in bio) + "</ul>"
    s += (
        "<p>"
        + " · ".join(anchor(k, n) for k, n in zip(projects[:3], titles))
        + " · Fuya-Engine（私有）</p>"
    )
    s += "<p>" + anchor("website", "个人网站与博客") + " · " + anchor("mail", "电子邮箱") + "</p>"
    for title, group in [("项目动态", names), ("最新博客", articles)]:
        s += (
            "<strong>"
            + title
            + "</strong><ul>"
            + "".join("<li>" + anchor(k) + "</li>" for k in group)
            + "</ul>"
        )
    s += (
        "<p>"
        + anchor("paper", paper)
        + "<br><i>Journal of Hazardous Materials</i> · 2026 · 144602 · "
        + anchor("doi", "doi:" + doi)
        + "</p>"
    )
    return s + "<p>" + anchor("calendar") + "</p></details>"


def generate(data):
    files = {}
    alts, bio = static_info()
    urls = dict(base_urls)
    # Handwritten summaries are tied to exact commits. A newer revision uses its own subject.
    written = {
        "fe236f5c476f24da13151cfeebf9ff700b9855d0": "调整美食街字体，优化餐厅导航",
        "97d89d3bde402c77c08254b02d61332d1c3cc716": "修复窗口启动、输入法定位和撤销恢复问题",
        "fe02fadf10ac7e3ca625e207fa8d8c2f9471611c": "同步选手配置、外设和照片",
    }
    labels = dict(zip(projects, titles))
    latest = sorted(data["projects"].items(), key=lambda kv: kv[1]["date"], reverse=True)
    assert set(data["projects"]) == set(projects[:3]) and len(data["posts"]) == 3
    for k, (project, info) in zip(names, latest):
        assert info["url"] == urls[project] + "/commit/" + info["sha"] and re.fullmatch(
            "[a-f0-9]{40}", info["sha"]
        )
        info["line"] = written.get(info["sha"], info.get("subject") or "查看最新提交 " + info["sha"][:7])
        urls[k] = info["url"]
        alts[k] = (
            labels[project]
            + " · "
            + info["date"]
            + " · "
            + info["line"]
            + (f" · {info['forks']} Fork" if info["forks"] else "")
        )
    for k, post in zip(articles, data["posts"]):
        assert post["url"].startswith(BLOG) and re.fullmatch(
            r"https://fuya0\.github\.io/blog/[\w%./~-]+/", post["url"]
        )
        urls[k] = post["url"]
        alts[k] = post["title"] + " · " + post["date"]
    days = data["days"]
    end = days[-1]["date"]
    urls["calendar"] = f"https://github.com/Fuya0?tab=overview&from={end[:4]}-01-01&to={end}"
    month = sum(d["count"] for d in days[-30:])
    alts.update(
        updates="项目动态",
        blog="最新博客 · 查看全部文章",
        calendar=f"贡献统计 · 最近 30 天共 {month} 次贡献 · "
        + re.search(r"<title>([^<]+)", activity.draw(days, False))[1],
    )

    def crop(text, em):
        units = 0
        for j, ch in enumerate(text):
            units += 1 if unicodedata.east_asian_width(ch) in "WFA" else 0.60
            if units > em:
                return text[: j - 1].rstrip() + "…"
        return text

    def render(dark, m):
        tag = ("night" if dark else "day") + ("-sm" if m else "")
        w, pad = (600, 28) if m else (1080, 46)
        bg, ink, body, muted, rule, accent = (
            ("#0b142d", "#f1f6ff", "#d9e4f8", "#b8c9e3", "#34476e", "#a8ceff")
            if dark
            else ("#ffffff", "#1c2845", "#283650", "#465777", "#d6deef", "#375db2")
        )
        colors = dict(
            zip(
                projects,
                (
                    ["#d0acff", "#59e3de", "#91bcff", "#ffbf76"]
                    if dark
                    else ["#7641b3", "#007a71", "#235bae", "#a24a13"]
                ),
            )
        )

        def emit(k, h, art):
            desc = esc(alts[k])
            svg = (
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" aria-label="{desc}"><title>{desc}</title>'
                + rect(-1, -1, w + 2, h + 2, bg)
                + art
                + "</svg>"
            )
            ET.fromstring(svg)
            assert not re.search(r'<script|(?:src|href)="https?:', svg)
            files[asset(k, tag)] = svg.encode("utf8")

        def heading(title, icon, right, y=56):
            f = 27 if m else 25
            return (
                txt(pad, y, icon, f - 1, ink, 400, "'Segoe UI Emoji','Apple Color Emoji',sans-serif")
                + txt(pad + 40, y, title, f, ink, 650)
                + path(f"M{pad+58+len(title)*f} {y-9}H{right}", "none", rule, 1.3)
            )

        def arrow(y):
            return at(
                w - pad - 18,
                y - 9,
                path(
                    "M1 17L17 1M4 1H17V14",
                    "none",
                    accent,
                    2,
                    1,
                    'stroke-linejoin="round" stroke-linecap="round"',
                ),
            )

        def date_label(stamp, y):
            return txt(
                w - pad - 40,
                y,
                stamp.replace("-", "."),
                19 if m else 17,
                muted,
                400,
                mono,
                'text-anchor="end"',
            )

        emit("updates", 83, heading("项目动态", "🔧", w - pad))
        for i, (k, (project, info)) in enumerate(zip(names, latest)):
            h = 89 if m else 58
            col = colors[project]
            y = 25 if m else h // 2
            # The commit nodes use the same ink as the corresponding project's illustration.
            art = path(f"M{pad+12} {y if i==0 else 0}V{y if i==2 else h}", "none", rule, 2.3)
            art += (
                circle(pad + 12, y, 11, bg)
                + circle(pad + 12, y, 7, bg, 1, f'stroke="{col}" stroke-width="2.4"')
                + circle(pad + 12, y, 3.4, col)
            )
            art += txt(pad + 42, y + 7, labels[project], 23 if m else 21, col, 650)
            art += date_label(info["date"], y + 6) + arrow(y)
            if info["forks"]:
                art += txt(
                    w - pad - 171 if m else w - pad - 199,
                    y + 6,
                    str(info["forks"]) + " Fork",
                    17,
                    muted,
                    500,
                    mono,
                    'text-anchor="end"',
                )
            art += txt(
                pad + (42 if m else 205),
                y + (43 if m else 7),
                crop(info["line"], 21 if m or info["forks"] else 27),
                22 if m else 19.5,
                body,
                400,
            )
            emit(k, h, art)
        emit(
            "blog",
            83,
            heading("最新博客", "📝", w - pad - (154 if m else 133))
            + urlText(w - pad, 55, "全部文章 ↗", 21 if m else 18, accent),
        )
        for i, (k, post) in enumerate(zip(articles, data["posts"])):
            h = 90 if m else 60
            y = 24 if m else h // 2
            art = at(
                pad + 2,
                y - 13,
                path(
                    "M2 2Q2 0 4 0H15L22 7V24Q22 26 20 26H4Q2 26 2 24ZM15 0V7H22M7 13H17M7 18H14",
                    "none",
                    accent,
                    1.9,
                    1,
                    'stroke-linecap="round" stroke-linejoin="round"',
                ),
            )
            art += txt(
                pad + 42, y + 8, crop(post["title"], 20.2 if m else 36), 23 if m else 20.5, ink, 550
            )
            art += arrow(y)
            if m:
                art += txt(pad + 42, y + 41, post["date"].replace("-", "."), 19, muted, 400, mono)
            else:
                art += date_label(post["date"], y + 6)
            if i != 2:
                art += path(f"M{pad+42} {h-1}H{w-pad}", "none", rule, 1, 0.7)
            emit(k, h, art)
        chart = activity.panel(activity.draw(days, m), m, dark)
        inner = chart[chart.index("<svg x=") : -len("</svg>")]
        # Avoid double-counting. The short window is clearly labelled next to the year view.
        recent = f"近 30 天 · {month} 次贡献"
        label = urlText(w - pad, 27, recent, 20 if m else 18, accent)
        graph = ""
        if not m:
            counts = [r["count"] for r in days[-30:]]
            peak = max(max(counts), 1)
            for i, v in enumerate(counts):
                height = 3 + round(25 * v / peak)
                graph += rect(
                    w - pad - 355 + i * 5.25, 31 - height, 3.6, height, accent if v else rule, 1.8
                )
        emit(
            "calendar",
            359 if m else 330,
            heading("贡献统计", "📊", w - pad - (213 if m else 378), 28) + label + graph + inner,
        )

    for dark in (True, False):
        for m in (True, False):
            render(dark, m)
    body = markup(alts, urls, files)
    readme = (
        body + '\n\n<p align="center">' + counter + "</p>\n\n" + text_version(alts, urls, bio) + "\n"
    )
    if len(files) != 36 or body.count("<picture>") != 21 or body.count("<a href=") != 16:
        raise ValueError("Incomplete profile")
    return readme, files


def publish_files(data):
    readme, files = generate(data)
    for target, content in files.items():
        target.write_bytes(content)
    (ROOT / "README.md").write_bytes(readme.encode("utf8"))
    print("Refreshed three public repositories, three articles and the contribution calendar.")


def pin_assets():
    """Point each live image at its last committed revision, even if an edge caches @main."""
    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf8")
    prefix = CDN.split("@main/")[0] + "@"
    pattern = re.escape(prefix) + r"(?:main|[a-f0-9]{40})/(art/plus/[a-z0-9-]+\.svg)(?:\?v=[0-9a-f]{12})?"
    targets = {
        asset(key, tag).relative_to(ROOT).as_posix()
        for key in dynamic
        for tag in ("day", "night", "day-sm", "night-sm")
    }
    if git("diff", "--name-only", "HEAD", "--", *sorted(targets)):
        raise ValueError("Commit live art before resolving its revision.")
    revisions = {}

    def resolve(match):
        path = match[1]
        if path not in targets:
            return match[0]
        rev = git("log", "-1", "--no-renames", "--format=%H", "--", path)
        if not re.fullmatch("[0-9a-f]{40}", rev):
            raise ValueError("No committed revision for " + path)
        revisions[path] = rev
        return prefix + rev + "/" + path

    result = re.sub(pattern, resolve, text)
    if set(revisions) != targets:
        raise ValueError("Incomplete dynamic image links")
    readme.write_bytes(result.encode("utf8"))
    print(f"Pinned {len(revisions)} live images to their committed versions.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--pin"]:
        pin_assets()
    elif not sys.argv[1:]:
        publish_files(feeds.fetch())
    else:
        raise SystemExit("Usage: python .github/home.py [--pin]")
