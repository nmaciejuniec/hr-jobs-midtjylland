#!/usr/bin/env python3
"""
match_skills.py — matches the Key Skills (free text) and Tools / Systems fields
of the TRACKER table (HR_Job_Market_Tracker.numbers) to the SKILLS_REF taxonomy,
using the aliases in the Aliases column of the SKILLS_REF sheet.

Output: UNMATCHED_review.csv (phrases that matched no skill, with their
counts) + a short summary in the console.

Requires: pip install numbers-parser

Usage:
    python3 match_skills.py [folder]

    folder — optional path to the folder with HR_Job_Market_Tracker.numbers
             (default: the parent folder of the script).
"""

from __future__ import annotations
import sys
import csv
import json
from pathlib import Path
from collections import Counter

from numbers_parser import Document
from skills_ref import load_skills, kw_matches


def load_aliases(folder: Path) -> dict:
    # Skills taxonomy and aliases from the SKILLS_REF sheet in the tracker (see skills_ref.py).
    _, aliases = load_skills(folder)
    return aliases


def load_tracker_rows(folder: Path) -> list[dict]:
    path = folder / "HR_Job_Market_Tracker.numbers"
    doc = Document(str(path))
    tr = doc.sheets["TRACKER"].tables[0]

    headers = [tr.cell(1, c).value for c in range(tr.num_cols)]
    col_id = headers.index("ID")
    col_title = headers.index("Job Title (English)") if "Job Title (English)" in headers else headers.index("Job Title (Raw)")
    col_key_skills = headers.index("Key Skills (free text)")
    col_tools = headers.index("Tools / Systems")

    rows = []
    for r in range(2, tr.num_rows):
        title = tr.cell(r, col_title).value
        if not title:
            continue
        rows.append(
            {
                "id": tr.cell(r, col_id).value,
                "title": title,
                "key_skills": tr.cell(r, col_key_skills).value,
                "tools": tr.cell(r, col_tools).value,
            }
        )
    return rows


def match_fragment(frag: str, aliases: dict) -> str | None:
    f = frag.lower().strip()
    for sid, keywords in aliases.items():
        for kw in keywords:
            if kw_matches(kw, f):
                return sid
    return None


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    aliases = load_aliases(folder)
    rows = load_tracker_rows(folder)

    unmatched = Counter()
    matched = Counter()
    examples = {}
    total_frags = 0

    for row in rows:
        for field_key, field_label in [
            ("key_skills", "Key Skills (free text)"),
            ("tools", "Tools / Systems"),
        ]:
            text = row[field_key]
            if not text:
                continue
            for frag in (f.strip() for f in text.split(";") if f.strip()):
                total_frags += 1
                sid = match_fragment(frag, aliases)
                if sid:
                    matched[sid] += 1
                else:
                    key = frag.lower()
                    unmatched[key] += 1
                    examples.setdefault(
                        key,
                        {
                            "display": frag,
                            "field": field_label,
                            "id": row["id"],
                            "title": row["title"],
                        },
                    )

    out_path = folder / "Skills" / "UNMATCHED_review.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["Fragment", "Mention Count", "Field", "Example Posting ID", "Example Job Title"]
        )
        for key, count in unmatched.most_common():
            ex = examples[key]
            posting_id = ex["id"]
            posting_id = round(posting_id) if isinstance(posting_id, float) else posting_id
            w.writerow([ex["display"], count, ex["field"], posting_id, ex["title"]])

    print(f"Postings processed: {len(rows)}")
    print(f"Phrases in total: {total_frags}")
    print(f"Matched: {sum(matched.values())}")
    print(f"Unmatched (occurrences): {sum(unmatched.values())}")
    print(f"Unmatched (unique phrases): {len(unmatched)}")
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
