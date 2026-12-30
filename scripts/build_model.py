"""Build model/options_model.xlsx from the Stage 3 SQL exports.

Usage: python build_model.py <data/processed folder> <output.xlsx>
Overwrites the output, including any assumptions typed into it.
Open the file in Excel once afterwards so the formulas calculate.
"""
import csv
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

src, out = Path(sys.argv[1]), sys.argv[2]
rows = lambda name: list(csv.reader(open(src / name, encoding="utf-8")))[1:]

wb = Workbook()
S = wb.active
S.title = "Summary"
I, C, B, E = (wb.create_sheet(n) for n in ("Inputs", "Comparison", "Scenarios", "Evidence"))

HEAD, INPUT = PatternFill("solid", fgColor="1F3864"), PatternFill("solid", fgColor="FFFF00")
LINE = Border(bottom=Side(style="thin", color="BFBFBF"))
BLUE, GREEN = "0000FF", "008000"


def put(ws, ref, value, fmt=None, color="000000", bold=False, size=10, fill=None, wrap=False):
    c = ws[ref]
    c.value = value
    c.font = Font(name="Arial", size=size, bold=bold, color=color)
    c.alignment = Alignment(wrap_text=wrap, vertical="top")
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


def header(ws, row, labels):
    for i, label in enumerate(labels):
        c = put(ws, f"{chr(65 + i)}{row}", label, bold=True, color="FFFFFF", fill=HEAD, wrap=True)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if i == 0 else "center")


def widths(ws, *w):
    for i, x in enumerate(w):
        ws.column_dimensions[chr(65 + i)].width = x


NUM, PCT = "#,##0;(#,##0);-", "0.0%;(0.0%);-"

# ---------- Evidence: figures from SQL ----------
put(E, "A1", "Evidence from the data", bold=True, size=14)
put(E, "A2", "Test period: delivered orders purchased Jan to Aug 2018. Source: view analysis.option_figures (sql/08_options.sql). Do not edit.")
header(E, 4, ["ID", "Figure", "Value"])
at = {}
for r, (fid, name, value) in enumerate(rows("option_figures.csv"), start=5):
    share = "%" in name
    put(E, f"A{r}", fid)
    put(E, f"B{r}", name, wrap=True)
    put(E, f"C{r}", round(float(value) / 100, 4) if share else int(value), PCT if share else NUM, BLUE)
    at[fid] = f"Evidence!$C${r}"
header(E, 25, ["Days", "Option 2: late orders avoided if this many days are added to every promise",
               "Option 3: orders flagged this many days before the promise"])
for r, (a, b) in enumerate(zip(rows("option2_days.csv"), rows("option3_warning.csv")), start=26):
    assert a[0] == b[0]
    put(E, f"A{r}", int(a[0]), "0", BLUE)
    put(E, f"B{r}", int(a[1]), NUM, BLUE)
    put(E, f"C{r}", int(b[1]), NUM, BLUE)
widths(E, 8, 70, 24)

# ---------- Inputs: assumptions ----------
put(I, "A1", "Inputs", bold=True, size=14)
put(I, "A2", "Change the yellow cells only. Everything on this sheet is an assumption, not a finding: the data cannot show how sellers or customers would react.")
put(I, "A4", "Scenario in use (Low, Base or High)", bold=True)
put(I, "B4", "Base", color=BLUE, fill=INPUT, bold=True)
header(I, 6, ["Assumption", "Low", "Base", "High", "In use", "Why this range"])
inputs = [
    ("Option 1: share of avoidable delays sellers actually avoid", .25, .50, .75,
     "Full compliance is unrealistic. No data on how Olist sellers respond to enforcement."),
    ("Option 1: share of the late versus on-time rating gap closed", .50, .75, 1,
     "The parcel really does arrive on time, so most of the gap could close. Late orders may differ in other ways."),
    ("Option 2: share of the late versus on-time rating gap closed", .25, .50, .75,
     "Lower than option 1: the parcel arrives no sooner, only the promise changes."),
    ("Option 3: share of the waiting versus received rating gap closed", .10, .20, .30,
     "Lowest: a message does not speed up the parcel. This is the assumption the result depends on most."),
    ("Option 3: extra 1-2 star ratings caused by false alarms", .05, .02, 0,
     "Share of on-time customers warned by mistake who then rate low. Low scenario is the worst case."),
]
for r, (name, lo, ba, hi, why) in enumerate(inputs, start=7):
    put(I, f"A{r}", name, wrap=True)
    for col, v in zip("BCD", (lo, ba, hi)):
        put(I, f"{col}{r}", v, "0.0%", BLUE, fill=INPUT)
    put(I, f"E{r}", f'=INDEX(B{r}:D{r},MATCH($B$4,$B$6:$D$6,0))', "0.0%", bold=True)
    put(I, f"F{r}", why, wrap=True)
put(I, "A13", "Design choices", bold=True)
put(I, "A14", "Option 2: days added to every promise (0 to 7)")
put(I, "B14", 2, "0", BLUE, fill=INPUT)
put(I, "A15", "Option 3: flag this many days before the promise (0 to 7)")
put(I, "B15", 2, "0", BLUE, fill=INPUT)
put(I, "F14", "2 days is a modest change to an average promise of about 23 days.", wrap=True)
put(I, "F15", "2 days leaves time to contact the customer before the survey, which is mostly sent 1 to 3 days after the promise.", wrap=True)
for kind, formula, cell, msg in [("list", '"Low,Base,High"', "B4", "Choose Low, Base or High"),
                                 ("whole", None, "B14:B15", "Enter a whole number from 0 to 7"),
                                 ("decimal", None, "B7:D11", "Enter a share from 0% to 100%")]:
    dv = DataValidation(type=kind, formula1=formula or "0", showErrorMessage=True, error=msg)
    if kind != "list":
        dv.operator, dv.formula2 = "between", "7" if kind == "whole" else "1"
    I.add_data_validation(dv)
    dv.add(cell)
widths(I, 58, 10, 10, 10, 10, 75)

# ---------- shared formulas ----------
gap = f"({at['O05']}-{at['O06']})"
wait_gap = f"({at['O16']}-{at['O17']})"
o2 = "INDEX(Evidence!$B$26:$B$33,MATCH(Inputs!$B$14,Evidence!$A$26:$A$33,0))"
o3 = "INDEX(Evidence!$C$26:$C$33,MATCH(Inputs!$B$15,Evidence!$A$26:$A$33,0))"


def effects(col):
    """Low ratings avoided for options 1 to 3, using assumption column `col`."""
    a = lambda r: f"Inputs!${col}${r}"
    return (f"={at['O07']}*{a(7)}*{gap}*{a(8)}", f"={o2}*{gap}*{a(9)}",
            f"={at['O15']}*{wait_gap}*{a(10)}-({o3}-{at['O02']})*{a(11)}")


# ---------- Comparison ----------
put(C, "A1", "Comparison of the four options", bold=True, size=14)
put(C, "A2", '="Scenario in use: "&Inputs!B4&". Test period Jan to Aug 2018. Low rating = 1 or 2 stars."')
header(C, 4, ["Measure", "0. Do nothing", "1. Enforce seller handover", "2. Longer promised dates", "3. Flag at-risk orders early"])
one, two, three = effects("E")
table = [
    ("Late orders avoided (estimate)", 0, f"={at['O07']}*Inputs!$E$7", f"={o2}", 0, NUM),
    ("Late orders left", *[f"={at['O02']}-{c}5" for c in "BCDE"], NUM),
    ("Late rate", *[f"={c}6/{at['O01']}" for c in "BCDE"], "0.00%"),
    ("Low ratings avoided (estimate)", 0, one, two, three, NUM),
    ("As share of all low ratings", *[f"={c}8/{at['O04']}" for c in "BCDE"], PCT),
    ("Orders the change touches", 0, f"={at['O09']}", f"={at['O01']}", f"={o3}", NUM),
    ("Orders touched per low rating avoided", "n/a", *[f'=IF({c}8>0,{c}10/{c}8,"n/a")' for c in "CDE"], "#,##0"),
]
for r, (name, *vals, fmt) in enumerate(table, start=5):
    put(C, f"A{r}", name, bold=r in (5, 8), wrap=True)
    for col, v in zip("BCDE", vals):
        put(C, f"{col}{r}", v, fmt, GREEN if isinstance(v, str) and "!" in v else "000000", bold=r in (5, 8)).alignment = Alignment(horizontal="right", vertical="top")
judged = [
    ("Effort (judgement)", "None", "High: deadlines must be policed across thousands of sellers", "Low: one change to the promise calculation",
     "Medium: a daily query, a message template and support time"),
    ("Main risk (judgement)", "Low ratings continue", "Sellers resist or leave", "Longer promises could lose sales. Lost sales are not in the data",
     "False alarms, and messages may not change ratings"),
    ("Parcels arrive sooner?", "No", "Yes, for some orders", "No", "No"),
]
for r, vals in enumerate(judged, start=12):
    for col, v in zip("ABCDE", vals):
        put(C, f"{col}{r}", v, wrap=True)
for r in range(5, 15):
    for col in "ABCDE":
        C[f"{col}{r}"].border = LINE
put(C, "A16", "Costs are not in the data, so there is no profit or payback figure. Orders touched stands in for scale of change.")
put(C, "A17", "Option 1 touches every missed handover in the test period. The estimates assume patterns from Jan to Aug 2018 hold.")
widths(C, 38, 24, 30, 30, 30)

# ---------- Scenarios and break-even ----------
put(B, "A1", "Does the answer survive different assumptions?", bold=True, size=14)
put(B, "A2", "Low ratings avoided in the test period, under each set of assumptions on the Inputs sheet.")
header(B, 4, ["Option", "Low", "Base", "High"])
for i, name in enumerate(["1. Enforce seller handover", "2. Longer promised dates", "3. Flag at-risk orders early"]):
    put(B, f"A{5 + i}", name)
    for col in "BCD":
        put(B, f"{col}{5 + i}", effects(col)[i], NUM, GREEN)
put(B, "A8", "Largest", bold=True)
for col in "BCD":
    put(B, f"{col}8", f"=INDEX($A$5:$A$7,MATCH(MAX({col}5:{col}7),{col}5:{col}7,0))", bold=True, wrap=True)

put(B, "A11", "Break-even for option 3", bold=True, size=12)
put(B, "A12", "Share of the waiting versus received rating gap that option 3 must close to match a rival. False-alarm harm as in use on Inputs.")
header(B, 13, ["Rival", "Rival's low ratings avoided", "Option 3 must close"])
harm = f"({o3}-{at['O02']})*Inputs!$E$11"
rivals = [
    ("Do nothing (false alarms only)", "=0"),
    ("Option 1, Base assumptions", "=C5"),
    ("Option 2, Base assumptions", "=C6"),
    ("Option 1, best case: every seller complies, whole gap closes", f"={at['O07']}*{gap}"),
    ("Option 2, best case: whole gap closes", f"={o2}*{gap}"),
]
for r, (name, f) in enumerate(rivals, start=14):
    put(B, f"A{r}", name, wrap=True)
    put(B, f"B{r}", f, NUM, GREEN if "!" in f else "000000")
    put(B, f"C{r}", f"=(B{r}+{harm})/({at['O15']}*{wait_gap})", "0.0%", GREEN)
widths(B, 58, 28, 28, 28)
chart = BarChart()
chart.type, chart.style = "bar", 10
chart.title, chart.y_axis.title = "Low ratings avoided (Jan to Aug 2018)", "Orders rated 1-2 stars"
chart.add_data(Reference(B, min_col=2, max_col=4, min_row=4, max_row=7), titles_from_data=True)
chart.set_categories(Reference(B, min_col=1, min_row=5, max_row=7))
for s, color in zip(chart.series, ("9DC3E6", "2E75B6", "1F3864")):
    s.graphicalProperties.solidFill = color
chart.roundedCorners = chart.title.overlay = chart.y_axis.title.overlay = chart.legend.overlay = False
chart.x_axis.delete = chart.y_axis.delete = False
chart.x_axis.scaling.orientation = "maxMin"
chart.y_axis.numFmt = "0"
chart.legend.position, chart.height, chart.width = "b", 9, 22
B.add_chart(chart, "A21")

# ---------- Summary ----------
put(S, "A1", "Which delivery fix should be funded first?", bold=True, size=16)
put(S, "A2", "Olist marketplace, delivered orders purchased January to August 2018")
put(S, "A4", "Recommendation (based on the default inputs)", bold=True, size=12)
put(S, "A5", "Run option 3, early flags, as a controlled pilot first. Expand it only if it beats the break-even below. "
             "It reaches customers while they are still waiting, which is when most low ratings are given, and changes far fewer orders than option 2.", wrap=True)
put(S, "A6", "This is a judgement, not a clear win. Option 3 depends on an untested assumption and makes no parcel arrive sooner. Option 2 avoids more low ratings in the Low scenario, or in Base if 4 days are added instead of 2.", wrap=True)
header(S, 8, ["Result", "0. Do nothing", "1. Seller handover", "2. Longer promises", "3. Early flags"])
for r, (name, src_row, fmt) in enumerate([("Late orders avoided", 5, NUM), ("Low ratings avoided", 8, NUM), ("Orders the change touches", 10, NUM)], start=9):
    put(S, f"A{r}", name)
    for col in "BCDE":
        put(S, f"{col}{r}", f"=Comparison!{col}{src_row}", fmt, GREEN)
put(S, "A12", '="Scenario in use: "&Inputs!B4')
put(S, "A14", "Option 3 must close this share of the rating gap:", bold=True)
put(S, "A15", "to match option 2 under Base assumptions")
put(S, "B15", "=Scenarios!C16", "0.0%", GREEN, bold=True)
put(S, "A16", "to match option 2 at its best case")
put(S, "B16", "=Scenarios!C18", "0.0%", GREEN, bold=True)
put(S, "A18", "How to use this workbook", bold=True, size=12)
for r, text in enumerate([
    "1. Inputs: pick Low, Base or High in cell B4, or change any yellow cell. Example: set B14 to 4 to add four days to every promise.",
    "2. Comparison: the four options side by side for the scenario in use.",
    "3. Scenarios: all three scenarios at once, and the break-even for option 3.",
    "4. Evidence: figures from the SQL scripts. Do not edit.",
    "Colours: blue = typed value, black = formula, green = link to another sheet, yellow = you may change it."], start=19):
    put(S, f"A{r}", text)
widths(S, 48, 18, 20, 20, 18)
for r, h in ((5, 45), (6, 30)):
    S.merge_cells(f"A{r}:E{r}")
    S.row_dimensions[r].height = h

for ws in wb:
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(out)
print("Saved", out)
