"""Write the Power BI project (dashboard/Olist.pbip) as text files.

Usage: python build_dashboard.py <data/processed folder> <dashboard folder>
Overwrites the project files, including edits made in Power BI Desktop.
"""
import json
import sys
from pathlib import Path

data, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
DEF = SCHEMA + "item/report/definition/"
BLUE, ORANGE, INK, MUTED, GRID = "#257DE0", "#F47230", "#191919", "#666666", "#E5E5E5"
RAMP = ("#9CC4F2", "#257DE0", "#12407A")     # Low, Base, High: one hue, light to dark


def write(path, content):
    p = out / path
    p.parent.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else json.dumps(content, indent=2, ensure_ascii=False)
    p.write_text(text, encoding="utf-8", newline="\n")


# ====================== semantic model (TMDL) ======================
STATES = dict(AC="Acre", AL="Alagoas", AM="Amazonas", AP="Amapá", BA="Bahia", CE="Ceará", DF="Distrito Federal",
              ES="Espírito Santo", GO="Goiás", MA="Maranhão", MG="Minas Gerais", MS="Mato Grosso do Sul", MT="Mato Grosso",
              PA="Pará", PB="Paraíba", PE="Pernambuco", PI="Piauí", PR="Paraná", RJ="Rio de Janeiro",
              RN="Rio Grande do Norte", RO="Rondônia", RR="Roraima", RS="Rio Grande do Sul", SC="Santa Catarina",
              SE="Sergipe", SP="São Paulo", TO="Tocantins")
M_TYPE = {"dateTime": "type date", "int64": "Int64.Type", "double": "type number", "string": "type text"}


def table(name, columns, source, measures=()):
    """columns: (name, type, extra lines). measures: (name, DAX, format, description)."""
    t = [f"table {name}", ""]
    for mname, dax, fmt, desc in measures:
        t += [f"\t/// {desc}", f"\tmeasure '{mname}' = {dax}", f"\t\tformatString: {fmt}", ""]
    for cname, ctype, extra in columns:
        t += [f"\tcolumn '{cname}'", f"\t\tdataType: {ctype}", *(f"\t\t{e}" for e in extra),
              "\t\tsummarizeBy: none", f"\t\tsourceColumn: {cname}", ""]
    t += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", *(f"\t\t\t\t{x}" for x in source), ""]
    return "\n".join(t)


def csv_source(file, columns):
    types = ", ".join(f'{{"{c}", {M_TYPE[t]}}}' for c, t, _ in columns)
    return ["let", f'\tFile = Csv.Document(File.Contents(DataFolder & "\\{file}"), [Delimiter = ",", Encoding = 65001]),',
            "\tHeaders = Table.PromoteHeaders(File, [PromoteAllScalars = true]),",
            f'\tTyped = Table.TransformColumnTypes(Headers, {{{types}}}, "en-US")', "in", "\tTyped"]


orders = [("purchase_date", "dateTime", ["formatString: yyyy-mm-dd"]), ("customer_state", "string", []), ("is_late", "int64", []),
          ("days_vs_promise", "int64", []), ("handover", "string", []), ("days_in_transit", "double", []),
          ("review_score", "int64", []), ("review_timing", "string", []),
          ("arrival", "string", ["sortByColumn: arrival_order"]), ("arrival_order", "int64", ["isHidden"]), ("is_flagged", "int64", [])]
PILOT = "KEEPFILTERS('Calendar'[Date] >= DATE(2018, 1, 1) && 'Calendar'[Date] <= DATE(2018, 8, 31))"
measures = [
    ("Orders", "COUNTROWS(Orders)", "#,0", "Delivered orders with a delivery date"),
    ("Late orders", "SUM(Orders[is_late]) + 0", "#,0", "Delivered calendar date after the promised date"),
    ("Late rate", "DIVIDE([Late orders], [Orders])", "0.0%", "Late orders as a share of delivered orders"),
    ("Late rate by month", "IF(MIN('Calendar'[Date]) >= DATE(2017, 1, 1) && MAX('Calendar'[Date]) <= DATE(2018, 8, 31), [Late rate])", "0.0%", "Hides months outside Jan 2017 to Aug 2018, which have too few orders"),
    ("Late rate by state", "IF([Orders] >= 300, [Late rate])", "0.0%", "Hides states with fewer than 300 orders in the current selection"),
    ("Late rate by handover", "CALCULATE([Late rate], KEEPFILTERS(Orders[handover] <> \"Unknown\"))", "0.0%", "Leaves out the one order with no pickup date"),
    ("Average rating", "AVERAGE(Orders[review_score])", "0.00", "Latest review per order"),
    ("Rating, on time", "CALCULATE([Average rating], Orders[is_late] = 0)", "0.00", "Average rating of orders that were not late"),
    ("Rating, late", "CALCULATE([Average rating], Orders[is_late] = 1)", "0.00", "Average rating of late orders"),
    ("Before delivery", "CALCULATE([Average rating], KEEPFILTERS(Orders[review_timing] = \"Before delivery\"))", "0.00", "Average rating when the review was answered before the parcel arrived"),
    ("After delivery", "CALCULATE([Average rating], KEEPFILTERS(Orders[review_timing] = \"After delivery\"))", "0.00", "Average rating when the review was answered after the parcel arrived"),
    ("Handover met, late orders", "DIVIDE(CALCULATE([Orders], Orders[is_late] = 1, Orders[handover] = \"Met\"), CALCULATE([Orders], Orders[is_late] = 1, Orders[handover] <> \"Unknown\"))", "0.0%", "Share of late orders where the seller met the handover deadline"),
    ("Days in transit", "AVERAGE(Orders[days_in_transit])", "0.0", "Average days from carrier pickup to delivery"),
    ("Transit by month", "IF(NOT ISBLANK([Late rate by month]), [Days in transit])", "0.0", "Days in transit, Jan 2017 to Aug 2018 only"),
    ("Transit, on time", "CALCULATE([Days in transit], Orders[is_late] = 0)", "0.0", "Average days in transit, orders that were not late"),
    ("Transit, late", "CALCULATE([Days in transit], Orders[is_late] = 1)", "0.0", "Average days in transit, late orders"),
    ("Flagged orders", f"CALCULATE(SUM(Orders[is_flagged]), {PILOT})", "#,0", "Not delivered two days before the promised date. Purchases Jan to Aug 2018"),
    ("Flags that were late", f"DIVIDE(CALCULATE([Late orders], {PILOT}), [Flagged orders])", "0.0%", "Late orders as a share of flagged orders. Every late order is flagged by design"),
    ("Low", "SUM(Options[low_value])", "#,0", "Low ratings avoided, Low assumptions"),
    ("Base", "SUM(Options[base_value])", "#,0", "Low ratings avoided, Base assumptions"),
    ("High", "SUM(Options[high_value])", "#,0", "Low ratings avoided, High assumptions"),
]
sm = "Olist.SemanticModel/"
write(sm + "definition.pbism", {"$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
write(sm + "definition/database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
write(sm + "definition/model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\n"
      "annotation __PBI_TimeIntelligenceEnabled = 0\n\nref table Orders\nref table 'Calendar'\nref table State\nref table Options\n")
write(sm + "definition/expressions.tmdl", f'expression DataFolder = "{data}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')
write(sm + "definition/relationships.tmdl",
      "relationship orders_calendar\n\tfromColumn: Orders.purchase_date\n\ttoColumn: 'Calendar'.Date\n\n"
      "relationship orders_state\n\tfromColumn: Orders.customer_state\n\ttoColumn: State.Code\n")
write(sm + "definition/tables/Orders.tmdl", table("Orders", orders, csv_source("dash_orders.csv", orders), measures))
calendar = [("Date", "dateTime", ["isKey", "formatString: yyyy-mm-dd"]), ("Year", "string", []), ("Month", "string", [])]
write(sm + "definition/tables/Calendar.tmdl", table("'Calendar'", calendar, [
    "let", "\tDays = List.Dates(#date(2016, 9, 1), 791, #duration(1, 0, 0, 0)),",
    '\tBase = Table.FromList(Days, Splitter.SplitByNothing(), {"Date"}),',
    '\tDated = Table.TransformColumnTypes(Base, {{"Date", type date}}),',
    '\tYears = Table.AddColumn(Dated, "Year", each Date.ToText([Date], "yyyy"), type text),',
    '\tMonths = Table.AddColumn(Years, "Month", each Date.ToText([Date], "yyyy-MM"), type text)', "in", "\tMonths"]))
state = [("Code", "string", ["isKey"]), ("State", "string", [])]
pairs = ", ".join(f'{{"{k}", "{v}"}}' for k, v in STATES.items())
write(sm + "definition/tables/State.tmdl", table("State", state, [f"#table(type table [Code = text, State = text], {{{pairs}}})"]))
options = [("option", "string", []), ("low_value", "double", []), ("base_value", "double", []), ("high_value", "double", [])]
src = csv_source("dash_options.csv", options)
src[2] = '\tHeaders = Table.RenameColumns(Table.PromoteHeaders(File, [PromoteAllScalars = true]), {{"low", "low_value"}, {"base", "base_value"}, {"high", "high_value"}}),'
write(sm + "definition/tables/Options.tmdl", table("Options", options, src))

# ====================== report (PBIR) ======================
lit = lambda v: {"expr": {"Literal": {"Value": v}}}
txt, num = (lambda s: lit("'" + s.replace("'", "''") + "'")), (lambda n: lit(f"{n}D"))
yes, no = lit("true"), lit("false")
color = lambda c: {"solid": {"color": txt(c)}}
prop = lambda **p: [{"properties": p}]


def field(ref):
    entity, name = ref.split(".", 1)
    is_measure = entity == "Orders" and name in {m[0] for m in measures}
    return {"field": {"Measure" if is_measure else "Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}},
            "queryRef": ref, "nativeQueryRef": name}


class Page:
    def __init__(self, pid, name):
        self.pid, self.n = pid, 0
        write(f"Olist.Report/definition/pages/{pid}/page.json", {
            "$schema": DEF + "page/2.1.0/schema.json", "name": pid, "displayName": name,
            "displayOption": "FitToPage", "height": 720, "width": 1280,
            "objects": {"background": prop(color=color("#F7F7F7"), transparency=num(0))}})

    def add(self, kind, x, y, w, h, roles=None, objects=None, title=None, alt=None, sort=None, frame=True):
        self.n += 1
        name = f"{self.pid}_v{self.n:02d}"
        visual = {"visualType": kind}
        if roles:
            visual["query"] = {"queryState": {r: {"projections": [field(f) for f in fs]} for r, fs in roles.items()}}
            if sort:
                visual["query"]["sortDefinition"] = {"sort": [{"field": field(sort[0])["field"], "direction": sort[1]}]}
        visual["objects"] = objects or {}
        box = {"background": prop(show=yes if frame else no, color=color("#FFFFFF"), transparency=num(0)),
               "title": prop(show=yes, text=txt(title), fontSize=num(11), bold=yes, fontColor=color(INK), titleWrap=yes) if title else prop(show=no)}
        if alt:
            box["general"] = prop(altText=txt(alt))
        visual["visualContainerObjects"] = box
        visual["drillFilterOtherVisuals"] = True
        write(f"Olist.Report/definition/pages/{self.pid}/visuals/{name}/visual.json", {
            "$schema": DEF + "visualContainer/2.13.0/schema.json", "name": name,
            "position": {"x": x, "y": y, "z": self.n * 1000, "height": h, "width": w, "tabOrder": self.n * 1000}, "visual": visual})

    def text(self, x, y, w, h, *paras, frame=False):
        """paras: (text, size, bold, colour)"""
        ps = [{"textRuns": [{"value": t, "textStyle": {"fontFamily": "Segoe UI", "fontSize": f"{s}pt", "color": c, **({"fontWeight": "bold"} if b else {})}}]} for t, s, b, c in paras]
        self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": ps}}]}, frame=frame)

    def card(self, x, y, w, ref, label, alt):
        self.add("card", x, y, w, 92, {"Values": [f"Orders.{ref}"]},
                 {"labels": prop(fontSize=num(24), color=color(INK), labelDisplayUnits=num(1)), "categoryLabels": prop(show=no)}, label, alt)

    def slicer(self, x, y, w, ref, label):
        self.add("slicer", x, y, w, 62, {"Values": [ref]},
                 {"data": prop(mode=txt("Dropdown")), "header": prop(show=yes, text=txt(label), fontColor=color(MUTED), textSize=num(9))},
                 alt=f"Filter by {label.lower()}")

    def chart(self, kind, x, y, w, h, category, values, title, alt, colors=(BLUE,), labels=True, sort=None, size=9, maximum=None):
        objects = {
            "categoryAxis": prop(show=yes, showAxisTitle=no, fontSize=num(size), labelColor=color(MUTED)),
            "valueAxis": prop(show=no if labels else yes, showAxisTitle=no, gridlineShow=no if labels else yes, gridlineColor=color(GRID),
                              fontSize=num(9), labelColor=color(MUTED), start=num(0), **({"end": num(maximum)} if maximum else {})),
            "legend": prop(show=yes if len(values) > 1 else no, position=txt("Top"), showTitle=no, fontSize=num(9), labelColor=color(MUTED)),
            "labels": prop(show=yes if labels else no, fontSize=num(size), color=color(INK), labelDisplayUnits=num(1)),
            "dataPoint": [{"properties": {"fill": color(c)}, "selector": {"metadata": f"Orders.{v}"}} for v, c in zip(values, colors)]
            if len(values) > 1 else prop(defaultColor=color(colors[0]), fill=color(colors[0]))}
        self.add(kind, x, y, w, h, {"Category": [category], "Y": [f"Orders.{v}" for v in values]}, objects, title, alt, sort or (category, "Ascending"))


def heading(p, title, sub):
    p.text(16, 8, 860, 72, (title, 18, True, INK), (sub, 10, False, MUTED))


p = Page("overview", "Overview")
heading(p, "Late deliveries cluster in three months and a few states",
        "Olist delivered orders. Late = delivered after the promised calendar date.")
p.slicer(900, 12, 176, "Calendar.Year", "Purchase year")
p.slicer(1088, 12, 176, "State.State", "Customer state")
for i, (ref, label) in enumerate([("Orders", "Delivered orders"), ("Late orders", "Late orders"), ("Late rate", "Late rate"),
                                  ("Rating, on time", "Average rating, on time"), ("Rating, late", "Average rating, late")]):
    p.card(16 + i * 251, 88, 244, ref, label, label)
p.chart("clusteredColumnChart", 16, 192, 746, 486, "Calendar.Month", ["Late rate by month"], "Late rate by purchase month",
        "Column chart of the late rate for each purchase month from January 2017 to August 2018")
p.chart("clusteredBarChart", 774, 192, 490, 486, "State.State", ["Late rate by state"], "Late rate by customer state (300+ orders)",
        "Bar chart of the late rate for each customer state with at least 300 orders", sort=("Orders.Late rate by state", "Descending"), size=8)
p.text(16, 682, 1248, 30, ("Data: Olist Brazilian E-Commerce, CC BY-NC-SA 4.0. Months outside Jan 2017 to Aug 2018 are left out of the monthly chart: too few orders.", 9, False, MUTED))

p = Page("causes", "Why and ratings")
heading(p, "The extra time is after pickup, and waiting customers rate lowest", "These are associations in past data. They do not prove a cause.")
p.slicer(900, 12, 176, "Calendar.Year", "Purchase year")
p.slicer(1088, 12, 176, "State.State", "Customer state")
for i, (ref, label) in enumerate([("Handover met, late orders", "Late orders where seller met the deadline"), ("Transit, on time", "Days in transit, on time"),
                                  ("Transit, late", "Days in transit, late")]):
    p.card(16 + i * 419, 88, 410, ref, label, label)
p.chart("clusteredColumnChart", 16, 192, 618, 486, "Orders.arrival", ["Before delivery", "After delivery"],
        "Average rating (1-5) by arrival and by when the review was answered",
        "Column chart comparing ratings given before and after delivery, by how late the order was", (ORANGE, BLUE), maximum=5)
p.chart("clusteredColumnChart", 646, 192, 618, 237, "Calendar.Month", ["Transit by month"], "Average days in transit by purchase month",
        "Column chart of average days in transit for each purchase month", labels=False)
p.chart("clusteredBarChart", 646, 441, 618, 237, "Orders.handover", ["Late rate by handover"], "Late rate by seller handover",
        "Bar chart of the late rate when the seller met or missed the handover deadline")
p.text(16, 682, 1248, 30, ("Few early or on-the-day orders were reviewed before delivery, so those orange bars rest on small numbers. One order with no pickup date is left out of the handover chart.", 9, False, MUTED))

p = Page("options", "Options and pilot")
heading(p, "Recommendation: pilot early flags before funding anything larger", "Test period: orders purchased January to August 2018.")
p.card(16, 88, 304, "Flagged orders", "Orders flagged 2 days before promise", "Flagged orders")
p.card(330, 88, 304, "Flags that were late", "Flagged orders that were late", "Share of flagged orders that were late")
p.chart("clusteredBarChart", 16, 192, 618, 486, "Options.option", ["Low", "Base", "High"],
        "Estimated low ratings (1-2 stars) avoided, by set of assumptions", "Bar chart of estimated low ratings avoided for three options under Low, Base and High assumptions", RAMP)
p.chart("clusteredColumnChart", 646, 88, 618, 290, "Calendar.Month", ["Flags that were late"], "Share of flagged orders that were late, by purchase month",
        "Column chart of the share of flagged orders that were late for each month from January to August 2018")
p.text(646, 390, 618, 288,
       ("What to know", 13, True, INK),
       ("The estimates depend on assumptions about how sellers and customers react. They are not findings.", 12, False, INK),
       ("Longer promises come first under Low assumptions, or under Base if 4 days are added instead of 2.", 12, False, INK),
       ("Early flags do not make any parcel arrive sooner. They let the marketplace contact customers while they wait.", 12, False, INK),
       ("The pilot passes only if low ratings fall by at least 3.8 points and the result is statistically significant.", 12, False, INK),
       ("Flags were less accurate in August 2018, when promises were shorter.", 12, False, INK), frame=True)
p.text(16, 682, 1248, 30, ("Sources: model/options_model.xlsx (estimates at default inputs) and sql/08_options.sql (flags).", 9, False, MUTED))

rp = "Olist.Report/"
write(rp + "definition.pbir", {"$schema": SCHEMA + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
                               "datasetReference": {"byPath": {"path": "../Olist.SemanticModel"}}})
write(rp + "definition/version.json", {"$schema": DEF + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
write(rp + "definition/report.json", {"$schema": DEF + "report/3.3.0/schema.json", "themeCollection": {}})
write(rp + "definition/pages/pages.json", {"$schema": DEF + "pagesMetadata/1.1.0/schema.json",
                                           "pageOrder": ["overview", "causes", "options"], "activePageName": "overview"})
write("Olist.pbip", {"$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                     "artifacts": [{"report": {"path": "Olist.Report"}}], "settings": {"enableAutoRecovery": True}})
write(".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n*.pbix\n")
print("Power BI project written to", out)
