# Scripts

Python scripts used in the weekly process described in [SPEC.md](../SPEC.md#3-weekly-process). They read the tracker (an Apple Numbers file) with [`numbers-parser`](https://pypi.org/project/numbers-parser/). The tracker itself is not published here, so the scripts are shown as documentation of the method; they run only against the private tracker file.

| Script | Step | What it does |
|---|---|---|
| `audit_tracker.py` | 4. Audit | Checks the whole tracker (completeness, allowed values, date logic, consistency, duplicates the formulas miss, open flags, match with the weekly collection file) and writes a CSV issues report with High / Medium / Low severity. Changes nothing in the tracker. |
| `match_skills.py` | 5. Skills | Matches each `;`-separated phrase in Key Skills and Tools / Systems to the SKILLS_REF taxonomy through its aliases, and lists the phrases that match nothing for the weekly review round. |
| `refresh_dashboard_data.py` | 6. Export | Exports the tracker to JSON and counts, per skill, the unique postings (New + Repost) that mention it. |
| `skills_ref.py` | (shared) | Reads the SKILLS_REF sheet (skill ID, name, category, aliases) and defines the matching: an alias matches when its text appears anywhere in the phrase; an alias starting with `=` must match the whole phrase. |
| `build_public.py` | 7. Publish | Turns the dashboard HTML into the public GitHub Pages copy: title, description and social-preview tags, optional hiding of salary values. |

Requirements: Python 3.10+, `numbers-parser`.

Field definitions: [docs/data-dictionary.csv](../docs/data-dictionary.csv).
