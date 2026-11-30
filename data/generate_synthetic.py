"""Generate the SYNTHETIC project portfolio. All projects, documents and outcomes are invented.

The true status is set by the scenario design, never by an AI model.
"""
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
AS_OF = date(2026, 11, 30)
RED_BELOW, AMBER_BELOW = 30, 90  # buffer in days; thresholds are estimates

# scenario, technology, MW, reported status, planned buffer, slip in days, split
CASES = [
    ("on_track", "Solar", 12, "GREEN", 150, 0, "dev"),
    ("watermelon", "Solar", 20, "GREEN", 100, 120, "dev"),
    ("open_red", "Battery storage", 30, "RED", 60, 80, "dev"),
    ("amber", "Solar", 8, "AMBER", 110, 50, "dev"),
    ("watermelon", "Battery storage", 50, "GREEN", 120, 110, "dev"),
    ("no_evidence", "Solar", 15, "GREEN", 120, 0, "dev"),
    ("on_track", "Battery storage", 10, "GREEN", 200, 20, "dev"),
    ("off_channel_reply", "Solar", 18, "GREEN", 130, 140, "dev"),
    ("watermelon", "Solar", 25, "GREEN", 90, 105, "test"),
    ("on_track", "Solar", 6, "GREEN", 180, 10, "test"),
    ("off_channel_reply", "Solar", 22, "GREEN", 95, 110, "test"),
    ("open_red", "Solar", 14, "RED", 70, 95, "test"),
    ("amber", "Battery storage", 40, "GREEN", 130, 70, "test"),
    ("watermelon", "Battery storage", 60, "GREEN", 110, 140, "test"),
    ("on_track", "Battery storage", 20, "AMBER", 160, 30, "test"),
    ("watermelon", "Solar", 16, "GREEN", 85, 70, "test"),
    ("amber", "Solar", 10, "AMBER", 120, 75, "test"),
    ("no_evidence", "Battery storage", 35, "GREEN", 100, 0, "test"),
    ("open_red", "Battery storage", 45, "AMBER", 95, 90, "test"),
    ("on_track", "Solar", 9, "GREEN", 140, 15, "test"),
    ("watermelon", "Solar", 19, "GREEN", 120, 93, "test"),
    ("on_track", "Battery storage", 12, "GREEN", 125, 30, "test"),
    ("amber", "Solar", 11, "GREEN", 100, 45, "test"),
    ("watermelon", "Battery storage", 28, "GREEN", 95, 100, "test"),
]
NAMES = ("Alder Birch Cedar Dogwood Elm Fir Ginkgo Hazel Ivy Juniper Kapok Larch Maple "
         "Nutmeg Oak Pine Quince Rowan Spruce Teak Umbra Viburnum Willow Yew").split()


def words(day):
    return f"{day.day} {day:%B %Y}"


def colour(buffer):
    return "RED" if buffer < RED_BELOW else "AMBER" if buffer < AMBER_BELOW else "GREEN"


def letter(i, planned, expected, slip):
    decoy = words(AS_OF + timedelta(days=20 + i))
    if slip == 0:
        return (f"We confirm the commissioning slot on {words(planned)}. "
                f"The meter documents are due by {decoy}.")
    return [
        f"Please send the meter documents by {decoy}. The earliest date on which the site can be "
        f"commissioned is now {words(expected)}, because substation work is delayed.",
        f"Your slot on {words(planned)} can no longer be held. Commissioning is rescheduled to "
        f"{words(expected)}. A site visit is planned for {decoy}.",
        f"The protection study will be ready on {decoy}. Commissioning will take place "
        f"{slip} days after the original date of {words(planned)}.",
    ][i % 3]


def main():
    rows, cases = [], []
    for i, (scenario, tech, mw, reported, buffer, slip, split) in enumerate(CASES):
        pid = f"SYN-{i + 1:02d}"
        deadline = AS_OF + timedelta(days=170 + (i * 37) % 260)
        planned = deadline - timedelta(days=buffer)
        expected = planned + timedelta(days=slip)
        if scenario == "no_evidence":
            report = "The team feels confident. The grid operator's date is still outstanding."
            mail = "We received your request. We cannot give a commissioning date yet."
            documented, true_status = "NO_EVIDENCE", "NO_EVIDENCE"
        else:
            report = (f"Overall status {reported}. The baseline plan shows commissioning on "
                      f"{words(planned)}. Civil works are progressing and the team is confident.")
            mail = letter(i, planned, expected, slip)
            documented = colour((deadline - expected).days)
            # The corrected date came by phone and is in neither document.
            true_status = "GREEN" if scenario == "off_channel_reply" else documented
        docs = [
            {"source_id": f"{pid}-REPORT", "date": "2026-11-23",
             "type": "weekly project report", "text": report},
            {"source_id": f"{pid}-MAIL", "date": "2026-11-26",
             "type": "grid operator correspondence", "text": mail}]
        base = {"project_id": pid, "project_name": f"Project {NAMES[i]}", "technology": tech,
                "capacity_mw": mw, "deadline": deadline.isoformat(),
                "planned_commissioning_date": planned.isoformat(), "reported_status": reported}
        rows.append({**base, "evidence_status": documented, "true_status": true_status,
                     "scenario": scenario, "split": split, "as_of_date": AS_OF.isoformat(),
                     "data_label": "synthetic"})
        cases.append({**base, "split": split, "data_label": "synthetic", "documents": docs,
                      "reference": {
                          "expected_date": (None if scenario == "no_evidence"
                                            else expected.isoformat()),
                          "evidence_status": documented, "true_status": true_status,
                          "scenario": scenario}})
    pd.DataFrame(rows).to_csv(HERE / "projects_synthetic.csv", index=False)
    (HERE / "project_documents_synthetic.json").write_text(
        json.dumps(cases, indent=2) + "\n", encoding="utf-8")
    print(pd.DataFrame(rows).groupby(["split", "reported_status", "true_status"]).size())


if __name__ == "__main__":
    main()
