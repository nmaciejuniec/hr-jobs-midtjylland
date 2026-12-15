"""
skills_ref.py — shared loading of the skills taxonomy for all scripts.

Single source of truth: the SKILLS_REF sheet in HR_Job_Market_Tracker.numbers
(columns: Skill_ID | Skill_Name | Skill_Category | Aliases).

Aliases column: phrases separated by semicolons. An alias matches if its text appears
anywhere in the phrase (case-insensitive). An alias starting with '='
must match the WHOLE phrase (e.g. '=word', '=teams', '=pi').
"""
from pathlib import Path
from numbers_parser import Document

TRACKER = "HR_Job_Market_Tracker.numbers"


def load_skills(folder: Path, doc=None):
    """Returns (skills, aliases): skills = [[id, name, category], ...],
    aliases = {id: [alias, ...]}. Rows without a Skill_ID are skipped."""
    doc = doc or Document(str(Path(folder) / TRACKER))
    t = doc.sheets["SKILLS_REF"].tables[0]
    head = [str(t.cell(0, c).value or "") for c in range(t.num_cols)]
    c_id, c_name, c_cat = head.index("Skill_ID"), head.index("Skill_Name"), head.index("Skill_Category")
    c_al = next(i for i, h in enumerate(head) if h.startswith("Aliases"))
    skills, aliases = [], {}
    for r in range(1, t.num_rows):
        sid = t.cell(r, c_id).value
        if not sid:
            continue
        sid = str(sid).strip()
        skills.append([sid, str(t.cell(r, c_name).value or "").strip(), str(t.cell(r, c_cat).value or "").strip()])
        raw = str(t.cell(r, c_al).value or "")
        aliases[sid] = [a.strip().lower() for a in raw.split(";") if a.strip()]
    return skills, aliases


def kw_matches(kw: str, fragment: str) -> bool:
    kw = kw.strip().lower()
    f = fragment.strip().lower()
    if kw.startswith("="):
        return f == kw[1:].strip()
    return kw in f
