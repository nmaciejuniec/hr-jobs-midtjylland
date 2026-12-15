#!/usr/bin/env python3
"""
refresh_dashboard_data.py — exports the TRACKER table and recalculates the skills counts
into JSON files in "Dashboard - dane/", ready to embed in the dashboard.

Requires: numbers-parser
Usage: python3 refresh_dashboard_data.py  (from anywhere; the script lives in <project>/Skrypty
and reads data from the parent project folder)
"""
import json
from pathlib import Path
from collections import Counter, defaultdict
from numbers_parser import Document
from skills_ref import load_skills, kw_matches

FOLDER = Path(__file__).resolve().parent.parent  # project folder (the script lives in <project>/Skrypty)
OUT_DIR = FOLDER / "Dashboard - dane"

EXPORT_FIELDS = [
    "ID", "Date Added", "Source", "Job URL", "Job Title (English)",
    "Role Category", "Seniority – Inferred", "City", "Region",
    "Remote Policy", "Company Name", "Sector / Industry",
    "Organisation Type", "Company Size", "Language – JD Written In",
    "Language – Stated Req.",  # Danish stated as required / a plus (decision 2026-12-07)
    "Language – Assumed Req.", "Employment Type", "Repost Status", "Seen on",
    "Maternity Cover", "Date Posted (if shown)", "Salary (stated)",
    "Dedup Key",  # groups re-posted roles on the dashboard (decision 2026-12-07)
]

# Rows that are not separate postings (rules v2.5, section 8):
# Duplicate = copy from the same portal, Cross-post = the same job from the other portal,
# Refresh = the same ad (same Job ID Key) bumped again.
# They stay in the export: the dashboard can show them in the table, but KPIs and charts count only New + Repost
# (filter in the dashboard code since 2026-10-29). They are not counted in the skills counts either.
NON_UNIQUE_STATUSES = {"Duplicate", "Cross-post", "Refresh"}


def load_aliases():
    # Skills taxonomy and aliases from the SKILLS_REF sheet in the tracker (see skills_ref.py).
    return load_skills(FOLDER)


def main():
    skills_list, aliases = load_aliases()
    skill_meta = {sid: (name, cat) for sid, name, cat in skills_list}

    doc = Document(str(FOLDER / "HR_Job_Market_Tracker.numbers"))
    tr = doc.sheets["TRACKER"].tables[0]
    headers = [tr.cell(1, c).value for c in range(tr.num_cols)]
    col_idx = {}
    missing = []
    for field in EXPORT_FIELDS:
        if field in headers:
            col_idx[field] = headers.index(field)
        else:
            missing.append(field)
    if missing:
        print("WARNING: columns missing in TRACKER (check the header names):", missing)

    col_id = headers.index("ID")
    col_title = headers.index("Job Title (English)")
    col_key_skills = headers.index("Key Skills (free text)")
    col_tools = headers.index("Tools / Systems")

    export_rows = []
    date_added_values = []
    postings_with_match = 0
    postings_without_match = 0
    skill_posting_counts = Counter()

    for r in range(2, tr.num_rows):
        title = tr.cell(r, col_title).value
        if not title:
            continue

        row_out = {}
        for field in EXPORT_FIELDS:
            if field not in col_idx:
                continue
            val = tr.cell(r, col_idx[field]).value
            if field == "ID" and isinstance(val, float):
                val = round(val)
            if hasattr(val, "strftime"):  # dates in TRACKER are real date values
                val = val.strftime("%Y-%m-%d")
            row_out[field] = val
        export_rows.append(row_out)

        da = row_out.get("Date Added")
        if da:
            date_added_values.append(str(da))

        if row_out.get("Repost Status") in NON_UNIQUE_STATUSES:
            continue

        matched_skill_ids = set()
        for col in (col_key_skills, col_tools):
            text = tr.cell(r, col).value
            if not text:
                continue
            for frag in (f.strip() for f in text.split(";") if f.strip()):
                fl = frag.lower()
                for sid, keywords in aliases.items():
                    if any(kw_matches(kw, fl) for kw in keywords):
                        matched_skill_ids.add(sid)
        if matched_skill_ids:
            postings_with_match += 1
        else:
            postings_without_match += 1
        for sid in matched_skill_ids:
            skill_posting_counts[sid] += 1
        # Matched skills per posting (dashboard card "Top skills by role").
        row_out["Matched Skills"] = sorted(skill_meta[sid][0] for sid in matched_skill_ids)

    OUT_DIR.mkdir(exist_ok=True)
    tracker_out = OUT_DIR / "tracker_export_for_dashboard.json"
    with open(tracker_out, "w", encoding="utf-8") as f:
        json.dump(export_rows, f, indent=2, ensure_ascii=False)

    skills_out_list = []
    category_totals = defaultdict(int)
    for sid, count in skill_posting_counts.items():
        name, cat = skill_meta[sid]
        # Aliases go to the dashboard so the skill filter search also finds e.g. "løn" (decision 2026-12-07).
        skills_out_list.append({"name": name, "category": cat, "count": count,
                                "aliases": [a.lstrip("=").strip() for a in aliases.get(sid, [])]})
        category_totals[cat] += count
    skills_out_list.sort(key=lambda x: -x["count"])
    categories_out = [{"category": c, "count": n} for c, n in
                       sorted(category_totals.items(), key=lambda x: -x[1])]

    agg = {
        "totalPostings": sum(1 for r in export_rows if r.get("Repost Status") not in NON_UNIQUE_STATUSES),
        "totalSkillsTracked": len(skills_list),
        "postingsWithAnyMatch": postings_with_match,
        "postingsWithNoMatch": postings_without_match,
        "skills": skills_out_list,
        "categories": categories_out,
    }
    agg_out = OUT_DIR / "skills_agg_for_dashboard.json"
    with open(agg_out, "w", encoding="utf-8") as f:
        json.dump(agg, f, indent=2, ensure_ascii=False)

    print(f"Rows exported: {len(export_rows)}")
    print(f"Saved: {tracker_out}")
    print(f"Saved: {agg_out}")
    if date_added_values:
        print(f"Date Added range: {min(date_added_values)} .. {max(date_added_values)}")
    print(f"Postings with at least 1 matched skill: {postings_with_match}")
    print(f"Postings with no match: {postings_without_match}")


if __name__ == "__main__":
    main()
