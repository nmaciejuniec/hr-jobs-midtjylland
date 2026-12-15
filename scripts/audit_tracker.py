#!/usr/bin/env python3
"""
audit_tracker.py — data quality audit of the TRACKER table (HR_Job_Market_Tracker.numbers).
Changes nothing in the tracker; writes a CSV issues report to "Claude outputs/".

Usage: python3 audit_tracker.py [YYYY-MM-DD]
  optional date = rows added on or after it are marked as "new"
  (default: the day after the previous tracker_audit_*.csv report; with no report: the newest Date Added)

Changes 2026-12-14: column "Job Title (English)" (formerly Raw); allowed lists for Role Category,
Sector, languages and Status Override; Region Nationwide allowed; Portal URL check; same ad number
with a different Job ID Key; wider search for reposts with a reworded title; open flags
and prefix order in Notes; Salary (stated) format.
Change 2026-12-15: Date Posted is mandatory (missing = High).
Requires: numbers-parser
"""
import sys, csv, re, unicodedata, datetime
from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher
from numbers_parser import Document

FOLDER = Path(__file__).resolve().parent.parent
OUT = FOLDER / "Claude outputs"

ALLOWED = {
    "Source": {"Jobindex", "LinkedIn"},
    "Seniority – Inferred": {"Junior", "Mid-level", "Senior", "Lead", "Manager", "Director", "Unclear"},
    "Remote Policy": {"", "Hybrid", "On-site", "Remote"},
    "Organisation Type": {"Private company", "Public sector", "NGO"},
    "Company Size": {"Micro (<10 employees)", "Small (10-49 employees)", "Medium (50-249 employees)", "Large (250+ employees)"},
    "Employment Type": {"Full-time", "Part-time", "Temporary", "Student job", "Volunteer", "Freelance / Consultant"},
    "Region": {"Midtjylland", "Nationwide"},
    "Role Category": {"HRBP / Generalist", "Talent Acquisition", "L&D / Training", "Compensation & Benefits",
                      "HR Operations / Admin", "HR Analytics / Reporting", "HR Manager / Lead", "HR Director / Head of HR",
                      "Employee Experience", "HRIS / Systems", "Payroll", "Employee Relations / HR Legal",
                      "Health & Safety / Work Environment", "Workforce Scheduling / Staffing", "HR Internship / Student"},
    "Sector / Industry": {"Retail & Consumer Goods", "Manufacturing & Industry", "Healthcare & Life Sciences",
                          "Financial Services", "IT & Technology", "Construction & Real Estate", "Transport & Logistics",
                          "Public Sector / Government", "Education", "Energy & Utilities",
                          "Professional Services (Consulting, Legal, Accounting)", "Hospitality & Tourism",
                          "Agriculture & Food Production", "Media & Communications", "Non-profit / NGO", "Other"},
    "Language – JD Written In": {"Danish", "English", "Bilingual", "Swedish", "French"},
    "Language – Assumed Req.": {"Danish", "English", "Bilingual", "Swedish"},
    "Status Override": {"New", "Cross-post", "Refresh", "Repost", "Duplicate"},
}
# Notes: prefix order (rules v2.30; since v2.38 CHECK KOMMUNE right after CHECK HR ROLE)
NOTE_PREFIXES = ["CHECK HR ROLE", "CHECK KOMMUNE", "NEW CATEGORY?", "AGENCY:", "Unit:", "ARCHIVED", "JOBINDEX-ONLY", "EMPLOYER LINK UNAVAILABLE"]
OPEN_FLAGS = ["CHECK HR ROLE", "NEW CATEGORY?", "CHECK KOMMUNE", "NOT AN HR POSTING?", "OUTSIDE MIDTJYLLAND?"]
PORTAL_RE = re.compile(r"^https://www\.jobindex\.dk/vis-job/[hr]\d+$|^https://www\.linkedin\.com/jobs/view/\d+/$")
SALARY_RE = re.compile(r"^\d{1,3}(,\d{3})*(-\d{1,3}(,\d{3})*)? [A-Z]{3}/(month|year|hour)$")
PORTAL_SINCE = datetime.date(2026, 12, 10)  # Portal URL wymagany od v2.33
REQUIRED = ["Source", "Job URL", "Job Title (English)", "Job Title (Original)", "Role Category",
            "Seniority – Inferred", "City", "Region", "Company Name", "Organisation Type",
            "Company Size", "Language – JD Written In"]
# Employment Type may be empty when the ad does not state it (rules v2.14)
# fields that should be the same for all copies of the same job
GROUP_FIELDS = ["Role Category", "Seniority – Inferred", "Employment Type", "Organisation Type",
                "Company Size", "City", "Remote Policy", "Maternity Cover"]
COMPANY_FIELDS = ["Organisation Type", "Company Size", "Sector / Industry"]


def val(v):
    if isinstance(v, datetime.datetime): return v.date()
    if isinstance(v, float) and abs(v - round(v)) < 1e-6: return str(int(round(v)))
    return "" if v is None else str(v)


def norm(s):
    s = s.lower().replace("ø", "o").replace("æ", "ae").replace("å", "a")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\b(a/s|aps|as|i/s|p/s|denmark|danmark|group)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def main():
    doc = Document(str(FOLDER / "HR_Job_Market_Tracker.numbers"))
    tr = doc.sheets["TRACKER"].tables[0]
    h = [tr.cell(1, c).value for c in range(tr.num_cols)]
    rows = []
    for r in range(2, tr.num_rows):
        d = {h[c]: tr.cell(r, c).value for c in range(tr.num_cols) if h[c]}
        if "Job Title (Raw)" in d and "Job Title (English)" not in d:  # old header name
            d["Job Title (English)"] = d.pop("Job Title (Raw)")
        if not d.get("Job Title (English)"): continue
        d = {k: (v if isinstance(v, datetime.datetime) else val(v)) for k, v in d.items()}
        for k in ("Date Added", "Date Posted (if shown)"):
            v = d.get(k)
            if isinstance(v, datetime.datetime): d[k] = v.date()
            else:
                try: d[k] = datetime.date.fromisoformat(str(v).strip()[:10])
                except ValueError:
                    d[k] = None
                    if str(v).strip(): d["_baddate_" + k] = str(v)
        d["_row"] = r + 1
        rows.append(d)

    newest = max(d["Date Added"] for d in rows if d["Date Added"])
    if len(sys.argv) > 1:
        since = datetime.date.fromisoformat(sys.argv[1])
    else:
        prev_reports = sorted(datetime.date.fromisoformat(m.group(1)) for f in OUT.glob("tracker_audit_*.csv")
                              if (m := re.search(r"(\d{4}-\d{2}-\d{2})", f.name))
                              and datetime.date.fromisoformat(m.group(1)) < datetime.date.today())
        since = prev_reports[-1] + datetime.timedelta(days=1) if prev_reports else newest
    issues = []

    def add(d, check, sev, detail):
        issues.append({"Severity": sev, "Check": check, "Row": d["_row"], "ID": d["ID"],
                       "New": "YES" if d["Date Added"] and d["Date Added"] >= since else "",
                       "Company": d["Company Name"], "Title": d["Job Title (English)"],
                       "Status": d["Repost Status"], "Detail": detail})

    # 1. Completeness and allowed values
    ids = [d["ID"] for d in rows]
    for i, d in enumerate(rows):
        if d["ID"] != str(i + 1): add(d, "ID sequence", "High", f"expected {i+1}")
        for f in REQUIRED:
            if not str(d.get(f, "")).strip(): add(d, "Missing value", "Medium", f)
        for f, allowed in ALLOWED.items():
            v = d.get(f, "")
            if v and v not in allowed: add(d, "Unexpected value", "Medium", f"{f} = '{v}'")
        for f in ("Job Title (English)", "Job Title (Original)", "Company Name", "City", "Job URL"):
            v = d.get(f, "")
            if v != v.strip() or "  " in v: add(d, "Extra whitespace", "Medium", f"{f} = '{v}' (changes Dedup Key)")

    # 2. Logic rules
    today = datetime.date.today()
    for d in rows:
        for k in [k for k in d if str(k).startswith("_baddate_")]:
            add(d, "Unreadable date", "High", f"{k[9:]} = '{d[k]}'")
        da, dp = d["Date Added"], d["Date Posted (if shown)"]
        # Date Posted is mandatory for every row (decision 2026-12-15)
        if not dp and not d.get("_baddate_Date Posted (if shown)"):
            add(d, "Missing value", "High", "Date Posted (if shown) (mandatory since 2026-12-15)")
        if da and da > today: add(d, "Date in future", "High", f"Date Added {da}")
        if da and dp and dp > da: add(d, "Date Posted after Date Added", "High", f"posted {dp}, added {da}")
        if da and dp and (da - dp).days > 60: add(d, "Old ad", "Low", f"posted {dp}, added {da} ({(da-dp).days} d)")
        rc, sen, et = d["Role Category"], d["Seniority – Inferred"], d["Employment Type"]
        if (rc == "HR Internship / Student") != (et == "Student job"):
            add(d, "Role vs Employment Type", "Medium", f"{rc} / {et or '(blank)'}")
        if rc == "HR Internship / Student" and sen not in ("Junior", "Unclear"):
            add(d, "Role vs Seniority", "Medium", f"{rc} / {sen}")
        if rc == "HR Director / Head of HR" and sen not in ("Director", "Manager"):
            add(d, "Role vs Seniority", "Medium", f"{rc} / {sen}")
        if rc == "HR Manager / Lead" and sen in ("Junior",):
            add(d, "Role vs Seniority", "Medium", f"{rc} / {sen}")
        if d["Maternity Cover"] == "Yes" and et not in ("Temporary", ""):
            add(d, "Maternity cover vs Employment Type", "Low", f"Employment Type = {et}")
        cn = d["Company Name"]
        if re.match(r"region midtjylland\s*\(", cn.lower()):
            add(d, "Company naming rule", "Medium", "use plain 'Region Midtjylland' (rule Nov 2026)")
        if re.search(r"kommune|styrelsen|region |politi|forsvar|universitet|fængsler", cn.lower()) and d["Organisation Type"] != "Public sector":
            add(d, "Org Type check", "Low", f"'{cn}' marked {d['Organisation Type'] or '(blank)'}")
        url = d["Job URL"].lower()
        if "jobindex.dk/vis-job" in url or "jobindex.dk/jobannonce" in url:
            add(d, "URL rule", "Low", "jobindex link, not direct employer link")
        if "linkedin.com" in url:
            add(d, "URL rule", "Low", "LinkedIn link, not employer link")
        if "midtjob.dk" in url and "/ad/" not in url:
            add(d, "URL rule", "Low", "midtjob link not in /ad/ form")

        # Portal URL (v2.33)
        pu = (d.get("Portal URL") or "").strip()
        if pu:
            if not PORTAL_RE.match(pu):
                add(d, "Portal URL format", "Medium", f"'{pu}' (expected jobindex.dk/vis-job/h… or linkedin.com/jobs/view/<n>/)")
            elif ("jobindex" in pu) != (d["Source"] == "Jobindex"):
                add(d, "Portal URL vs Source", "Medium", f"Source {d['Source']}, Portal URL {pu}")
        elif da and da >= PORTAL_SINCE:
            add(d, "Missing value", "Medium", "Portal URL (required since v2.33)")

        # Notes: open flags waiting for a human decision, and prefix order
        notes = d.get("Notes / JD Summary") or ""
        flags = [f for f in OPEN_FLAGS if f in notes]
        if flags:
            add(d, "Open flag in Notes", "Low", ", ".join(flags) + " (decide, then remove the flag)")
        pos = [notes.find(p) for p in NOTE_PREFIXES if p in notes]
        if pos != sorted(pos):
            add(d, "Notes prefix order", "Low", "expected order: " + " > ".join(NOTE_PREFIXES))

        # Salary (stated) (v2.29)
        sal = (d.get("Salary (stated)") or "").strip()
        if sal and not SALARY_RE.match(sal):
            add(d, "Salary format", "Low", f"'{sal}' (expected e.g. <min>-<max> DKK/month)")

    # 3. Duplicates the formulas miss (spelling differences in the key)
    by_norm = defaultdict(list)
    for d in rows:
        t = d["Job Title (Original)"] or d["Job Title (English)"]
        by_norm[(norm(d["Company Name"]), norm(t), norm(d["City"]))].append(d)
    for grp in by_norm.values():
        keys = {g["Dedup Key"] for g in grp}
        if len(keys) > 1:
            for g in grp: add(g, "Dedup Key spelling variant", "High",
                              f"same offer after normalising, keys: {sorted(keys)}")

    # spelling variants of the same company
    comp = defaultdict(set)
    for d in rows: comp[norm(d["Company Name"])].add(d["Company Name"])
    for k, names in comp.items():
        if len(names) > 1:
            for d in rows:
                if d["Company Name"] in names:
                    add(d, "Company name variant", "Medium", f"variants: {sorted(names)}")

    # 4. Likely duplicates: same company, similar title, both counted as unique
    uniq = [d for d in rows if d["Repost Status"] in ("New", "Repost")]
    seen_pairs = set()
    for i, a in enumerate(uniq):
        for b in uniq[i+1:]:
            if norm(a["Company Name"]) != norm(b["Company Name"]) or a["Dedup Key"] == b["Dedup Key"]: continue
            if b.get("Status Override") or a.get("Status Override"): continue  # a human already decided
            pa, pb = a["Date Posted (if shown)"], b["Date Posted (if shown)"]
            if pa and pb and pa == pb and a["Source"] == b["Source"]: continue  # separate ads posted on the same day
            if norm(a["City"]) != norm(b["City"]): continue  # different offices = different jobs
            ta = norm(a["Job Title (Original)"] or a["Job Title (English)"])
            tb = norm(b["Job Title (Original)"] or b["Job Title (English)"])
            ratio = SequenceMatcher(None, ta, tb).ratio()
            da, db = a["Date Added"], b["Date Added"]
            close = da and db and abs((da - db).days) <= 90
            if ratio >= 0.75 and close:
                for x, y in ((a, b), (b, a)):
                    add(x, "Possible duplicate (similar title)", "Medium",
                        f"vs ID {y['ID']} '{y['Job Title (English)']}' ({y['Source']}, {y['City']}), similarity {ratio:.2f}")

    # Job ID Key shared by different companies = false match
    by_jid = defaultdict(list)
    for d in rows:
        if d["Job ID Key"]: by_jid[d["Job ID Key"]].append(d)
    for k, grp in by_jid.items():
        if len({norm(g["Company Name"]) for g in grp}) > 1:
            for g in grp: add(g, "Job ID Key collision", "High", f"key {k} shared by different companies")

    # Same ad number in the link but a different Job ID Key (the formula uses the whole link when there is no 6+ digit number)
    def ad_no(u):
        from urllib.parse import urlparse, parse_qs
        p = urlparse(u); host = p.netloc.lower().replace("www.", "")
        q = {k.lower(): v[0] for k, v in parse_qs(p.query).items()}
        seg = [s for s in p.path.split("/") if s]
        if seg and seg[-1].lower() in ("da", "en"): seg = seg[:-1]
        for k in ("idoffre", "projectid", "jobid", "webadid", "erid", "wdjobreqid", "no", "requisition"):
            if k in q: return host + "#" + q[k].lower()
        if ("midtjob" in host or "emply" in host) and seg: return host + "#" + seg[-1].lower()
        m = re.findall(r"\d{4,}", p.path)
        return host + "#" + m[-1] if m else ""
    by_no = defaultdict(list)
    for d in rows:
        k = ad_no(d["Job URL"])
        if k: by_no[k].append(d)
    for k, grp in by_no.items():
        if len({g["Job ID Key"] for g in grp}) > 1 and any(g["Repost Status"] == "New" for g in grp[1:]):
            det = "; ".join(f"ID {g['ID']} {g['Source']} {g['Repost Status']}" for g in grp)
            for g in grp: add(g, "Same ad number, different Job ID Key", "High", f"{k}: {det} (check Status Override)")

    # 5. Conflicts between copies of the same job
    groups = defaultdict(list)
    for d in rows: groups["dk:" + d["Dedup Key"]].append(d)
    for k, grp in by_jid.items(): groups["jid:" + k].extend(grp)
    reported = set()
    for gk, grp in groups.items():
        if len(grp) < 2: continue
        for f in GROUP_FIELDS:
            vals = {g[f] for g in grp}
            if len(vals) > 1:
                sig = (f, tuple(sorted(g["ID"] for g in grp)))
                if sig in reported: continue
                reported.add(sig)
                det = "; ".join(f"ID {g['ID']}={g[f] or '(blank)'}" for g in grp)
                nonblank = {g[f] for g in grp if g[f]}
                sev = "Low" if len(nonblank) <= 1 else ("Medium" if f == "Seniority – Inferred" else "High")
                label = f"Blank in one copy: {f}" if len(nonblank) <= 1 else f"Conflict between copies: {f}"
                for g in grp: add(g, label, sev, det)

    # 6. Same company, different company attributes
    by_comp = defaultdict(list)
    for d in rows: by_comp[d["Company Name"]].append(d)
    for c, grp in by_comp.items():
        for f in COMPANY_FIELDS:
            vals = {g[f] for g in grp if g[f]}
            if len(vals) > 1:
                for g in grp: add(g, f"Company attribute differs: {f}", "Low", f"{c}: {sorted(vals)}")

    # 7. Row order: the Repost Status formulas count "from the top", so the order decides
    #    which row is New and which is Cross-post/Refresh
    prev = None
    for d in rows:
        if prev and d["Date Added"] and prev["Date Added"] and d["Date Added"] < prev["Date Added"]:
            add(d, "Row order not chronological", "Medium",
                f"Date Added {d['Date Added']} is below ID {prev['ID']} ({prev['Date Added']}); status formulas depend on row order")
        prev = d

    # 8. Match with the weekly collection files (did the import lose or shift data?)
    by_url = defaultdict(list)
    for d in rows: by_url[d["Job URL"].strip().lower()].append(d)
    for f in sorted((FOLDER / "Chrome scrapes").glob("*.csv")) + sorted(FOLDER.glob("*_scrape_*.csv")):
        m = re.search(r"(\d{4})-?(\d{2})-?(\d{2})", f.name)
        if not m or datetime.date(*map(int, m.groups())) < since: continue
        with open(f, encoding="utf-8-sig") as fh:
            for s_row in csv.DictReader(fh):
                url = (s_row.get("Job URL") or "").strip().lower()
                if not url: continue
                matches = by_url.get(url, [])
                if not matches:
                    issues.append({"Severity": "High", "Check": "Scrape row missing in tracker", "Row": "", "ID": "",
                                   "New": "YES", "Company": s_row.get("Company Name", ""),
                                   "Title": s_row.get("Job Title (English)", ""), "Status": "",
                                   "Detail": f"{f.name}: {url}"})
                    continue
                sda = (s_row.get("Date Added") or "").strip()
                t = (next((x for x in matches if x["Source"] == s_row.get("Source") and str(x["Date Added"]) == sda), None)
                     or next((x for x in matches if x["Source"] == s_row.get("Source")), matches[-1]))
                for col, sv in s_row.items():
                    if col not in t or col in ("Date Added", "Date Posted (if shown)"): continue
                    if (sv or "").strip() != str(t[col]).strip():
                        add(t, "Differs from scrape file", "Medium", f"{f.name} | {col}: scrape '{(sv or '')[:60]}' vs tracker '{str(t[col])[:60]}'")

    OUT.mkdir(exist_ok=True)
    out = OUT / f"tracker_audit_{today.isoformat()}.csv"
    issues.sort(key=lambda x: ({"High": 0, "Medium": 1, "Low": 2}[x["Severity"]], x["New"] != "YES", x["Check"], int(x["ID"] or 0)))
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(issues[0].keys()) if issues else ["Severity"])
        w.writeheader(); w.writerows(issues)

    from collections import Counter
    print(f"Rows: {len(rows)} | new since {since}: {sum(1 for d in rows if d['Date Added'] and d['Date Added'] >= since)}")
    print(f"Issues: {len(issues)} -> {out}")
    for (sev, chk), n in sorted(Counter((i['Severity'], i['Check']) for i in issues).items()):
        nn = sum(1 for i in issues if i['Severity']==sev and i['Check']==chk and i['New'])
        print(f"  {sev:6} {chk}: {n} (new rows: {nn})")


if __name__ == "__main__":
    main()
