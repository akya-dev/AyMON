"""Marks the best values in docs/20_Performance.md and draws its charts.

Everything comes from the page's own tables, so a chart cannot say anything else
than the table below it. Run it after the numbers of a table changed:

    python tools/site/perf_page.py            rewrites the page and docs/img/perf/*.svg
    python tools/site/perf_page.py --check    exit 1 if that would change anything

- In every table the best value of a row is bold (each half of a "median / 99 %"
  cell by itself, equal bests all). What "best" means is in RULES.
- Between <!-- charts: NAME --> and <!-- /charts --> stand the pictures of CHARTS[NAME].
  They are plain SVG files: GitHub shows them as well as the site, and they follow
  the reader's light or dark setting.
"""

import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, "..", "..", "docs"))
PAGE = os.path.join(DOCS, "20_Performance.md")
IMG = "img/perf"

# ---------------------------------------------------------------- tables

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def num(text):
    m = NUM.search(text)
    return float(m.group(0).replace(",", "")) if m else None


# (section, row label) -> lo / hi; the first rule that fits counts. None = the row is not a contest.
RULES = [
    ("In short", r"", None),                          # written by hand: a cell there is a sentence
    (r"How many sessions", r"passed", None),
    (r"", r"memory|processor|late|median|time through|the same, QoS|^QoS \d$|slowest|there and back", "lo"),
    (r"XML", r"per second", "hi"),
    (r"XML|^Script|SQL|JSON", r"", "lo"),
    (r"", r"values that arrived|beats that came", "hi"),
    (r"HTTP|MQTT|sessions", r"", "hi"),
]
# tables whose columns are not all rivals: section, a word of the header -> the columns compared
COLUMNS = {("How many sessions one engine holds", "Mosquitto"): [4, 5],
           ("How many sessions one engine holds", "50,000"): []}


def way(section, label):
    label = label.replace("**", "")
    for s, r, w in RULES:
        if re.search(s, section) and re.search(r, label):
            return w
    raise SystemExit(f"perf_page: no rule for '{label}' in '{section}'")


def bold(text):
    """The number bold, or a range of two ("8 to 410"); its unit stays plain."""
    return re.sub(r"^(\d[\d,.]*(?:(?: to |–)\d[\d,.]*)?)", r"**\1**", text)


def mark_row(row, cols, w):
    """The row with its best value(s) bold; the other cells plain."""
    row = [row[0]] + [c.replace("**", "") for c in row[1:]]
    if w is None:
        return row
    parts = {i: re.split(r"( / )", row[i]) for i in cols if i < len(row) and NUM.search(row[i])}
    best = min if w == "lo" else max
    for half in (0, 2):
        vals = {i: num(p[half]) for i, p in parts.items() if len(p) > half and num(p[half]) is not None}
        if len(vals) < 2 or len(set(vals.values())) == 1:
            continue
        b = best(vals.values())
        for i, v in vals.items():
            if v == b:
                parts[i][half] = bold(parts[i][half])
    for i, p in parts.items():
        row[i] = "".join(p)
    return row


def mark_columns(rows, a, b):
    """Two rows that are rivals, column by column, higher is better."""
    for i in range(1, len(rows[a])):
        x, y = (rows[r][i].replace("**", "") for r in (a, b))
        rows[a][i] = bold(x) if num(x) >= num(y) else x
        rows[b][i] = bold(y) if num(y) >= num(x) else y


def tables(lines):
    """(section, first line, last line + 1) of every table."""
    section, i = "", 0
    while i < len(lines):
        if lines[i].startswith("## "):
            section = lines[i][3:].strip()
        if lines[i].startswith("|") and i + 1 < len(lines) and lines[i + 1].startswith("|--"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            yield section, i, j
            i = j
        else:
            i += 1


def mark(lines):
    for section, a, b in tables(lines):
        if section == "In short":
            continue
        head = cells(lines[a])
        rows = [cells(x) for x in lines[a + 2:b]]
        if head[0] == "Threads":                       # rows are the rivals here
            rows[1] = [rows[1][0]] + [c.replace("**", "") for c in rows[1][1:]]
            mark_columns(rows, 0, 2)
        else:
            cols = next((c for (s, w), c in COLUMNS.items() if s == section and any(w in h for h in head)),
                        range(1, len(head)))
            # a row without a number is a sub-heading or yes / no: as it is
            rows = [mark_row(r, cols, way(section, r[0])) if any(c.strip("*")[:1].isdigit() for c in r[1:]) else None
                    for r in rows]
        for k, r in enumerate(rows):
            if r is not None:
                lines[a + 2 + k] = "| " + " | ".join(r) + " |"
    return lines


# ---------------------------------------------------------------- charts

# name -> pictures: (file, title, unit line, section, a word of the table's header, row label, {column: name}, half)
H, M, X = "HTTP server", "MQTT broker", "XML and XPath"
G, J, S = "One whole job: a gateway", "JSON", "Script"
MQ = {"AyMON, 1 thread": "AyMON, 1 thread", "AyMON, 8 workers": "AyMON, 8 workers",
      "Mosquitto": "Mosquitto", "EMQX": "EMQX", "NanoMQ": "NanoMQ"}
XM = {"AyMON": "AyMON", "pugixml": "pugixml", "libxml2": "libxml2"}
XL = {"AyMON": "AyMON", "pugixml": "pugixml + lock", "libxml2": "libxml2 + lock"}
SC = {"AyMON": "AyMON", "QuickJS": "QuickJS-ng", "Duktape": "Duktape", "Lua": "Lua", "CPython": "CPython"}
JS = {"AyMON": "AyMON", "RapidJSON": "RapidJSON", "nlohmann": "nlohmann", "simdjson": "simdjson", "yyjson": "yyjson"}
GW = {"AyMON** and": "AyMON + Mosquitto", "AyMON alone": "AyMON alone", "Node-RED": "Node-RED + Mosquitto"}
UP, DOWN = "higher is better", "lower is better"

CHARTS = {
    "http": [
        ("http_windows", "Live values as JSON, Windows", f"requests/s, 64 connections; {UP}", H, "Kestrel",
         "live values, JSON (64)", {"AyMON, 1": "AyMON, 1 thread", "AyMON, 8": "AyMON, 8 workers",
                                    "Kestrel": "Kestrel", "Node.js": "Node.js", "uvicorn": "uvicorn"}, 0),
        ("http_linux", "A 1 KB file, Linux", f"requests/s, 64 connections; {UP}", H, "nginx, 1 worker",
         "1 KB file (64)", {"AyMON, 1": "AyMON, 1 thread", "AyMON, 8": "AyMON, 8 workers",
                            "nginx, 1": "nginx, 1 worker", "nginx, 8": "nginx, 8 workers"}, 0)],
    "mqtt": [
        ("mqtt_qos0", "16 streams at once, QoS 0, Linux", f"messages/s; {UP}", M, "EMQX",
         "16 streams at once, QoS 0, messages/s", MQ, 0),
        ("mqtt_qos1", "16 streams at once, QoS 1, Linux", f"messages/s; {UP}", M, "EMQX",
         "16 streams at once, QoS 1, messages/s", MQ, 0)],
    "xml": [
        ("xml_parse", "Parse an 11 MB document", f"milliseconds; {DOWN}", X, "pugixml 1", "parse", XM, 0),
        ("xml_write", "Write it as text", f"milliseconds; {DOWN}", X, "pugixml 1", "write as text", XM, 0),
        ("xml_xpath", "XPath: count by an attribute", f"milliseconds; {DOWN}", X, "pugixml 1",
         "XPath: count by an attribute's value", XM, 0),
        ("xml_threads", "Eight threads query, one writes", f"queries/s; {UP}", X, "+ lock",
         "queries per second", XL, 0)],
    "script": [
        ("script_rule", "One rule: scale, clamp, alarm", f"nanoseconds, one thread; {DOWN}", S, "Duktape",
         "scale, clamp and alarm: one rule", SC, 0),
        ("script_threads", "The same rule on more threads", f"million turns/s; {UP}", S, "Threads", None, None, 0)],
    "json": [
        ("json_read", "Read a small message", f"microseconds; {DOWN}", J, "yyjson", "read the message", JS, 0),
        ("json_write", "Write a small message", f"microseconds; {DOWN}", J, "yyjson", "write the message", JS, 0)],
    "gateway": [
        ("gateway_time", "From device to subscriber", f"ms, median, 10,000 values/s; {DOWN}", G, "Node-RED",
         "**10,000 values/s**: median / 99 %", GW, 0),
        ("gateway_memory", "Memory at 10,000 values/s", f"MB; {DOWN}", G, "Node-RED",
         "memory at 10,000 values/s", GW, 0)],
}

W = 336                                                # two stand side by side on the site, one on a phone
STYLE = """<style>
text{font-family:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:12.5px;fill:#191919}
.t{font-size:14px;font-weight:600}.u{font-size:12px;fill:#666}.v{font-weight:600}
.s{fill:#fff}.a{fill:#257de0}.o{fill:#949494}.la{stroke:#257de0}.lo{stroke:#949494}.g{stroke:#e7e7e7}.b{stroke:#c2c2c2}.r{stroke:#fff}
@media(prefers-color-scheme:dark){text{fill:#efefef}.u{fill:#9c9c9c}.s{fill:#191919}.a{fill:#338ced}.o{fill:#7d7d7d}
.la{stroke:#338ced}.lo{stroke:#7d7d7d}.g{stroke:#303030}.b{stroke:#474747}.r{stroke:#191919}}
</style>"""


def svg(h, title, unit, body):
    t = html.escape(title)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-label="{t}">\n'
            f'{STYLE}\n<rect class="s" width="{W}" height="{h}" rx="6"/>\n'
            f'<text class="t" x="12" y="24">{t}</text>\n<text class="u" x="12" y="42">{html.escape(unit)}</text>\n'
            + "\n".join(body) + "\n</svg>\n")


def bars(title, unit, rows, slots):
    """rows: (name, number, the table's text). The longest bar ends where its number still fits.
    slots: room for so many bars, so that two pictures side by side are equally high."""
    left = 12 + max(len(n) for n, _, _ in rows) * 6.5 + 10
    room = W - 12 - max(len(t) for _, _, t in rows) * 7.3 - 6 - left
    top, out = max(v for _, v, _ in rows), []
    for k, (name, v, text) in enumerate(rows):
        y, w = 56 + k * 26, max(2.0, room * v / top)
        r = min(4.0, w / 2)
        out.append(f'<text x="12" y="{y + 12.5}">{html.escape(name)}</text>')
        out.append(f'<path class="{"a" if name.startswith("AyMON") else "o"}" d="M{left:.1f} {y}h{w - r:.1f}a{r:.1f} {r:.1f} 0 0 1 '
                   f'{r:.1f} {r:.1f}v{16 - 2 * r:.1f}a{r:.1f} {r:.1f} 0 0 1 -{r:.1f} {r:.1f}h-{w - r:.1f}z"/>')
        out.append(f'<text class="v" x="{left + w + 6:.1f}" y="{y + 12.5}">{text}</text>')
    h = 56 + slots * 26 + 2
    out.append(f'<path class="b" fill="none" d="M{left:.1f} 52V{56 + len(rows) * 26 - 6}"/>')
    return svg(h, title, unit, out)


def lines_chart(title, unit, xs, series):
    """series: (name, [numbers]); every line is named at its end."""
    h, x0, x1, y0, y1 = 188, 34, W - 78, 62, 160
    step = 10
    top = step * (int(max(max(s) for _, s in series) / step) + 1)
    X_ = lambda x: x0 + (x1 - x0) * (x - xs[0]) / (xs[-1] - xs[0])
    Y_ = lambda v: y1 - (y1 - y0) * v / top
    out = []
    for g in range(0, top + 1, step):
        out.append(f'<path class="{"g" if g else "b"}" d="M{x0} {Y_(g):.1f}H{x1}"/>')
        out.append(f'<text class="u" x="{x0 - 6}" y="{Y_(g) + 4:.1f}" text-anchor="end">{g}</text>')
    for x in xs:
        out.append(f'<text class="u" x="{X_(x):.1f}" y="{y1 + 17}" text-anchor="middle">{x}{" threads" if x == xs[-1] else ""}</text>')
    for name, vals in reversed(series):
        c = "a" if name.startswith("AyMON") else "o"
        pts = " ".join(f"{X_(x):.1f},{Y_(v):.1f}" for x, v in zip(xs, vals))
        out.append(f'<polyline class="l{c}" fill="none" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="{pts}"/>')
        for x, v in zip(xs, vals):
            out.append(f'<circle class="{c} r" stroke-width="2" cx="{X_(x):.1f}" cy="{Y_(v):.1f}" r="5"/>')
        out.append(f'<text x="{x1 + 10}" y="{Y_(vals[-1]) - 2:.1f}">{name}</text>')
        out.append(f'<text class="v" x="{x1 + 10}" y="{Y_(vals[-1]) + 13:.1f}">{vals[-1]:g}</text>')
    return svg(h, title, unit, out)


def find_table(lines, section, word):
    for s, a, b in tables(lines):
        if s == section and word in lines[a]:
            return cells(lines[a]), [cells(x) for x in lines[a + 2:b]]
    raise SystemExit(f"perf_page: no table with '{word}' in '{section}'")


def draw(lines):
    """{file: svg text} and {chart name: the lines that show its pictures}."""
    files, shown = {}, {}
    for name, charts in CHARTS.items():
        shown[name] = []
        for file, title, unit, section, word, label, names, half in charts:
            head, rows = find_table(lines, section, word)
            if label is None:                          # the threads table
                xs = [int(h) for h in head[1:] if h.isdigit()]
                series = [("AyMON", [num(c) for c in rows[0][1:1 + len(xs)]]),
                          ("CPython", [num(c) for c in rows[2][1:1 + len(xs)]])]
                files[file] = lines_chart(title, unit, xs, series)
                said = "; ".join(f"{n} " + ", ".join(f"{v:g}" for v in s) for n, s in series) + \
                       f" with {', '.join(map(str, xs))} threads"
            else:
                row = next((r for r in rows if r[0] == label), None)
                if row is None:
                    raise SystemExit(f"perf_page: no row '{label}' in '{section}'")
                data = []
                for col, shown_as in names.items():
                    i = next((i for i, h in enumerate(head) if col in h or col in h.replace("**", "")), None)
                    if i is None:
                        raise SystemExit(f"perf_page: no column '{col}' in '{section}'")
                    text = NUM.search(row[i].split(" / ")[half]).group(0)
                    data.append((shown_as, num(text), text))
                data.sort(key=lambda d: d[1], reverse=UP in unit)       # the best one on top
                files[file] = bars(title, unit, data, max(len(c[6]) for c in charts if c[6]))
                said = ", ".join(f"{n} {t}" for n, _, t in data)
            shown[name].append(f"![{title}, {unit}: {said}]({IMG}/{file}.svg)")
    return files, shown


def place(text, shown):
    for name, pics in shown.items():
        text, n = re.subn(rf"(<!-- charts: {name} -->\n).*?(<!-- /charts -->)",
                          lambda m: m.group(1) + "\n" + "\n".join(pics) + "\n\n" + m.group(2), text, flags=re.S)
        if n != 1:
            raise SystemExit(f"perf_page: {n} places for the charts '{name}'")
    return text


def main():
    old = open(PAGE, encoding="utf-8").read()
    lines = mark(old.split("\n"))
    files, shown = draw(lines)
    out = {PAGE: place("\n".join(lines), shown)}
    out.update({os.path.join(DOCS, IMG, f + ".svg"): t for f, t in files.items()})
    changed = []
    for path, text in out.items():
        if not os.path.isfile(path) or open(path, encoding="utf-8").read() != text:
            changed.append(os.path.relpath(path, DOCS))
            if "--check" not in sys.argv:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
    print(f"perf_page: {len(files)} charts, {len(changed)} files " +
          ("differ: " + ", ".join(changed) if "--check" in sys.argv else "written"))
    return 1 if changed and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
