"""Regenerate the public profile and its theme-specific live artwork. Standard library only."""

from pathlib import Path
from xml.etree import ElementTree as ET
from html import escape as esc
import hashlib
import subprocess
import sys
import re

import activity
import feeds
from feeds import BLOG

ROOT = Path(__file__).resolve().parents[1]
CDN = "https://cdn.jsdelivr.net/gh/Fuya0/Fuya0@main/"
# The notes share one Git revision. Avoid stale @main image responses on Camo.
art_revision = subprocess.check_output(
    ["git", "-C", str(ROOT), "log", "-1", "--format=%H", "--", "art/notes"], text=True
).strip()
if not re.fullmatch("[a-f0-9]{40}", art_revision):
    raise ValueError("The notes artwork is missing from the checkout.")
NOTES = CDN.replace("@main/", "@" + art_revision + "/") + "art/notes/"
REPOS = {"foodstage": "foodstage-combine", "dotodo": "dotodo", "esports": "esports"}
projects = list(REPOS) + ["fuya-engine"]
titles = ["FoodStage", "DoTodo", "Playbook", "Fuya-Engine"]
rows = [
    ["summit"],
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
dynamic = {"calendar"}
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


def urlText(x, y, t, size, color):
    return txt(x, y, t, size, color, 500, sans, 'text-anchor="end"')


def asset(key, tag):
    return (ROOT / "art" if key in original_art else out) / f"{key}-{tag}.svg"


# Native text stays selectable in the profile and in mobile browsers.
bio = [
    ("🌱", "持续学习中，探索技术的无限可能", "持续学习中", BLOG),
    ("🔍", "关注交互体验，也好奇底层原理", "交互体验", base_urls["foodstage"]),
    ("💡", "喜欢把脑海里的点子变成能用的产品", "能用的产品", base_urls["dotodo"]),
    ("💻", "当前方向：全栈开发 & 开源项目", "开源项目", base_urls["projects"]),
]
technologies = [
    ["ts", "TypeScript", "https://www.typescriptlang.org/"],
    ["js", "JavaScript", "https://developer.mozilla.org/zh-CN/docs/Web/JavaScript"],
    ["python", "Python", "https://www.python.org/"],
    ["cpp", "C++", "https://isocpp.org/"],
    ["react", "React", "https://react.dev/"],
    ["node", "Node.js", "https://nodejs.org/"],
    ["three", "Three.js", "https://threejs.org/"],
    ["electron", "Electron", "https://www.electronjs.org/"],
    ["vite", "Vite", "https://vite.dev/"],
    ["git", "Git", "https://git-scm.com/"],
]


def link(url, label):
    return '<a href="' + esc(url) + '">' + label + "</a>"


def icon(key, w, h=None, align="middle"):
    return f'<img alt="" width="{w}" height="{h or w}" align="{align}" src="{NOTES}{key}.svg">'


def intro():
    figure = link(
        base_urls["projects"],
        f'<picture><source media="(max-width: 1200px)" srcset="{NOTES}mini.svg"><img align="right" alt="Fuyao · 查看公开项目" src="{NOTES}studio.svg"></picture>',
    )
    about = "<dl><dd>" + figure + "<h3>" + icon("about", 27) + " 关于我</h3>"
    for symbol, text, phrase, url in bio:
        about += "<p>" + symbol + "&nbsp; " + esc(text).replace(phrase, link(url, phrase)) + "</p>"
    stack = "<h3>" + icon("stack", 27) + " 技术栈</h3>"
    parts = [
        link(url, "<kbd>" + icon(k, 21) + "&nbsp;" + esc(label) + "</kbd>")
        for k, label, url in technologies
    ]
    stack += "<p>" + " &nbsp; ".join(parts) + "</p>"
    return about + stack + "</dd></dl>"


def category(title, index):
    if re.search(r"面经|一面|二面|三面|面试|终面|复试|初面", title, re.I):
        return "interview", "面试复盘"
    if re.search(r"实习|入职|职场", title):
        return "intern", "实习记录"
    if re.search(r"异步|事件循环|JavaScript|Promise", title, re.I):
        return "async", "JavaScript"
    return ("intern", "async", "interview")[index % 3], "学习笔记"


def blog_section(posts):
    if len(posts) != 3:
        raise ValueError("Expected three posts")
    archive = link(BLOG + "archives/", "全部文章 ↗︎")
    s = "<br>\n\n<dl><dd><h3>" + icon("journal", 27) + " 最新博客 &nbsp; <sub>" + archive + "</sub></h3>"
    for i, post in enumerate(posts):
        url = post["url"]
        if not re.fullmatch(r"https://fuya0\.github\.io/blog/[\w%./~-]+/", url) or ".." in url:
            raise ValueError("Unexpected blog URL")
        title = post["title"]
        cover, label = category(title, i)
        thumbnail = icon(cover, 86, 53, "left")
        s += "<p>" + link(url, thumbnail + "<strong>" + esc(title) + "</strong>") + "<br>"
        s += (
            "<sub>"
            + post["date"].replace("-", ".")
            + " &nbsp; · &nbsp; "
            + label
            + "</sub>"
            + '</p><br clear="left">'
        )
    return s + "</dd></dl>"


def static_info():
    return {
        key: ET.parse(asset(key, "day")).getroot().attrib["aria-label"]
        for row in rows
        for key in row
        if key not in dynamic
    }


def markup(alts, urls, files, posts):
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
        return '<a href="' + esc(urls[k]) + '">' + p + "</a>" if k in urls else p

    def pictures(group):
        return (
            '<p align="center">'
            + "<br>".join("".join(piece(k, len(row)) for k in row) for row in group)
            + "</p>"
        )

    return "\n\n".join(
        [pictures(rows[:1]), intro(), pictures(rows[1:5]), blog_section(posts), pictures(rows[5:])]
    )


def text_version(alts, urls):
    s = "<details><summary>项目与论文文字链接</summary><p>"
    s += (
        " · ".join(link(urls[k], n) for k, n in zip(projects[:3], titles)) + " · Fuya-Engine（私有）</p>"
    )
    s += "<p>" + link(urls["website"], "个人网站与博客") + " · " + link(urls["mail"], email) + "</p>"
    s += (
        "<p>"
        + link(urls["paper"], paper)
        + "<br><i>Journal of Hazardous Materials</i> · 2026 · 144602 · "
        + link(urls["doi"], "doi:" + doi)
        + "</p>"
    )
    return s + "<p>" + link(urls["calendar"], alts["calendar"]) + "</p></details>"


def generate(data):
    files = {}
    alts = static_info()
    urls = dict(base_urls)
    days = data["days"]
    end = days[-1]["date"]
    urls["calendar"] = f"https://github.com/Fuya0?tab=overview&from={end[:4]}-01-01&to={end}"
    month = sum(d["count"] for d in days[-30:])
    alts.update(
        calendar=f"贡献统计 · 最近 30 天共 {month} 次贡献 · "
        + re.search(r"<title>([^<]+)", activity.draw(days, False))[1],
    )

    def render(dark, m):
        tag = ("night" if dark else "day") + ("-sm" if m else "")
        w, pad = (600, 28) if m else (1080, 46)
        bg, ink, body, muted, rule, accent = (
            ("#0b142d", "#f1f6ff", "#d9e4f8", "#b8c9e3", "#34476e", "#a8ceff")
            if dark
            else ("#ffffff", "#1c2845", "#283650", "#465777", "#d6deef", "#375db2")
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
    body = markup(alts, urls, files, data["posts"])
    readme = body + '\n\n<p align="center">' + counter + "</p>\n\n" + text_version(alts, urls) + "\n"
    if len(files) != 4 or body.count("<picture>") != 13 or body.count("<a href=") != 28:
        raise ValueError("Incomplete profile")
    return readme, files


def publish_files(data):
    readme, files = generate(data)
    for target, content in files.items():
        target.write_bytes(content)
    (ROOT / "README.md").write_bytes(readme.encode("utf8"))
    print("Refreshed three articles and the contribution calendar.")


def pin_assets():
    """Point each live image at its last committed revision, even if an edge caches @main."""

    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf8")
    prefix = CDN.split("@main/")[0] + "@"
    pattern = (
        re.escape(prefix) + r"(?:main|[a-f0-9]{40})/(art/plus/[a-z0-9-]+\.svg)(?:\?v=[0-9a-f]{12})?"
    )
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
