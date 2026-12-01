"""Prepare the dashboard data and build the packaged Tableau workbook (.twbx).

Requires: pip install pandas tableauhyperapi
"""
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import quoteattr as qa, escape

import pandas as pd
from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, SqlType,
                             TableDefinition, TableName, Telemetry)

ROOT = Path(__file__).resolve().parents[1]
HERE, DATA = ROOT / "dashboard", ROOT / "dashboard" / "data"
NAVY, ORANGE = "#1F5A7A", "#D1662B"
GREY = "#8A949B"  # Data colour reserved for NO_EVIDENCE.
BLUE = "#2B95FF"  # False alarm. Checked for colour-blind safety against the other data colours.
RED, AMBER, GREEN = "#C0392B", "#E3A008", "#3C8D5A"
# Assumption: the states where the fictional client builds.
CLIENT_STATES = ["Brandenburg", "Mecklenburg-Vorpommern", "Sachsen-Anhalt", "Sachsen"]


def prepare():
    DATA.mkdir(exist_ok=True)
    m = pd.read_csv(ROOT / "data/mastr_planned_units_real.csv")
    past = m.planned_commissioning_date < m.snapshot_date
    real = pd.DataFrame({
        "technology": m.technology, "federal_state": m.federal_state,
        "planned_year": m.planned_commissioning_date.str[:4],
        "timing": past.map({True: "Planned date has passed", False: "Planned date ahead"}),
        "capacity_gw": m.gross_capacity_mw / 1000,
        "past_capacity_mw": m.gross_capacity_mw.where(past, 0),
        "past_share": past.astype(int), "data_label": "real"})

    projects = pd.read_csv(ROOT / "data/projects_synthetic.csv")
    runs = pd.concat(pd.read_csv(ROOT / f"langsmith/results_{s}_synthetic.csv")
                     for s in ("dev", "test"))
    p = projects.merge(runs[["project_id", "predicted_status"]], on="project_id",
                       validate="one_to_one")
    assert len(p) == len(projects)
    status = pd.concat([
        pd.DataFrame({"status_view": view, "status": p[col].str.replace("_", " ")})
        for view, col in (("1. Reported by team", "reported_status"),
                          ("2. Based on evidence", "predicted_status"))])
    status["projects"], status["data_label"] = 1, "synthetic"
    # The legend below chart 3 is fixed text, so the statuses in each bar must match it.
    names = {name for name, _ in STATUS_ORDER}
    shown = status.groupby("status_view").status.agg(set)
    assert shown["1. Reported by team"] == names - {"NO EVIDENCE"}
    assert shown["2. Based on evidence"] == names

    hidden = p[(p.reported_status == "GREEN") & (p.predicted_status == "RED")]
    hidden = pd.DataFrame({
        "project": hidden.project_id + " " + hidden.project_name.str.replace("Project ", ""),
        "capacity_mw": hidden.capacity_mw,
        "review_result": (hidden.true_status == "RED").map(
            {True: "Real risk", False: "False alarm"}), "data_label": "synthetic"})

    flagged, red = p.predicted_status == "RED", p.true_status == "RED"
    flags = pd.DataFrame({
        "outcome": ["Real risks found", "False alarms", "Real risks missed"],
        "projects": [int((flagged & red).sum()), int((flagged & ~red).sum()),
                     int((~flagged & red).sum())], "data_label": "synthetic"})
    tables = {"mastr_real": real, "status_synthetic": status,
              "hidden_risk_synthetic": hidden, "flag_results_synthetic": flags}
    for name, df in tables.items():
        df.to_csv(DATA / f"{name}.csv", index=False)
    print(real.groupby("technology").agg(gw=("capacity_gw", "sum"), past=("past_share", "mean"),
                                         past_mw=("past_capacity_mw", "sum")))
    print("All:", len(real), "units;", round(real.capacity_gw.sum(), 2), "GW; past date:",
          int(real.past_share.sum()), "units,", round(real.past_share.mean() * 100, 1), "%,",
          round(real.past_capacity_mw.sum() / 1000, 2), "GW")
    client = real[real.federal_state.isin(CLIENT_STATES)]
    assert set(client.federal_state) == set(CLIENT_STATES)
    print(client.groupby("federal_state").past_capacity_mw.sum().sort_values(ascending=False))
    print("Client states, past date:", int(client.past_share.sum()), "units,",
          round(client.past_capacity_mw.sum()), "MW")
    print(status.groupby(["status_view", "status"]).size(), hidden, flags, sep="\n")
    return tables


CAPTIONS = {"capacity_gw": "Planned capacity (GW)", "past_capacity_mw": "Capacity (MW)",
            "past_share": "Share of units", "projects": "Projects", "capacity_mw": "Capacity (MW)",
            "federal_state": "Federal state", "planned_year": "Planned year"}
FORMATS = {"capacity_gw": "n#,##0.0", "past_capacity_mw": "n#,##0", "past_share": "p0%",
           "projects": "n#,##0", "capacity_mw": "n#,##0"}
COLOURS = {
    ("mastr_real", "timing"): {"Planned date has passed": ORANGE, "Planned date ahead": NAVY},
    ("status_synthetic", "status"): {"RED": RED, "AMBER": AMBER, "GREEN": GREEN,
                                     "NO EVIDENCE": GREY},
    ("hidden_risk_synthetic", "review_result"): {"Real risk": RED, "False alarm": BLUE},
}
LEGENDS = {"timing": ". Orange: date has passed",
           "review_result": ". Red: real risk; blue: false alarm"}
# title, table, dimension, measure, aggregation, orientation, colour field, fixed colour
SHEETS = [
    ("1. One in three units has passed its planned date", "mastr_real", "technology",
     "past_share", "Avg", "h", None, ORANGE),
    ("2. In our four states, about 1.3 GW has passed its planned date", "mastr_real", "federal_state",
     "past_capacity_mw", "Sum", "h", None, ORANGE),
    ("3. Evidence shows more red projects than reported", "status_synthetic", "status_view",
     "projects", "Sum", "h", "status", None),
    ("4. Projects reported green, flagged red", "hidden_risk_synthetic", "project",
     "capacity_mw", "Sum", "h", "review_result", None),
    ("5. Red flags still need a PM check", "flag_results_synthetic", "outcome",
     "projects", "Sum", "h", None, NAVY),
]
# Legend for chart 3, in the order of the bar segments. "NO EVIDENCE 2" is too wide for its bar.
STATUS_ORDER = [("RED", RED), ("NO EVIDENCE", GREY), ("GREEN", GREEN), ("AMBER", AMBER)]
AXIS_TITLES = {"past_share": "Share of units past planned date (%)"}
FILTERS = {"federal_state": CLIENT_STATES}
SHEET_CAPTIONS = {"federal_state": "Client states are an assumption for a fictional company."}


def ds(table):
    return f"federated.{table}"


def kind(series):
    return "string" if series.dtype.kind not in "if" else "integer" if series.dtype.kind == "i" else "real"


def column(name, series):
    k = kind(series)
    role = ("role='dimension' type='nominal'" if k == "string"
            else "role='measure' type='quantitative'")
    fmt = f" default-format='{FORMATS[name]}'" if name in FORMATS else ""
    caption = CAPTIONS.get(name, name.replace("_", " ").capitalize())
    return f"<column caption={qa(caption)} datatype='{k}'{fmt} name='[{name}]' {role} />"


def datasource(table, df):
    cols = "".join(f"<column datatype='{kind(df[c])}' name='{c}' ordinal='{i}' />"
                   for i, c in enumerate(df.columns))
    style = instances = ""
    for (t, field), colours in COLOURS.items():
        if t == table:
            maps = "".join(f"<map to='{c}'><bucket>&quot;{v}&quot;</bucket></map>"
                           for v, c in colours.items())
            style = ("<style><style-rule element='mark'><encoding attr='color' "
                     f"field='[none:{field}:nk]' type='palette'>{maps}</encoding>"
                     "</style-rule></style>")
            instance = (f"<column-instance column='[{field}]' derivation='None' "
                        f"name='[none:{field}:nk]' pivot='key' type='nominal' />")
            instances, style = instance, style
    return (f"<datasource caption='{table}' inline='true' name='{ds(table)}' version='18.1'>"
            "<connection class='federated'><named-connections>"
            f"<named-connection caption='{table}' name='textscan.{table}'>"
            f"<connection class='textscan' directory='Data/dashboard' filename='{table}.csv' "
            "password='' server='' /></named-connection></named-connections>"
            f"<relation connection='textscan.{table}' name='{table}.csv' "
            f"table='[{table}#csv]' type='table'>"
            "<columns character-set='UTF-8' header='yes' locale='en_US' separator=','>"
            f"{cols}</columns></relation></connection><aliases enabled='yes' />"
            + "".join(column(c, df[c]) for c in df.columns) + instances
            + "<extract count='-1' enabled='true' units='records'><connection access_mode='readonly' "
            "author-locale='en_US' "
            f"class='hyper' dbname='Data/dashboard/{table}.hyper' default-settings='hyper' "
            "schema='Extract' sslmode='' tablename='Extract' "
            "update-time='11/30/2026 03:00:00 PM' username='tableau_internal_user'>"
            "<relation name='Extract' table='[Extract].[Extract]' type='table' />"
            "</connection></extract>" + style + "</datasource>")


def write_hyper(tables, folder):
    """Create one Tableau extract per table. Tableau Public requires extracts."""
    types = {"string": SqlType.text(), "integer": SqlType.big_int(), "real": SqlType.double()}
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU,
                      parameters={"log_config": ""}) as hyper:
        for table, df in tables.items():
            with Connection(hyper.endpoint, str(folder / f"{table}.hyper"),
                            CreateMode.CREATE_AND_REPLACE) as con:
                con.catalog.create_schema("Extract")
                definition = TableDefinition(TableName("Extract", "Extract"), [
                    TableDefinition.Column(c, types[kind(df[c])]) for c in df.columns])
                con.catalog.create_table(definition)
                with Inserter(con, definition) as inserter:
                    inserter.add_rows(df.astype(object).values.tolist())
                    inserter.execute()


def worksheet(spec, df):
    title, table, dim, measure, agg, orient, colour, fixed = spec
    src, d = ds(table), f"[none:{dim}:nk]"
    m = f"[{agg.lower()}:{measure}:qk]"
    fields = dict.fromkeys([dim, measure] + ([colour] if colour else []))
    deps = "".join(column(f, df[f]) for f in fields)
    for f in [dim] + ([colour] if colour else []):
        deps += (f"<column-instance column='[{f}]' derivation='None' name='[none:{f}:nk]' "
                 "pivot='key' type='nominal' />")
    deps += (f"<column-instance column='[{measure}]' derivation='{agg}' name='{m}' "
             "pivot='key' type='quantitative' />")
    sort = (f"<shelf-sorts><shelf-sort-v2 dimension-to-sort='[{src}].{d}' direction='DESC' "
            f"is-on-innermost-dimension='true' measure-to-sort-by='[{src}].{m}' shelf='rows' />"
            "</shelf-sorts>" if dim in ("federal_state", "project") else "")
    enc = f"<color column='[{src}].[none:{colour}:nk]' />" if colour else ""
    enc += f"<text column='[{src}].{m}' />"
    mark = f"<format attr='mark-color' value='{fixed}' />" if fixed else ""
    dim_ref, m_ref = f"[{src}].{d}", f"[{src}].{m}"
    rows, cols = (dim_ref, m_ref) if orient == "h" else (m_ref, dim_ref)
    filters = slices = ""
    if dim in FILTERS:
        members = "".join(f"<groupfilter function='member' level='{d}' member={qa(f'"{v}"')} />"
                          for v in FILTERS[dim])
        filters = (f"<filter class='categorical' column='{dim_ref}'><groupfilter function='union' "
                   "user:ui-domain='database' user:ui-enumeration='inclusive' "
                   f"user:ui-marker='enumerate'>{members}</groupfilter></filter>")
        slices = f"<slices><column>{dim_ref}</column></slices>"
    style = "<style />"
    if measure in AXIS_TITLES:
        style = ("<style><style-rule element='axis'><format attr='title' class='0' "
                 f"field='{m_ref}' scope='{'cols' if orient == 'h' else 'rows'}' "
                 f"value={qa(AXIS_TITLES[measure])} /></style-rule></style>")
    caption = (f"<caption><formatted-text><run>{escape(SHEET_CAPTIONS[dim])}</run>"
               "</formatted-text></caption>" if dim in SHEET_CAPTIONS else "")
    label = "Real data: MaStR, 30 Nov 2026" if table == "mastr_real" else "SYNTHETIC data"
    label += LEGENDS.get(colour, "")
    return (f"<worksheet name={qa(title)}><layout-options><title><formatted-text>"
            f"<run bold='true' fontsize='12'>{escape(title)}</run><run>&#198;&#10;</run>"
            f"<run fontcolor='#66717A' fontsize='9'>{label}</run>"
            f"</formatted-text></title>{caption}</layout-options><table><view><datasources>"
            f"<datasource caption='{table}' name='{src}' /></datasources>"
            f"<datasource-dependencies datasource='{src}'>{deps}</datasource-dependencies>"
            f"{filters}{sort}{slices}<aggregation value='true' /></view>{style}<panes><pane>"
            "<view><breakdown value='auto' /></view><mark class='Bar' />"
            f"<encodings>{enc}</encodings><style><style-rule element='mark'>"
            f"<format attr='mark-labels-show' value='true' />{mark}"
            "</style-rule></style></pane></panes>"
            f"<rows>{rows}</rows><cols>{cols}</cols></table></worksheet>")


def build(tables):
    name = "Evidence-Based PMO"
    boxes = [(0, 9000, 50000, 28000), (50000, 9000, 50000, 28000),
             (0, 37000, 50000, 35000), (50000, 37000, 50000, 39000), (0, 76000, 60000, 20000)]
    legend = "".join(f"<run fontsize='11' fontcolor='{c}'>&#9632;</run><run fontsize='10'> {s}   </run>"
                     for s, c in STATUS_ORDER)
    zones = "".join(
        f"<zone h='{h}' id='{i + 10}' name={qa(s[0])} "
        f"{'show-caption=' + qa('true') + ' ' if s[2] in SHEET_CAPTIONS else ''}"
        f"w='{w}' x='{x}' y='{y}' />"
        for i, (s, (x, y, w, h)) in enumerate(zip(SHEETS, boxes)))
    notes = [
        (40, 0, 0, 100000, 9000, "<run bold='true' fontsize='20' fontcolor='#1F5A7A'>"
         "Which projects need attention, and what is the evidence?</run><run>&#198;&#10;</run>"
         "<run fontsize='11'>Chart 1 uses real registry data for Germany, and chart 2 for four "
         "federal states. Charts 3 to 5 use SYNTHETIC projects to show how the AI works.</run>"),
        (41, 60000, 76000, 40000, 20000, "<run bold='true' fontsize='12'>How to read this</run>"
         "<run>&#198;&#10;</run><run fontsize='10'>The AI finds a date and its source. Fixed "
         "rules set the colour. A project manager approves every status. False alarms happen "
         "when an update is missing from the documents.</run>"),
        (43, 0, 72000, 50000, 4000, "<run fontsize='10'>Left to right:   </run>" + legend
         + "<run>&#198;&#10;</run><run fontsize='9' fontcolor='#66717A'>"
         "Teams do not report NO EVIDENCE, so bar 1 has only the other three statuses.</run>"),
        (42, 0, 96000, 100000, 4000, "<run fontsize='9' fontcolor='#66717A'>Source: "
         "Marktstammdatenregister, Bundesnetzagentur, DL-DE-BY-2.0; filtered. Units above 1 MW. "
         "A passed date does not prove a delay, because the entry may be out of date.</run>")]
    zones += "".join(
        f"<zone h='{h}' id='{i}' type-v2='text' w='{w}' x='{x}' y='{y}'>"
        f"<formatted-text>{t}</formatted-text></zone>" for i, x, y, w, h, t in notes)
    cards = ("<cards><edge name='left'><strip size='160'><card type='pages' />"
             "<card type='filters' /><card type='marks' /></strip></edge><edge name='top'>"
             "<strip size='2147483647'><card type='columns' /></strip>"
             "<strip size='2147483647'><card type='rows' /></strip>"
             "<strip size='31'><card type='title' /></strip></edge></cards>")
    windows = "".join(f"<window class='worksheet' name={qa(s[0])}>{cards}</window>" for s in SHEETS)
    viewpoints = "".join(
        f"<viewpoint name={qa(s[0])}><zoom type='entire-view' /></viewpoint>" for s in SHEETS)
    xml = ("<?xml version='1.0' encoding='utf-8' ?>\n"
           "<workbook original-version='18.1' source-build='2026.3.2 (20263.26.1120.1648)' "
           "source-platform='win' version='18.1' "
           "xmlns:user='http://www.tableausoftware.com/xml/user'>"
           "<document-format-change-manifest><IntuitiveSorting /><IntuitiveSorting_SP2 />"
           "</document-format-change-manifest><preferences /><datasources>"
           + "".join(datasource(t, df) for t, df in tables.items()) + "</datasources><worksheets>"
           + "".join(worksheet(s, tables[s[1]]) for s in SHEETS) + "</worksheets><dashboards>"
           f"<dashboard name='{name}'><style />"
           "<size maxheight='1100' maxwidth='1250' minheight='1100' minwidth='1250' "
           "sizing-mode='fixed' /><zones><zone h='100000' id='1' type-v2='layout-basic' "
           f"w='100000' x='0' y='0'>{zones}</zone></zones></dashboard></dashboards>"
           f"<windows source-height='30'>{windows}<window class='dashboard' maximized='true' "
           f"name='{name}'><viewpoints>{viewpoints}</viewpoints><active id='-1' /></window>"
           "</windows></workbook>")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(
            HERE / "dashboard.twbx", "w", zipfile.ZIP_DEFLATED) as z:
        write_hyper(tables, Path(tmp))
        z.writestr("dashboard.twb", xml)
        for t in tables:
            z.write(DATA / f"{t}.csv", f"Data/dashboard/{t}.csv")
            z.write(Path(tmp) / f"{t}.hyper", f"Data/dashboard/{t}.hyper")
    print("Built dashboard.twbx")


if __name__ == "__main__":
    build(prepare())
