"""Build the documentation site of this repository.

The site is made from the Markdown that is already here -- README.md, docs/,
examples/README.md, each group's README.md and every example's README.md --
so writing an example's README IS writing the site; nothing is kept twice.
The groups come in the order examples/README.md lists them; an example's page
keeps its flat address (PRJEDU_modbus/) whatever group folder holds it. This script copies those files into
tools/site/_build/src, turns links to files that are not pages into links to
GitHub, writes the navigation, and writes two files for AI assistants:
llms.txt (an index) and llms-full.txt (every page in one file, to hand to an
assistant as context).

AyMONmini's repository (akya-dev/AyMON-mini) is read too when it is there: its
README.md, docs/, boards/, drivers/ and examples/ become docs.aymon.ca/mini/,
and its installer/ (the browser installer, Web Serial) is copied as it is to
docs.aymon.ca/mini/install/. Its place is --mini DIR, else the environment
variable AYMON_MINI_SRC, else ../AyMON-mini beside this repository. Without it
the site is built without the mini pages, and one line says so.

    python tools/site/build.py            stage only (then: mkdocs build -f tools/site/_build/mkdocs.yml)
    python tools/site/build.py --serve    stage and preview at http://127.0.0.1:8000/
    python tools/site/build.py --build    stage and build into tools/site/_build/site
    python tools/site/build.py --build --mini C:/AyMON/AyMON-mini

Needs: pip install -r tools/site/requirements.txt
"""

import os
import re
import shutil
import subprocess
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "_build")
SRC = os.path.join(OUT, "src")

REPO_URL = "https://github.com/akya-dev/AyMON"
BRANCH = "main"
# The public demo (tools/demo-server): an example listed in its examples.conf runs at
# https://<label>.demo.aymon.ca/ and its page here links to it.
DEMO_URL = "https://{}.demo.aymon.ca/"
DEMO_CONF = os.path.join(ROOT, "tools", "demo-server", "examples.conf")


def demo_hosts():
    """{example folder: [public host label, ..]} from the demo kit's examples.conf (active lines only).
    A line with roots=ID:label,.. publishes one name per root, not its own label."""
    out = {}
    if not os.path.isfile(DEMO_CONF):
        return out
    for line in open(DEMO_CONF, encoding="utf-8"):
        f = line.split()
        if len(f) < 3 or f[0].startswith("#"):
            continue
        roots = [x[6:] for x in f[3:] if x.startswith("roots=")]
        labels = [r.split(":", 1)[1] for r in roots[0].split(",")] if roots else [f[0]]
        out[f[1].strip("/")] = labels
    return out


DEMO_HOSTS = demo_hosts()


def _tracked(root):
    """Every file git tracks, and every directory above one. The site is built
    from a sparse checkout (Markdown only), so the disk does not show what the
    repository holds - git's index does."""
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    files, dirs = set(), set()
    for f in out.decode("utf-8").split(chr(0)):
        if f:
            files.add(f)
            d = os.path.dirname(f)
            while d and d not in dirs:
                dirs.add(d)
                d = os.path.dirname(d)
    return files, dirs


# AyMONmini: a second public repository, its pages below mini/ on the site. Inside this script a path of that tree
# is written "mini/<its path there>" (this repository has no mini/ folder of its own: doc/85 11.7 kept them apart).
MINI_URL = "https://github.com/akya-dev/AyMON-mini"
MINI_KEY = "mini"


def _mini_dir():
    """--mini DIR, else AYMON_MINI_SRC, else ../AyMON-mini beside this repository."""
    for i, a in enumerate(sys.argv):
        if a == "--mini" and i + 1 < len(sys.argv):
            return os.path.abspath(sys.argv[i + 1])
        if a.startswith("--mini="):
            return os.path.abspath(a[len("--mini="):])
    if os.environ.get("AYMON_MINI_SRC"):
        return os.path.abspath(os.environ["AYMON_MINI_SRC"])
    return os.path.normpath(os.path.join(ROOT, "..", "AyMON-mini"))


MINI = _mini_dir()
MINI_ON = os.path.isfile(os.path.join(MINI, "README.md"))


def mini_rel(rel):
    """The path inside the mini tree of a "mini/.." path, None for a path of this repository."""
    if rel == MINI_KEY:
        return ""
    if rel.startswith(MINI_KEY + "/"):
        return rel[len(MINI_KEY) + 1:]
    return None


def src_path(rel):
    """The file on disk of a repository path, either tree."""
    m = mini_rel(rel)
    return os.path.join(ROOT, rel) if m is None else os.path.join(MINI, m)


TRACKED = _tracked(ROOT)
MINI_TRACKED = _tracked(MINI) if MINI_ON else None


def repo_kind(rel):
    """'blob' for a tracked file, 'tree' for a directory holding one, None for neither."""
    m = mini_rel(rel)
    tracked = TRACKED if m is None else MINI_TRACKED
    if m is not None and not MINI_ON:
        return None
    if tracked is None:                       # not a git checkout: what the disk shows
        p = src_path(rel)
        return "tree" if os.path.isdir(p) else "blob" if os.path.exists(p) else None
    files, dirs = tracked
    key = rel if m is None else m
    return "blob" if key in files else "tree" if key in dirs else None


def repo_url(rel, kind):
    """A file or folder of either repository on GitHub."""
    m = mini_rel(rel)
    if m is None:
        return f"{REPO_URL}/{kind}/{BRANCH}/{rel}"
    return f"{MINI_URL}/{kind}/{BRANCH}/{m}" if m else f"{MINI_URL}"

LINK_RE = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")
# the same in raw HTML (README.md's picture gallery): <img src=".."> and <a href="..">
HTML_RE = re.compile(r"(<(?:img|a)\b[^>]*?\b(?:src|href)=\")([^\"]+)(\")")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def title_of(text, fallback):
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def groups():
    """The example groups in the order examples/README.md lists them: [(folder, title)]."""
    text = read(os.path.join(ROOT, "examples", "README.md"))
    out = []
    for title, folder in re.findall(r"^\| \[([^\]]+)\]\(([a-z0-9-]+)/\) \|", text, re.M):
        if os.path.isfile(os.path.join(ROOT, "examples", folder, "README.md")):
            out.append((folder, title))
    return out


def pages():
    """(repo path, site path, nav section) of every page, in navigation order.
    A section is None (Home), a name, or (name, group title) for an example group,
    whose README is the group's own page. An example keeps the flat site path it
    had before the groups (docs.aymon.ca/PRJEDU_modbus/), whatever its folder."""
    out = [("README.md", "index.md", None)]
    out.append(("docs/README.md", "docs/index.md", "Guides"))
    for name in sorted(os.listdir(os.path.join(ROOT, "docs"))):
        if name.endswith(".md") and name != "README.md":
            out.append(("docs/" + name, "docs/" + name, "Guides"))
    # the script reference: every built-in scope and function, one page per family
    ref = os.path.join(ROOT, "docs", "reference")
    if os.path.isfile(os.path.join(ref, "README.md")):
        out.append(("docs/reference/README.md", "docs/reference/index.md", "Reference"))
        for name in sorted(os.listdir(ref)):
            if name.endswith(".md") and name != "README.md":
                out.append(("docs/reference/" + name, "docs/reference/" + name, "Reference"))
    out.append(("examples/README.md", "examples/index.md", "Examples"))
    for folder, title in groups():
        base = "examples/" + folder
        out.append((base + "/README.md", base + "/index.md", ("Examples", title)))
        # in the order the group's README lists them, then any it does not list
        listed = re.findall(r"\]\((PRJ[A-Z]+_[A-Za-z0-9_]+)/\)", read(os.path.join(ROOT, base, "README.md")))
        names = [n for n in os.listdir(os.path.join(ROOT, base)) if n.startswith("PRJ")]
        for name in sorted(names, key=lambda n: (listed.index(n) if n in listed else len(listed), n)):
            if os.path.isfile(os.path.join(ROOT, base, name, "README.md")):
                out.append((f"{base}/{name}/README.md", name + "/index.md", ("Examples", title)))
    return out + mini_pages()


MINI_TOP = "AyMONmini"


def mini_pages():
    """AyMONmini's pages, below mini/ on the site, in the same (repo path, site path, section) form. The repo path
    is "mini/<its path in the mini repository>". Its README is the section's first page; docs/, boards/,
    examples/ and drivers/ are groups whose README (when there is one) is the group's own page."""
    if not MINI_ON:
        return []
    out = [(f"{MINI_KEY}/README.md", "mini/index.md", MINI_TOP)]

    def group(folder, title, nested):
        d = os.path.join(MINI, folder)
        if not os.path.isdir(d):
            return
        sec = (MINI_TOP, title)
        if os.path.isfile(os.path.join(d, "README.md")):
            out.append((f"{MINI_KEY}/{folder}/README.md", f"mini/{folder}/index.md", sec))
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            if nested and os.path.isfile(os.path.join(p, "README.md")):
                out.append((f"{MINI_KEY}/{folder}/{name}/README.md", f"mini/{folder}/{name}/index.md", sec))
            elif not nested and name.endswith(".md") and name != "README.md" and os.path.isfile(p):
                out.append((f"{MINI_KEY}/{folder}/{name}", f"mini/{folder}/{name}", sec))

    group("docs", "Guides", False)
    group("examples", "Examples", True)
    group("boards", "Kits", True)
    group("drivers", "Drivers", False)
    return out


def rewrite_links(text, repo_path, site_of):
    """Links to pages stay relative; links to any other file go to GitHub -
    a picture to its raw file, so that it shows on the site too."""
    base = os.path.dirname(repo_path)
    site_base = os.path.dirname(site_of[repo_path])

    def fix(m):
        target = m.group(2)
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            return m.group(0)
        html = m.group(1).startswith("<")
        picture = m.group(1).startswith(("!", "[![", "<img"))     # [![ = a picture that is a link itself
        path, _, anchor = target.partition("#")
        anchor = "#" + anchor if anchor else ""
        rel = os.path.normpath(os.path.join(base, path)).replace("\\", "/")
        if picture and rel.startswith("docs/img/"):           # published with the page (stage copies the folder)
            return m.group(1) + os.path.relpath(rel, site_base or ".").replace("\\", "/") + anchor + m.group(3)
        if os.path.isdir(src_path(rel)) and (rel + "/README.md") in site_of:
            rel = rel + "/README.md"
        if rel in site_of:
            new = os.path.relpath(site_of[rel], site_base or ".").replace("\\", "/")
            if html:  # MkDocs turns x.md into a URL in Markdown links only
                new = new[:-len("index.md")] if new.endswith("index.md") else new[:-3] + "/"
                new = new or "./"
            return m.group(1) + new + anchor + m.group(3)
        if (mini_rel(base) is None) != (mini_rel(rel) is None):
            return m.group(0)                 # a relative link that leaves its own repository: left as written
        kind = repo_kind(rel)
        if kind:
            if picture and kind == "blob":
                kind = "raw"
            return m.group(1) + repo_url(rel, kind) + anchor + m.group(3)
        return m.group(0)

    lines, fenced = [], False
    for line in text.splitlines(keepends=True):
        if FENCE_RE.match(line):
            fenced = not fenced
        lines.append(line if fenced else HTML_RE.sub(fix, LINK_RE.sub(fix, line)))
    return "".join(lines)


def example_banner(repo_path):
    folder = os.path.dirname(repo_path)
    name = os.path.basename(folder)
    m = mini_rel(folder)
    if m is not None:                         # an AyMONmini example: its files go to a board
        if not m.startswith("examples/") or m.count("/") != 1:
            return ""
        return (f"!!! info \"\"\n    Every file of this example is in\n"
                f"    [**{m}** on GitHub]({MINI_URL}/tree/{BRANCH}/{m}).\n"
                f"    Send them to the board with the studio on the [installer page](../../install/),\n"
                f"    or with `tools/mini_fs.py`.\n\n")
    if not name.startswith("PRJ"):
        return ""
    live = ""
    hosts = DEMO_HOSTS.get(folder.replace("\\", "/"))
    if hosts:   # opens in a new tab: the reader keeps the guide beside the running example
        links = " and ".join(f"[{h}.demo.aymon.ca]({DEMO_URL.format(h)}){{ target=_blank rel=noopener }}"
                             for h in hosts)
        live = (f"\n    **Try it live** at {links}: a copy running on a small shared server, put back\n"
                f"    to the repository's copy every few hours.\n")
    return (f"!!! info \"\"\n    Every file of this example — the XML, the scripts, the page — is in\n"
            f"    [**{folder}** on GitHub]({REPO_URL}/tree/{BRANCH}/{folder}).\n"
            f"    Run it with `run.bat` (Windows) or `./run.sh` (Linux) from that folder.\n{live}\n")


def stage_mini_install():
    """AyMONmini's installer/ as it is, to mini/install/ (a page of HTML and script, not Markdown). Its Markdown
    files stay on GitHub (MkDocs would make a README.md the folder's index.html, over the installer's own), and so
    do its Python helpers and its tests. The firmware images it offers are not in the repository: the release
    workflow puts them beside it."""
    d = os.path.join(MINI, "installer")
    if not MINI_ON or not os.path.isdir(d):
        return False
    def skip(folder, names):                  # what the page does not load: notes, its build helper, its tests
        top = os.path.normpath(folder) == os.path.normpath(d)
        return [n for n in names if n.endswith((".md", ".py")) or n.startswith(".") or (top and n == "test")]
    shutil.copytree(d, os.path.join(SRC, "mini", "install"), ignore=skip)
    return True


# docs/20_Performance.md: the best value of a table row is bold (perf_page.py); the site tints it as well
BEST_CSS = ("\n<style>.md-typeset td:not(:first-child) strong{background:rgba(46,160,67,.18);"
            "border-radius:.2rem;padding:.1em .3em}</style>\n")


def stage():
    if os.path.isdir(SRC):
        shutil.rmtree(SRC)
    if os.path.isdir(os.path.join(ROOT, "docs", "img")):
        shutil.copytree(os.path.join(ROOT, "docs", "img"), os.path.join(SRC, "docs", "img"))
    plist = pages()
    site_of = {repo: site for repo, site, _ in plist}
    nav, sections, full = [], {}, []
    for repo, site, section in plist:
        text = read(src_path(repo))
        title = title_of(text, os.path.dirname(repo) or "Home")
        body = rewrite_links(text, repo, site_of)
        banner = example_banner(repo)
        if banner:  # after the H1
            head, sep, rest = body.partition("\n")
            body = head + sep + "\n" + banner + rest
        if repo == "docs/20_Performance.md":
            body += BEST_CSS
        write(os.path.join(SRC, site), body)
        full.append((title, site, text))
        label = title
        if site in ("docs/index.md", "docs/reference/index.md", "examples/index.md", "mini/index.md",
                    "mini/docs/index.md", "mini/examples/index.md", "mini/boards/index.md", "mini/drivers/index.md"):
            label = "Overview"
        elif os.path.basename(os.path.dirname(repo)).startswith("PRJ"):  # the folder name; the full title is on the page
            label = os.path.basename(os.path.dirname(repo))
        entry = {label: site}
        if section is None:
            nav.append({"Home": site})
            continue
        top = section[0] if isinstance(section, tuple) else section
        if top not in sections:
            sections[top] = []
            nav.append({top: sections[top]})
        if isinstance(section, tuple):   # an example group: its README is the section's own page
            if section not in sections:
                sections[section] = [site]
                sections[top].append({section[1]: sections[section]})
            else:
                sections[section].append(entry)
        else:
            sections[top].append(entry)
    mini_install = stage_mini_install()

    # pages that exist only on the site
    for name in sorted(os.listdir(os.path.join(HERE, "pages"))):
        text = read(os.path.join(HERE, "pages", name))
        write(os.path.join(SRC, name), text)
        nav.append({title_of(text, name): name})
        full.append((title_of(text, name), name, text))
    assets = os.path.join(HERE, "assets")
    for name in (os.listdir(assets) if os.path.isdir(assets) else []):
        dst = os.path.join(SRC, "assets", name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(HERE, "assets", name), dst)

    cfg = yaml.safe_load(read(os.path.join(HERE, "site.yml")))
    site_url = os.environ.get("SITE_URL") or cfg.get("site_url", "")
    cfg["site_url"] = site_url
    cfg["docs_dir"] = "src"
    cfg["site_dir"] = "site"
    if mini_install and site_url and MINI_TOP in sections:   # the installer is a page of its own, not Markdown
        sections[MINI_TOP].insert(1, {"Install from the browser": site_url.rstrip("/") + "/mini/install/"})
    cfg["nav"] = nav
    write(os.path.join(OUT, "mkdocs.yml"), yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))

    # robots.txt at the site's root: crawlers that do not get the sitemap by hand (Bing, DuckDuckGo,
    # AI search) find it here; everything may be crawled
    if site_url:
        write(os.path.join(SRC, "robots.txt"),
              f"User-agent: *\nAllow: /\n\nSitemap: {site_url.rstrip('/')}/sitemap.xml\n")

    # for AI assistants (https://llmstxt.org/)
    url = lambda p: site_url.rstrip("/") + "/" + (p[:-len("index.md")] if p.endswith("index.md") else p[:-3] + "/")
    idx = ["# AyMON", "",
           "> Runnable example projects and short guides for AyMON, an industrial monitoring",
           "> and automation engine configured in XML and scripted in a JavaScript-like language.", "",
           f"Everything below in one file: {site_url.rstrip('/')}/llms-full.txt", "", "## Pages", ""]
    idx += [f"- [{t}]({url(p)})" for t, p, _ in full if not p.startswith("mini/")]
    mini = [(t, p) for t, p, _ in full if p.startswith("mini/")]
    if mini:   # AyMONmini: the same runtime and script engine on an ESP32
        idx += ["", "## AyMONmini — AyMON on a microcontroller (ESP32-S2 / ESP32-S3)", ""]
        idx += [f"- [{t}]({url(p)})" for t, p in mini]
    write(os.path.join(SRC, "llms.txt"), "\n".join(idx) + "\n")
    parts = ["# AyMON — every page in one file",
             "",
             "Hand this file to an AI assistant and ask it about AyMON. Source: " + REPO_URL +
             (" and, for AyMONmini (AyMON on an ESP32; its pages are under /mini/), " + MINI_URL if mini else ""),
             ""]
    for t, p, text in full:
        parts += ["", "=" * 78, f"PAGE: {t}", f"URL:  {url(p)}", "=" * 78, "", text.strip(), ""]
    write(os.path.join(SRC, "llms-full.txt"), "\n".join(parts))
    print(f"staged {len(full)} pages into {SRC}")
    print(f"AyMONmini: {len(mini)} pages from {MINI}" + (", installer copied to mini/install/" if mini_install else
          ", no installer/") if MINI_ON else f"AyMONmini: NONE -- {MINI} has no README.md; the site is built without it")
    # the CI checkout is sparse: without the demo's list no page gets its live link, and nothing else says so
    print(f"live demo links: {len(DEMO_HOSTS)} examples" if DEMO_HOSTS else
          f"live demo links: NONE -- {os.path.relpath(DEMO_CONF, ROOT)} not found")


if __name__ == "__main__":
    stage()
    cfg = os.path.join(OUT, "mkdocs.yml")
    if "--serve" in sys.argv:
        sys.exit(subprocess.call([sys.executable, "-m", "mkdocs", "serve", "-f", cfg]))
    if "--build" in sys.argv:
        sys.exit(subprocess.call([sys.executable, "-m", "mkdocs", "build", "--strict", "-f", cfg]))
