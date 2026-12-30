"""Regenerate the public profile and its theme-specific live artwork. Standard library only."""

from pathlib import Path
from xml.etree import ElementTree as ET
from html import escape as esc
import subprocess
import sys
import re

import activity
import feeds
from feeds import BLOG, BLOG_BASES

ROOT = Path(__file__).resolve().parents[1]
CDN = "https://cdn.jsdelivr.net/gh/Fuya0/Fuya0@main/"

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def artwork(folder, pattern="*"):
    """Use the last change to the artwork so image proxies see the right revision."""
    rev = git("log", "-1", "--format=%H", "--", f"{folder}/{pattern}")
    if not re.fullmatch("[a-f0-9]{40}", rev):
        raise ValueError("Missing artwork in " + folder)
    return CDN.replace("@main/", "@" + rev + "/") + folder + "/"


NOTES = artwork("art/notes")
BADGES = artwork("art/native", "badge-*.svg")
REPOS = {"mdcf-net": "MDCF-Net", "dotodo": "dotodo", "esports": "esports", "fuya-engine": "Fuya-Engine"}
# A project without an entry in REPOS is shown as private and has no link.
projects = [
    ("mdcf-net", "MDCF-Net", "土壤重金属预测", "Python · PyTorch · Rasterio"),
    ("dotodo", "DoTodo", "桌面清单", "JavaScript · Electron"),
    ("esports", "Playbook", "电竞宝典", "JavaScript · Python"),
    ("fuya-engine", "Fuya-Engine", "游戏引擎", "C++20 · Direct3D 11 · CMake"),
]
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

bio = [
    "🌱 持续学习中，探索技术的无限可能",
    "🔍 关注交互体验，也好奇底层原理",
    "💡 喜欢把脑海里的点子变成能用的产品",
    "💻 当前方向：全栈开发 & 开源项目",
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


def picture(src, attrs, alt="", breakpoint=650):
    """Use the theme and viewport to pick the art. Keep all section text in HTML."""
    narrow = f"(max-width: {breakpoint}px)"
    dark = "(prefers-color-scheme: dark)"
    # GitHub replaces the entire media condition when forcing a color scheme.
    # Match width first. The compact SVG follows the embedding page's color scheme.
    sources = (
        f'<source media="{narrow}" srcset="{src}-auto-sm.svg">'
        f'<source media="{dark}" srcset="{src}-night.svg">'
    )
    return f'<picture>{sources}<img {attrs} alt="{esc(alt)}" src="{src}-day.svg"></picture>'


def banner(key, width, alt):
    folder = CDN + "art/" if key == "plus/calendar" else artwork("art", f"{key}-*.svg")
    return picture(folder + key, f'align="middle" width="{width}%"', alt)


def heading(symbol, title, extra="", cell=False):
    # The table's built-in padding is slightly smaller than the section inset.
    inset = "&#8202;" if cell else ""
    suffix = " &nbsp; <sub><sup>" + extra + "</sup></sub>" if extra else ""
    return f"<h2>{inset}{symbol} {title}{suffix}</h2>"


def centered(content):
    return '<p align="center">' + content + "</p>"


def intro():
    left = heading("👋", "关于我", cell=True) + "".join("<p>" + esc(s) + "</p>" for s in bio)
    right = heading("🛠️", "技术栈", cell=True)
    badges = [
        link(url, f'<img src="{BADGES}badge-{key}.svg" height="22" alt="{esc(label)}" align="middle">')
        for key, label, url in technologies
    ]
    for row in [badges[:4], badges[4:7], badges[7:]]:
        right += centered(" ".join(row))
    return (
        '<table><tr><td width="50%" valign="top">' + left
        + '</td><td width="920" valign="top">' + right + "</td></tr></table>"
    )


def project_section():
    archive = link(base_urls["projects"], "全部项目 ↗︎")
    body = "<dl><dd>" + heading("🚀", "精选项目", archive) + "</dd></dl>\n\n<table>"
    for index, (key, title, label, tools) in enumerate(projects):
        if index % 2 == 0:
            body += "<tbody><tr>"
        art = artwork("art/native", f"{key}-*.svg")
        image = picture(art + key, 'align="left"', breakpoint=1199)
        name = "<strong>" + esc(title) + "</strong>"
        if key in REPOS:
            image = link(base_urls[key], image)
            name = link(base_urls[key], name)
        else:
            label = "🔒 " + label
        width = "50%" if index % 2 == 0 else "920"
        body += (
            f'<td valign="top" width="{width}"><dl><dd>{image}</dd></dl>'
            f"<h3>{name} &nbsp; <kbd>{esc(label)}</kbd></h3><p><code>{esc(tools)}</code></p></td>"
        )
        if index % 2 == 1 or index == len(projects) - 1:
            body += "</tr></tbody>"
    return body + "</table>"


def publication():
    return (
        "<dl><dd>" + heading("📚", "发表论文") + "<p>" + link(base_urls["paper"], paper)
        + "</p><p><em>Journal of Hazardous Materials</em> · 2026 · 144602 &nbsp; "
        + link(base_urls["doi"], "doi:" + doi) + "</p></dd></dl>"
    )


def category(title, index):
    if re.search(r"面经|一面|二面|三面|面试|终面|复试|初面", title, re.I):
        return "interview", "面试复盘"
    if re.search(r"实习|入职|职场", title):
        return "intern", "实习记录"
    if re.search(r"异步|事件循环|JavaScript|Promise", title, re.I):
        return "async", "JavaScript"
    return ("intern", "async", "interview")[index % 3], "学习笔记"


def blog_base(url):
    for base in BLOG_BASES:
        if url.startswith(base) and ".." not in url and re.fullmatch(
            r"\d{4}/\d\d/\d\d/[\w%./~-]+/", url[len(base):]
        ):
            return base
    raise ValueError("Unexpected blog URL")


def blog_section(posts):
    if len(posts) != 3:
        raise ValueError("Expected three posts")
    base = blog_base(posts[0]["url"])
    archive = link(base + "archives/", "全部文章 ↗︎")
    s = "<br>\n\n<dl><dd>" + heading("📝", "最新博客", archive)
    for i, post in enumerate(posts):
        url = post["url"]
        if blog_base(url) != base:
            raise ValueError("Unexpected blog URL")
        title = post["title"]
        cover, label = category(title, i)
        thumbnail = f'<img alt="" width="86" height="53" align="left" src="{NOTES}{cover}.svg">'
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


def compact_calendar(chart):
    # Reuse the desktop light palette, without duplicating the animated chart.
    rules = "".join(
        f'[fill="{color}"]{{fill:{light}}}' for color, light in activity.DAY_COLORS.items()
    )
    style = "<style>@media(prefers-color-scheme:light){" + rules + "}</style>"
    return chart.replace("</svg>", style + "</svg>")


CALENDAR_VARIANTS = ("day", "night", "auto-sm")


def contributions(days):
    chart = activity.draw(days, False)
    variants = {
        "day": activity.themed(chart, False),
        "night": chart,
        "auto-sm": compact_calendar(activity.draw(days, True)),
    }
    files = {}
    for tag, svg in variants.items():
        if re.search(r'<script|(?:src|href)="https?:', svg):
            raise ValueError("Unexpected external calendar content")
        ET.fromstring(svg)
        files[ROOT / "art" / "plus" / f"calendar-{tag}.svg"] = svg.encode("utf8")
    end = days[-1]["date"]
    url = f"https://github.com/Fuya0?tab=overview&from={end[:4]}-01-01&to={end}"
    recent = sum(day["count"] for day in days[-30:])
    label = f"最近 30 天共 {recent} 次贡献"
    alt = "贡献统计 · " + label + " · " + ET.fromstring(chart).attrib["aria-label"]
    title = heading("📊", "贡献统计", link(url, label))
    graph = link(url, banner("plus/calendar", 96, alt))
    return "<br>\n\n<dl><dd>" + title + "</dd></dl>\n\n" + centered(graph), files


def generate(data):
    stats, files = contributions(data["days"])
    homepage = blog_base(data["posts"][0]["url"]).removesuffix("blog/")
    contact = link(homepage, banner("website", 50, "个人网站与博客"))
    contact += link(base_urls["mail"], banner("mail", 50, email))
    sections = [
        centered(banner("summit", 100, "Hi, I'm Fuya0 · Full-Stack Developer")),
        intro(),
        centered(contact),
        project_section(),
        blog_section(data["posts"]),
        publication(),
        stats,
        centered(banner("city", 100, "See you in the next commit.")),
        centered(counter),
    ]
    readme = "\n\n".join(sections) + "\n"
    if (len(files) != len(CALENDAR_VARIANTS) or readme.count("<picture>") != 5 + len(projects)
            or readme.count("<h2>") != 6):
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

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf8")
    prefix = CDN.split("@main/")[0] + "@"
    pattern = (
        re.escape(prefix) + r"(?:main|[a-f0-9]{40})/(art/plus/[a-z0-9-]+\.svg)(?:\?v=[0-9a-f]{12})?"
    )
    targets = {
        f"art/plus/calendar-{tag}.svg"
        for tag in CALENDAR_VARIANTS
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