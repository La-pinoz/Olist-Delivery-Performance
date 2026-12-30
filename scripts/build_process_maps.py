"""Draw the current and proposed process maps as SVG swimlane diagrams.

Usage: python build_process_maps.py <output folder>
"""
import sys
from html import escape
from pathlib import Path

COL, LEFT, TOP, BOX_W, BOX_H = 158, 120, 70, 134, 62
LANES = [("Customer", 100), ("Marketplace", 210), ("Seller", 100), ("Carrier", 100)]
INK, NEW, OLD = "#1F2937", "#FDE9C8", "#E8EEF7"


def lane_y(lane, row):
    top = TOP + sum(h for _, h in LANES[:lane])
    height = LANES[lane][1]
    return top + (height * (1 if row == 0 else 3) / 4 if height > 150 else height / 2)


class Map:
    def __init__(self, title, note, cols):
        self.w = LEFT + cols * COL + 10
        self.h = TOP + sum(h for _, h in LANES) + 50
        self.parts, self.at = [], {}
        self.text(16, 28, [title], 18, "start", True)
        self.text(16, 50, [note], 12.5, "start")
        y = TOP
        for name, h in LANES:
            self.parts.append(f'<rect x="10" y="{y}" width="{self.w - 20}" height="{h}" fill="none" stroke="#9CA3AF"/>')
            self.text(60, y + h / 2, [name], 13, "middle", True)
            y += h
        self.parts.append(f'<line x1="{LEFT - 10}" y1="{TOP}" x2="{LEFT - 10}" y2="{y}" stroke="#9CA3AF"/>')

    def text(self, x, y, lines, size=12, anchor="middle", bold=False):
        for i, line in enumerate(lines):
            dy = y + (i - (len(lines) - 1) / 2) * size * 1.22 + size * 0.35
            self.parts.append(f'<text x="{x}" y="{dy:.1f}" font-size="{size}" text-anchor="{anchor}"'
                              f'{" font-weight=" + chr(34) + "bold" + chr(34) if bold else ""}>{escape(line)}</text>')

    def step(self, key, lane, col, label, row=0, new=False, kind="box"):
        x, y = LEFT + col * COL + COL / 2 - 6, lane_y(lane, row)
        fill, w, h = NEW if new else OLD, BOX_W / 2, BOX_H / 2
        if kind == "decision":
            w, h = 72, 46
            self.parts.append(f'<polygon points="{x-w},{y} {x},{y-h} {x+w},{y} {x},{y+h}" fill="{fill}" stroke="{INK}"/>')
        else:
            rx = 30 if kind == "end" else 4
            self.parts.append(f'<rect x="{x-w}" y="{y-h}" width="{2*w}" height="{2*h}" rx="{rx}" fill="{fill}" stroke="{INK}"/>')
        self.text(x, y, label.split("|"), 11 if kind == "decision" else 11.5)
        self.at[key] = (x, y, w, h)

    def arrow(self, a, b, out="r", into="l", label="", via=None):
        def side(k, s):
            x, y, w, h = self.at[k]
            return {"r": (x + w, y), "l": (x - w, y), "t": (x, y - h), "b": (x, y + h)}[s]
        p, q = side(a, out), side(b, into)
        if via is not None:                       # run along a horizontal line at y = via
            pts = [p, (p[0], via), (q[0], via), q]
        elif out in "tb" and into in "lr":
            pts = [p, (p[0], q[1]), q]
        elif out in "lr" and into in "tb":
            pts = [p, (q[0], p[1]), q]
        elif out in "lr" and p[1] != q[1]:
            mid = q[0] - 12
            pts = [p, (mid, p[1]), (mid, q[1]), q]
        else:
            pts = [p, q]
        self.parts.append(f'<polyline points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pts)}" fill="none" stroke="{INK}" stroke-width="1.4" marker-end="url(#a)"/>')
        if label:
            dx, dy = {"r": (3, -14), "b": (14, 12), "t": (14, -10), "l": (-12, -9)}[out]
            self.text(p[0] + dx, p[1] + dy, [label], 11.5, "middle", True)

    def save(self, path, legend):
        y = self.h - 26
        x = 16
        for fill, label in legend:
            self.parts.append(f'<rect x="{x}" y="{y-9}" width="18" height="14" fill="{fill}" stroke="{INK}"/>')
            self.text(x + 26, y - 2, [label], 12, "start")
            x += 60 + 7 * len(label)
        Path(path).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
            f'font-family="Arial, sans-serif" fill="{INK}"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z"/></marker></defs>'
            f'<rect width="100%" height="100%" fill="white"/>{"".join(self.parts)}</svg>', encoding="utf-8")


out = Path(sys.argv[1])


def first_steps(m):
    m.step("order", 0, 0, "Place order", kind="end")
    m.step("approve", 1, 1, "Approve payment;|promised date set")
    m.step("hand", 2, 2, "Hand parcel to|carrier by the|handover deadline")
    m.step("move", 3, 3, "Transport parcel")
    m.arrow("order", "approve", "r", "t")
    m.arrow("approve", "hand", "b", "l")
    m.arrow("hand", "move", "b", "l")


m = Map("Current process", "Built from the order dates in the data. The survey trigger is inferred from those dates, not documented by Olist.", 8)
first_steps(m)
m.step("due", 1, 4, "Delivered by|promised|date?", 1, kind="decision")
m.step("s1", 1, 5, "Send survey|within a day|of delivery", 0)
m.step("s2", 1, 6, "Send survey 1-3 days|after the promise,|even if not delivered", 1)
m.step("r1", 0, 5, "Rate order:|9.3% give 1-2 stars", kind="end")
m.step("r2", 0, 6, "Rate while waiting:|81.9% give|1-2 stars", kind="end")
m.arrow("move", "due", "r", "b")
m.arrow("due", "s1", "t", "l", "Yes")
m.arrow("due", "s2", "r", "l", "No")
m.arrow("s1", "r1", "t", "b")
m.arrow("s2", "r2", "t", "b")
m.save(out / "process_current.svg", [(OLD, "Existing step. Ratings are for orders purchased Jan to Aug 2018 (O06, O16).")])

m = Map("Proposed process (pilot)", "Existing steps, delivery and survey timing do not change. The pilot adds a daily check and one message.", 10)
first_steps(m)
m.step("check", 1, 4, "Delivered by|2 days before|promise?", 1, True, "decision")
m.step("none", 1, 5, "No flag;|order continues|as today", 0, True, "end")
m.step("flag", 1, 5, "Flag order and|assign pilot group|(FR1 to FR3)", 1, True)
m.step("group", 1, 6, "Contact|group?", 1, True, "decision")
m.step("msg", 1, 7, "Send one message,|day before promise|(FR4 to FR6)", 1, True)
m.step("read", 0, 7, "Learn the order may|be late, while|still waiting", 0, True, "end")
m.step("survey", 1, 8, "Send survey|(timing unchanged)", 1)
m.step("rate", 0, 8, "Rate order", kind="end")
m.step("report", 1, 9, "Record result and|compare groups|(FR7 to FR9)", 1, True)
m.arrow("move", "check", "r", "b")
m.arrow("check", "none", "t", "l", "Yes")
m.arrow("check", "flag", "r", "l", "No")
m.arrow("flag", "group")
m.arrow("group", "msg", "r", "l", "Yes")
m.arrow("msg", "read", "t", "b")
m.arrow("msg", "survey")
m.arrow("group", "survey", "b", "b", "No", via=lane_y(1, 1) + 49)
m.arrow("survey", "rate", "t", "b")
m.arrow("rate", "report", "r", "t")
m.save(out / "process_proposed.svg", [(OLD, "Existing step"), (NEW, "New step in the pilot")])
print("Saved both maps to", out)
