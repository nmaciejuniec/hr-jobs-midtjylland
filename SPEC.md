# HR Jobs in Midtjylland: specification and case study

*How a weekly tracker of HR job postings in Region Midtjylland, Denmark, was designed, built and kept accurate.*

- **Author:** Natalia Maciejuniec
- **Live dashboard:** https://nmaciejuniec.github.io/hr-jobs-midtjylland/
- **Data collected since:** 1 September 2026, updated weekly
- **Spec version:** 1.1 (14 December 2026), matches data-collection rules v2.38

## TL;DR

- **What:** a weekly tracker and public dashboard of HR job postings in Region Midtjylland, Denmark, from Jobindex and LinkedIn, collected since 1 September 2026.
- **Scale:** over 450 collected rows, reduced to 337 unique postings by mid-December 2026 through a written deduplication logic (cross-posts, refreshes and reposts).
- **How:** one versioned rule set (35-column data model, closed value lists, classification rules) applied to both sources, AI-assisted extraction with human review of flagged cases, and a weekly automated audit.
- **Output:** a static, cross-filtered dashboard on GitHub Pages with 11 KPIs, each defined in this document, aimed at HR job seekers and HR professionals.
- **Why it matters:** it is a working example of HR data modelling, data quality, KPI design and responsible use of AI, built end to end by one person.

![The dashboard: key figures and roles section](docs/dashboard-screenshot.png)

---

## Contents

0. [What this project demonstrates](#0-what-this-project-demonstrates)
1. [Problem and goal](#1-problem-and-goal)
2. [Data sources and scope](#2-data-sources-and-scope)
3. [Weekly process](#3-weekly-process)
4. [Data model (data dictionary)](#4-data-model-data-dictionary)
5. [Classification rules](#5-classification-rules)
6. [Deduplication: unique postings, cross-posts, refreshes and reposts](#6-deduplication-unique-postings-cross-posts-refreshes-and-reposts)
7. [Metric and KPI definitions](#7-metric-and-kpi-definitions)
8. [Dashboard design](#8-dashboard-design)
9. [Data quality](#9-data-quality)
10. [Role of AI and human decisions](#10-role-of-ai-and-human-decisions)
11. [Privacy and publishing rules](#11-privacy-and-publishing-rules)
12. [Limitations](#12-limitations)
13. [Lessons learned and next steps](#13-lessons-learned-and-next-steps)
14. [Glossary](#14-glossary)

---

## 0. What this project demonstrates

This project was built end to end by one person with an HR and HR-analytics background. It shows the skills used in HR Data Analyst and HRIS Specialist roles:

| Skill | Where it shows in this project |
|---|---|
| **Data modelling and data dictionary** | A 35-column tracker with defined fields, closed value lists and calculated keys ([section 4](#4-data-model-data-dictionary)). |
| **Business rules and classification logic** | Written, versioned rules for role category, seniority, Danish language requirement, work setup, sector and more ([section 5](#5-classification-rules)). |
| **Master data and deduplication** | Matching keys, status logic for duplicates, cross-posts, refreshes and reposts, plus a manual override column ([section 6](#6-deduplication-unique-postings-cross-posts-refreshes-and-reposts)). |
| **KPI definition** | Every number on the dashboard has a written definition, a denominator and a reason ([section 7](#7-metric-and-kpi-definitions)). |
| **Data quality and validation** | A weekly automated audit with about 30 checks, allowed-value lists and a log of confirmed exceptions ([section 9](#9-data-quality)). |
| **Dashboard and data-visualisation design** | KPI tiles, cross-filtering, accessible charts and plain-language labels, designed for job seekers and HR professionals ([section 8](#8-dashboard-design)). |
| **Taxonomy management** | A skills reference list (100 skills in 8 categories) with aliases, reviewed in weekly rounds. |
| **Process design and automation** | A repeatable weekly pipeline: scheduled collection, structured intake, Python scripts for export, audit and skills matching. |
| **Change management and documentation** | Versioned rule set (v2.4 to v2.38) with a changelog that records each decision and the case behind it. |
| **Responsible use of AI** | AI does extraction and first classification; ambiguous cases are flagged and decided by a human ([section 10](#10-role-of-ai-and-human-decisions)). |
| **Privacy by design** | No personal data is collected; publishing rules are written down ([section 11](#11-privacy-and-publishing-rules)). |

Tools: Apple Numbers (tracker and formulas), Python (`numbers-parser`, data export and audit scripts), HTML/CSS/JavaScript (dashboard, no framework), GitHub Pages (hosting), Claude (AI assistant for collection, extraction and code).

**In this repository**

| Path | What it is |
|---|---|
| [`index.html`](index.html) | The dashboard (one static page with the data embedded) |
| [`SPEC.md`](SPEC.md) | This document |
| [`docs/data-dictionary.csv`](docs/data-dictionary.csv) | All 35 tracker columns: kind, type, allowed values, definition, rule version |
| [`scripts/`](scripts/) | The Python scripts for audit, skills matching, export and publishing |

---

## 1. Problem and goal

There was no simple way to see what the HR job market in Region Midtjylland looks like: which HR roles are in demand, at what level, which skills and systems employers ask for, where the jobs are, and how often the Danish language is required. Job portals show single postings, not the market.

**Goal:** collect every HR job posting in Region Midtjylland published on Jobindex and LinkedIn each week, describe each one with the same structured fields, and publish a dashboard that answers:

1. How many HR jobs are posted, and is the pace changing?
2. Which HR roles and seniority levels are in demand?
3. Which skills and HR systems do employers ask for?
4. Where are the jobs, and is hybrid or remote work offered?
5. How often is the Danish language required, and which employers hire without it?
6. Who is hiring (sector, employer type, company size), and which roles are posted again and again?

**Audience:** HR job seekers in the region (including internationals), HR professionals and recruiters.

---

## 2. Data sources and scope

| | Jobindex | LinkedIn |
|---|---|---|
| **What** | Jobindex category *Ledelse → Personale* (HR), filtered to Region Midtjylland | HR job postings found by daily manual search |
| **How often** | Weekly, Monday morning | Daily |
| **How collected** | Weekly collection with an AI browser assistant from the "past 7 days" results, plus a check of the Jobindex archive for postings that closed during the week. Read-only, one page at a time, at a human pace | Found by hand (no automated collection on LinkedIn); the posting text is pasted into an intake form ("Job Posting Intake"), where AI extracts the fields |
| **Date Posted** | The "PUBLISHED" date on the listing card in the Jobindex results list | The date the posting appeared on LinkedIn |

**In scope**

- Job postings for HR work (see the role rules in [5.1](#51-is-it-hr-work)) with a workplace in Region Midtjylland (its 19 municipalities). Fully remote or nationwide roles are not searched for separately; the few that turn up in the regional searches are kept (see [5.6](#56-location)).
- Civilian and "military or civilian" HR posts at Forsvaret (Danish Defence) and Hjemmeværnet.
- Unpaid volunteer HR roles (marked `Volunteer`, see [5.9](#59-employment-type)).
- Student jobs and internships in HR.

**Out of scope**

- Jobs that are not HR work, for example jobcentre consultants who serve job seekers, union advisers who serve members, managers of non-HR teams, health and safety roles on construction projects.
- Purely military posts.
- Jobs where the actual workplace is outside Midtjylland.
- Other portals (Jobnet, company career sites without a portal posting).

**Collection period:** from 1 September 2026, ongoing.

---

## 3. Weekly process

```
1. Collect      Jobindex collection (Mon)  +  LinkedIn intake (daily)
                        │                         │
2. Structure    26-column CSV, same rules for both sources
                        │
3. Load         Paste as one block into the tracker; formulas add ID, keys and status
                        │
4. Audit        audit_tracker.py → issues report → manual fixes and status overrides
                        │
5. Skills       match_skills.py → unmatched phrases → taxonomy review round
                        │
6. Export       refresh_dashboard_data.py → tracker JSON + skills JSON
                        │
7. Publish      Dashboard rebuilt with the new data → GitHub Pages
                        │
8. Share        Weekly LinkedIn post with new postings since the last post
```

1. **Collect.** Once a week, on Monday, an AI browser assistant collects the new HR postings from Jobindex, read-only and at a human pace. Posting texts are not republished; every posting on the dashboard links to the original posting. LinkedIn postings are found by hand during the week and added through the intake form.
2. **Structure.** Both sources produce the same 26 fields with the same rules. The rules live in one versioned document, and the same wording is used in the Jobindex collection instructions and in the intake form, so the two sources never drift apart.
3. **Load.** The CSV is pasted as one block into the tracker. Calculated columns (ID, Dedup Key, Job ID Key, Repost Status, Seen on, Maternity Cover) are formulas and are never pasted over. A dated backup is made before every edit.
4. **Audit.** A Python script checks the whole tracker and writes an issues report. Each issue is either fixed, confirmed as a known exception, or resolved with a manual status override.
5. **Skills.** A script matches the free-text skills and tools of each posting to the skills reference list. Phrases that match nothing are reviewed: they become an alias of an existing skill, a new skill, or are left out.
6. **Export.** A script exports the tracker and the skills counts to JSON.
7. **Publish.** The JSON is embedded in a single static HTML page, which is pushed to GitHub Pages.
8. **Share.** A short weekly LinkedIn post lists the new postings since the previous post.

---

## 4. Data model (data dictionary)

The same definitions as a table: [docs/data-dictionary.csv](docs/data-dictionary.csv).

One row = one publication of a job posting on one portal. The same job can therefore have several rows (on both portals, or bumped again); [section 6](#6-deduplication-unique-postings-cross-posts-refreshes-and-reposts) explains how rows become unique postings.

### 4.1 Entered fields (26, from the weekly collection or the intake form)

| # | Field | Type / allowed values | Definition |
|---|---|---|---|
| 1 | **Date Added** | Date | The day the row was collected. |
| 2 | **Source** | `Jobindex`, `LinkedIn` | The portal where this row was found. |
| 3 | **Job URL** | URL | The employer's own job page (tracking parameters removed). If the posting exists only on the portal, or the employer page does not work, the portal link is used and Notes says so. |
| 4 | **Job Title (English)** | Text | Close, word-for-word English translation of the original title, so the same job gets the same title from both portals. Employer, unit and place names stay untranslated. If the employer gives an English title, it is used as is. Maternity covers get " (Maternity Cover)" added. |
| 5 | **Role Category** | One of 15 values ([5.2](#52-role-category)) | The HR function of the role. |
| 6 | **Seniority – Stated** | Text | The experience requirement as written in the posting (translated), e.g. "5+ years experience". Empty if not stated. |
| 7 | **Seniority – Inferred** | `Junior`, `Mid-level`, `Senior`, `Lead`, `Manager`, `Director`, `Unclear` | Level judged from the posting text ([5.3](#53-seniority)). |
| 8 | **City** | Municipality name, `Remote`, `Nationwide` or region name | The **municipality (kommune)** of the workplace, not the town ([5.6](#56-location)). |
| 9 | **Region** | `Midtjylland`, `Nationwide` | `Nationwide` for remote or all-Denmark roles. |
| 10 | **Remote Policy** | `On-site`, `Hybrid`, `Remote`, empty | Work setup ([5.5](#55-work-setup-remote-policy)). |
| 11 | **Company Name** | Text | The actual employer, short brand name, no legal form ([5.7](#57-employer-fields)). |
| 12 | **Sector / Industry** | One of 16 values ([5.7](#57-employer-fields)) | The employer's sector. |
| 13 | **Organisation Type** | `Private company`, `Public sector`, `NGO` | |
| 14 | **Company Size** | `Micro (<10 employees)`, `Small (10-49 employees)`, `Medium (50-249 employees)`, `Large (250+ employees)` | EU SME size bands; never an exact headcount. |
| 15 | **Language – JD Written In** | `Danish`, `English`, `Bilingual`, `Swedish` (rare: other) | The language of the posting text. |
| 16 | **Language – Stated Req.** | Text | The language requirements as written in the posting (translated). Empty if none. |
| 17 | **Language – Assumed Req.** | `Danish`, `English`, `Bilingual`, `Swedish` | The working language implied by the posting ([5.4](#54-danish-language-requirement)). |
| 18 | **Key Skills (free text)** | Text, `;`-separated | Skills and competencies named in the posting, in English. |
| 19 | **Tools / Systems** | Text, `;`-separated | Named systems, e.g. SAP SuccessFactors, Workday, Power BI. |
| 20 | **Certifications Req.** | Text | Required certifications. Empty if none. |
| 21 | **Employment Type** | `Full-time`, `Part-time`, `Temporary`, `Student job`, `Volunteer`, `Freelance / Consultant`, empty | [5.9](#59-employment-type). Empty if the posting does not say (full-time is never assumed). |
| 22 | **Date Posted (if shown)** | Date | The date the posting appeared **on the portal** ([5.8](#58-date-posted)). |
| 23 | **Notes / JD Summary** | Text | 1–2 sentence summary, with flags first ([5.11](#511-notes-and-flags)). |
| 24 | **Job Title (Original)** | Text | The headline exactly as written in the posting, in its original language. Used for duplicate detection, so it is never shortened or corrected. |
| 25 | **Salary (stated)** | Text | Filled **only** when the posting gives a concrete figure or range in numbers, in a fixed format: `<min>-<max> <currency>/<period>`. Vague wording ("competitive salary", "according to collective agreement") stays empty. |
| 26 | **Portal URL** | URL | The posting on the portal, which keeps the posting text after it closes: `jobindex.dk/vis-job/<h…/r…>` or `linkedin.com/jobs/view/<number>/`. Required since 10 December 2026. |

**General rules for all fields**

- All values are in English, whatever the language of the posting. Names of companies, systems, certifications, municipalities and regions stay as written (with æ, ø, å).
- Nothing is invented: if the posting does not support a value, the field stays empty.
- Company Size, Sector and Organisation Type describe the employer, so they are checked once per company (Danish company register CVR first, then the company's own page) and applied to all its rows.

### 4.2 Calculated fields (tracker formulas)

| Field | Formula logic |
|---|---|
| **ID** | Row number in the tracker, starting at 1. |
| **Dedup Key** | Company Name, Job Title (Original) and City joined with a "\|" separator, in lower case (e.g. `employer\|hr partner\|aarhus`). Identifies "the same role at the same employer in the same place". Falls back to the English title if the original is empty. |
| **Job ID Key** | The first number of 6 or more digits in the Job URL (the employer's or portal's listing number); otherwise the whole URL in lower case. Identifies "the same listing". |
| **Repost Status** | `New`, `Cross-post`, `Refresh`, `Repost`, `Duplicate` ([section 6](#6-deduplication-unique-postings-cross-posts-refreshes-and-reposts)). The Status Override value wins when filled. |
| **Seen on** | `Both` if the same Dedup Key or Job ID Key appears anywhere in the tracker with the other Source; otherwise the row's Source. |
| **Maternity Cover** | `Yes` if the English or original title contains "maternity", "parental" or "barsel". |
| **Status Override** | Manual. Used when the formula cannot see that two rows are the same job, e.g. when an employer rewrote the title of a reposted posting. |

---

## 5. Classification rules

### 5.1 Is it HR work?

A posting is added when the role does HR work for the employer's own organisation (or, for recruitment agencies, for client companies). It is **skipped** when:

- **(a)** the consultant serves unemployed citizens or job seekers (jobcentre roles). Roles that recruit for companies count as HR (`Talent Acquisition`).
- **(b)** it is a manager of a non-HR team, even if the posting lists people processes such as 1:1s or appraisals. **Exception:** a manager with a formal HR scope for the whole unit or for other managers (e.g. store-wide pay, contracts and recruitment support) is HR work → `HR Manager / Lead`. The test is *who the personnel tasks serve*.
- **(b2)** it is a trade-union or unemployment-fund adviser who serves the organisation's members.
- **(c)** it is a health and safety role on construction or infrastructure projects, or an external H&S course teacher.
- it is a general operations manager where HR is a small part and personnel decisions stay with someone else.

**Always HR:**

- a general administrative role where personnel administration is one of the main task areas → `HR Operations / Admin`;
- personnel security administration (security clearances, background screening, onboarding/offboarding records), even outside HR → `HR Operations / Admin`.

**CHECK HR ROLE.** When the posting does not make it clear whether the role is HR work, or which category it is, the posting is **not** skipped. It gets the best-fitting category and the note `CHECK HR ROLE: <why>`, and a human decides.

### 5.2 Role Category

Exactly one of 15 categories:

`HRBP / Generalist` · `Talent Acquisition` · `L&D / Training` · `Compensation & Benefits` · `HR Operations / Admin` · `HR Analytics / Reporting` · `HR Manager / Lead` · `HR Director / Head of HR` · `Employee Experience` · `HRIS / Systems` · `Payroll` · `Employee Relations / HR Legal` · `Health & Safety / Work Environment` · `Workforce Scheduling / Staffing` · `HR Internship / Student`

**Decision order** (the first step that gives an answer wins; **duties beat a generic title**):

1. Not HR work → skip.
2. Intern, internship or student role in HR → `HR Internship / Student`.
3. Head of HR / HR director / CHRO / CPO of the whole organisation → `HR Director / Head of HR`.
4. Managers: a manager of **one** HR function goes to that function (e.g. payroll team lead → `Payroll`, TA manager → `Talent Acquisition`); a general HR manager → `HR Manager / Lead`.
5. **Dominant function:** if more than half of the duties concern one function, that function wins, whatever the title (e.g. an "HR consultant" who mainly recruits → `Talent Acquisition`).
6. Broad advisory role across several HR areas → `HRBP / Generalist`.
7. Mainly administration and support, no advisory role → `HR Operations / Admin`.
8. Only when the duties decide nothing: the title decides (e.g. HR-konsulent → `HRBP / Generalist`, lønkonsulent → `Payroll`).
9. Nothing fits → category left empty and the note `NEW CATEGORY?: <proposal>`; a human decides whether to add a category.

"People & Culture" in a title is a department name, not a category: the duties decide.

### 5.3 Seniority

`Seniority – Inferred` is judged **only from the posting text**. A portal's level label (e.g. LinkedIn "Entry level") never decides it. Decision order:

1. **Leadership:** director, C-level or head of the whole HR function → `Director`; head of a team or a manager with direct reports → `Manager`; leads a team or function without formal reports → `Lead`.
2. **Years of experience** (lower bound of a range): under 2 → `Junior`; 2–4 → `Mid-level`; 5 or more → `Senior`. "Recent graduates welcome" counts as 0 years → `Junior`.
3. **Level word in the title:** junior, assistant, student, trainee, graduate → `Junior`; senior → `Senior`.
4. **Scope:** owns a function or strategy, or asks for "extensive experience" → `Senior`; independent work, advising managers, coordinating → `Mid-level`; supporting tasks under supervision → `Junior`.
5. Otherwise → `Unclear`.

Vague phrases such as "relevant experience" never decide the level.

### 5.4 Danish language requirement

Three fields work together:

- **Language – JD Written In:** the language the posting is written in.
- **Language – Stated Req.:** what the posting says about languages, word for word (translated).
- **Language – Assumed Req.:** the working language implied by the posting. It defaults to the language of the posting and becomes `Bilingual` only when the posting explicitly brings in the other language:

| Posting written in | What the posting says about languages | Assumed Req. |
|---|---|---|
| English | nothing, or asks only for the English language | `English` |
| English | mentions the Danish language in any way | `Bilingual` |
| Danish | nothing, or asks only for the Danish language | `Danish` |
| Danish | mentions the English language in any way | `Bilingual` |
| Swedish | – | `Swedish` |

An English posting that says nothing about languages is `English`, not `Bilingual`. This is deliberate: the tracker records what the posting says, not what may be expected.

**Danish language status** (used on the dashboard). From `Language – Stated Req.`, the parts that mention Danish, Scandinavian or Nordic languages are read:

- if any of them is a firm requirement → **Danish stated as required**;
- if all of them are soft ("an advantage", "a plus", "preferred", "nice to have", "not required"…) → **Danish stated as a plus**;
- if the posting says nothing about the Danish language → **Not stated, posting in Danish** / **Not stated, posting in English** / **Not stated, other language**, by the assumed language.

Why this split: in Danish job postings the Danish language is often preferred rather than required, and a posting written in Danish implies the Danish language even when it does not say so. Keeping "stated as required" apart from "the posting is written in Danish" avoids overstating the requirement. A requirement that comes from the work itself (e.g. talking to patients) is not recorded, because the data cannot show it reliably.

### 5.5 Work setup (Remote Policy)

- `Hybrid` **only** when the posting states a regular work-from-home pattern (e.g. 1–2 fixed days a week).
- Occasional or ad hoc home working without a fixed pattern → `On-site`.
- Fully remote → `Remote`.
- Not mentioned → empty, shown as "Not specified".
- If the posting text or the employer's page conflicts with LinkedIn's workplace-type label, the posting's own wording wins.

### 5.6 Location

- **City** = the municipality (kommune) of the workplace. Towns and districts are mapped to their municipality (e.g. Viby, Risskov → Aarhus; Hinnerup → Favrskov; Ikast, Brande → Ikast-Brande). When unsure, the company address or CVR is checked; if still unsure, the town is written and Notes starts with `CHECK KOMMUNE` (right after `CHECK HR ROLE`, if present). Locations are never guessed.
- Several possible locations → the one in Midtjylland; the others go to Notes as `Also possible from: …`.
- Only a region named, no town → the region name.
- Fully remote → `Remote`; all of Denmark or many places → `Nationwide` (Region = `Nationwide`). These values are only for a posting that shows up in the regular Midtjylland searches on Jobindex or LinkedIn and turns out to have no fixed workplace; such roles are not searched for separately. In December 2026 this applied to 6 of 337 unique postings.
- Workplace only outside Midtjylland → skipped.

### 5.7 Employer fields

- **Company Name:** the actual employer, as its short brand name, the same on both portals, without legal form (A/S, ApS…).
  - **Region rule:** every unit of Region Midtjylland (hospitals, psychiatry, specialist units, all postings on the region's job site) → `Region Midtjylland`, with the unit in Notes (`Unit: …`).
  - **Group rule:** store brands owned by a group use the group name (e.g. føtex → Salling Group).
  - **Recruitment agency rule:** when an agency posts for a client, Company Name = the client (or `Undisclosed`), Notes starts with `AGENCY: <agency>`, and the employer fields describe the **client**, never the agency.
- **Sector / Industry** (closed list of 16): Retail & Consumer Goods · Manufacturing & Industry · Healthcare & Life Sciences · Financial Services · IT & Technology · Construction & Real Estate · Transport & Logistics · Public Sector / Government · Education · Energy & Utilities · Professional Services (Consulting, Legal, Accounting) · Hospitality & Tourism · Agriculture & Food Production · Media & Communications · Non-profit / NGO · Other.
  - **Region Midtjylland:** the sector is judged by the unit the role belongs to, not by the region as a whole.
- **Company Size:** EU SME bands. A portal's size range is used only if the whole range falls in one band.

### 5.8 Date Posted

`Date Posted` is the date the posting appeared **on the portal where it was found**:

- **Jobindex:** always the "PUBLISHED" date on the listing card in the Jobindex results list, also for refreshed postings and postings that link on to the employer's page.
- **LinkedIn:** the date the posting appeared on LinkedIn ("today", "yesterday", "x days ago" converted to a date).
- The employer page's own date (first publication, deadline) is never used.

Date Posted is **mandatory**: every posting must have one. A posting is counted as posted on this date. **Why:** LinkedIn is collected daily and Jobindex weekly, so using the collection date would shift the two sources against each other. The portal date treats both the same way.

### 5.9 Employment Type

- One of `Full-time`, `Part-time`, `Temporary`, `Student job`, `Volunteer`, `Freelance / Consultant`. Empty if the posting does not say (full-time is never assumed).
- Maternity and parental-leave covers are always `Temporary`.
- **Internships and student assistant jobs** are `Student job`, paid or unpaid; an unpaid internship is mentioned in Notes.
- **Volunteer:** unpaid volunteer roles (e.g. from a volunteering job site, or postings saying the work is unpaid) are added like any other HR posting with `Volunteer`. A paid job at a non-profit is not volunteer work, even if it involves managing volunteers. Volunteer roles are counted in the totals like other postings.

### 5.10 Forsvaret (Danish Defence) and Hjemmeværnet

- Purely military posts (for soldiers or military staff) are skipped, because not everyone can apply.
- Civilian and "military or civilian" posts are added if they are HR work, with the status and any security clearance requirement in Notes.

### 5.11 Notes and flags

Notes is a 1–2 sentence summary. Flags come first, in this fixed order:

1. `CHECK HR ROLE: …` (unclear whether HR, or which category; a human decides)
2. `CHECK KOMMUNE.` (the municipality of the workplace could not be confirmed; a human decides)
3. `NEW CATEGORY?: …` (no category fits)
4. `AGENCY: …` (posted by a recruitment agency)
5. `Unit: …` (unit of Region Midtjylland)
6. `ARCHIVED.` (found in the Jobindex archive, posting already closed)
7. `JOBINDEX-ONLY.` / `EMPLOYER LINK UNAVAILABLE.` (the posting exists only on Jobindex, or the employer's page does not work, so Job URL holds the portal link)

Then the summary, and at the end `Also possible from: …` (the posting offers a choice of several workplaces: City holds the one in Midtjylland, and the other places are listed here, e.g. `Also possible from: Copenhagen, Odense`).

Open flags (`CHECK HR ROLE`, `NEW CATEGORY?`, `CHECK KOMMUNE`) are listed by the weekly audit until a human resolves them.

---

## 6. Deduplication: unique postings, cross-posts, refreshes and reposts

The same job often appears more than once: on both portals, bumped again on the same portal, or posted again later as a new listing. Each row gets a **Repost Status**, based on two keys (Dedup Key = same role; Job ID Key = same listing) and on the rows above it (rows are kept in chronological order).

| Status | When | Counted as a unique posting? |
|---|---|---|
| **New** | First time this role appears | **Yes** |
| **Repost** | Same role (Dedup Key) at the same employer, but a **new listing number**: the role is back on the market | **Yes** |
| **Cross-post** | The job was already seen on the **other portal** and appears on this portal for the first time | No |
| **Refresh** | The **same listing** (same Job ID Key) appears again, e.g. bumped on the portal | No |
| **Duplicate** | Same listing number, same portal, same Date Posted: a paste error | No (the row is deleted) |

**Unique posting** = a row with status `New` or `Repost`. All KPIs, charts and skill counts use unique postings only. The other rows stay in the tracker for history and for the "posted more than once" analysis.

**Status Override.** When the formula cannot see that two rows are the same job (most often when the employer rewrote the title, so the Dedup Key differs), the status is set by hand in the Status Override column after the weekly audit. The override always wins.

**Seen on** tells whether a unique posting was also found on the other portal (`Both`). This is how the dashboard shows "seen on Jobindex (X) and LinkedIn (Y)": a job on both portals counts once in the total and once in each portal count.

---

## 7. Metric and KPI definitions

**Base for all metrics:** unique postings (status `New` or `Repost`) that pass the filters selected on the dashboard. Percentages are rounded to whole numbers. "Not stated" values stay in the denominator unless said otherwise.

### 7.1 Header

| Element | Definition |
|---|---|
| **Collected 1 Sep–<date>** | Collection period, ending on the last full Sunday before the latest update, so it matches the Monday–Sunday weeks. |
| **N unique postings · seen on Jobindex (X) and LinkedIn (Y)** | N = all unique postings. X and Y = unique postings seen on each portal, including those seen on both, so X + Y can be more than N. |
| **Last update** | The newest Date Added in the data. |

### 7.2 Weeks

- A week is a full **ISO week, Monday to Sunday**, assigned by **Date Posted**.
- **Last week** = the last full ISO week that ended on or before the latest update.
- Every posting must have a Date Posted, so every posting falls into exactly one week.
- Postings found late (posted earlier but collected later) land in the week they were posted, so a past week's number can grow slightly after the next update.

### 7.3 KPI tiles

**Volume & pace**

| Tile | Definition |
|---|---|
| **HR job postings** | Number of unique postings. A job on both portals counts once. |
| **Employers** | Number of different employers among those postings (by Company Name). |
| **New last week** | Unique postings with Date Posted in the last full ISO week. Compared with the week before (↑ ↓ →). |
| **Postings per week** | Unique postings per ISO week by Date Posted, from the week of 1 September to the last full week, with the weekly average. |
| **Posted more than once** | Number of roles (Dedup Key) that were published more than once as a `New`, `Repost` or `Refresh` row. Cross-posts are not counted, because the same listing on the other portal is not a new publication. Shown as a signal that a role may be hard to fill or that the employer is building a pipeline. |

**Language**

| Tile | Definition |
|---|---|
| **Danish stated as required** | Share of unique postings whose Danish language status is "stated as required" ([5.4](#54-danish-language-requirement)). |
| **No Danish language required** | Share of unique postings with Language – Assumed Req. = `English`: postings written in English that do not mention the Danish language. |
| **Employers with 2+ postings, Danish language not required** | Number of employers with at least two such postings; the sub-label gives the number of employers with at least one. |

**Roles, pay & work setup**

| Tile | Definition |
|---|---|
| **Most common role** | The Role Category with the most unique postings (ties shown together), with count and share. |
| **Salary range stated** | Number and share of unique postings with a value in Salary (stated). Base = all unique postings, because earlier postings almost never stated pay. |
| **Hybrid or remote** | (`Hybrid` + `Remote`) ÷ unique postings that **state** a work setup (`On-site`, `Hybrid` or `Remote`). Postings that do not mention a work setup are left out of the base; the sub-label shows how many there are. |

**Note on "Hybrid or remote".** Most Danish HR job postings do not mention a work setup at all: in December 2026, 217 of 337 unique postings (64%) stated none. "Not stated" cannot be read as on-site or as flexible, so the tile uses only the 120 postings that state a work setup; 57% of them (69) offered hybrid or remote work. Employers that offer flexibility may be more likely to mention it, so this share may be somewhat higher than across all jobs.

### 7.4 Skills

- The **skills reference list** (SKILLS_REF) holds 100 skills in 8 categories (HR Functional, Soft / Behavioural, Systems / HRIS, Compliance / Legal, Analytics & Reporting, Certifications / Frameworks, Language, Sector-specific). Each skill has a list of aliases in English and Danish.
- The `Key Skills` and `Tools / Systems` fields of each posting are split at `;`, and each phrase is matched against the aliases.
- A posting counts **once per skill**, however many phrases match it, and can count for several skills.
- **Skill demand** = number of unique postings that mention the skill.
- Weekly review: phrases that match nothing are listed with their counts and reviewed in a "skills round". A phrase becomes an alias of an existing skill (preferred when few employers use it), a new skill, or is left out. Merged skills keep their history; skill IDs are never reused.

---

## 8. Dashboard design

### 8.1 Layout

1. **Header:** title, collection period, source line, last update.
2. **KPI tiles** in three labelled groups: Volume & pace · Language · Roles, pay & work setup.
3. **What roles are posted:** Role category · Seniority level · Employment type.
4. **What skills employers ask for:** Top skills in demand · Systems & analytics tools · Top skills by role.
5. **Where the jobs are and how they're set up:** Top cities (map of the 19 municipalities or list) · Work setup · Danish language requirement.
6. **Who is hiring:** Sector / industry · Employer type · Top employers · Company size · Posted more than once.
7. **No Danish language required:** Employers and roles with English-language postings that do not list the Danish language as a requirement.
8. **All postings** table: newest first, 25 rows at a time, each linked to the original posting. Defaults to postings from the last full week; "Clear filters" shows all.

### 8.2 Interaction

- **Cross-filtering:** every chart with categories and most KPI tiles can be clicked to filter. Every filter applies to all tiles, charts and the table. A chart ignores its own filter, so the selected item stays visible and highlighted while the others are greyed out.
- **Filters:** role, seniority, sector, employer type, company size, employment type, work setup, Danish language status, posting language, source, salary stated, employer, city (multi-select), skills (multi-select, "any" or "all", searchable by alias), week posted, and free-text search (table only).
- Active filters are shown as removable chips in a bar that stays at the top of the page.

### 8.3 Design decisions and why

| Decision | Why |
|---|---|
| Plain-language labels ("job postings", "Work setup", "Posted more than once") | The audience is job seekers, not analysts. "Ads" sounded like advertising; "cross-posts" is jargon. |
| "Danish stated as required" separate from "posting in Danish" | A Danish-language posting does not always mean a hard requirement; this avoids overstating it. |
| Seniority as vertical bars, Junior → Director, with Unclear set apart | Levels are discrete and ordered; bars are more honest than a smoothed curve. Unclear is not a level. |
| Work setup as one 100% stacked bar | Parts of a whole; "Not specified" is shown, not hidden. |
| "Hybrid or remote" tile counts only postings that state a work setup | Two thirds of postings say nothing about it; counting them as on-site would understate flexibility. The number left out is shown under the tile. |
| Map of municipalities, shaded on a log scale | Aarhus dominates; a linear scale would hide the other 18 municipalities. |
| Weeks by Date Posted, Monday–Sunday | Treats both portals the same; see [5.8](#58-date-posted). |
| Each number has one place | The date range is shown only in the header; no repeated information. |
| One static HTML file with the data embedded | Free hosting on GitHub Pages, fast, no server or database, easy to archive each week. |

---

## 9. Data quality

### 9.1 Built-in controls

- **Closed value lists** for every category field (role, seniority, sector, size, employment type, languages, work setup, region, status).
- **One rule set** for both sources, versioned with a changelog; every change is made in both the collection instructions and the intake form at the same time.
- **Flags instead of guesses:** unclear cases are added with a flag (`CHECK HR ROLE`, `NEW CATEGORY?`, `CHECK KOMMUNE`) and decided by a human.
- **Formulas are protected:** data is pasted only into the entered columns; calculated columns are never overwritten. A dated backup is made before every edit.

### 9.2 Weekly audit ([audit_tracker.py](scripts/audit_tracker.py))

The script reads the whole tracker, changes nothing, and writes a CSV report with a severity (High / Medium / Low) for each issue. Checks include:

- **Structure:** ID sequence, rows in chronological order, rows from the weekly collection file missing from the tracker, tracker rows that differ from that file.
- **Completeness:** required fields filled; Date Posted present (mandatory for every row); Portal URL present (required since 10 December 2026).
- **Validity:** values outside the allowed lists, extra spaces (which would break the Dedup Key), unreadable dates, dates in the future, Date Posted after Date Added, very old postings, salary and Portal URL formats, Portal URL matching the Source.
- **Consistency:** role vs employment type (e.g. internship role but not a student job), role vs seniority, maternity cover vs Temporary, organisation type for public employers, company naming rules, URL rules.
- **Duplicates:** spelling variants of the same Dedup Key, company name variants, the same listing number with a different Job ID Key, Job ID Key shared by different companies, possible reposts with a reworded title (similar titles, same employer, within 90 days).
- **Consistency within a job:** fields that should be the same for all rows of the same job (role, seniority, city, work setup…) and for all rows of the same company (sector, size, organisation type).
- **Open flags** in Notes and the order of Notes prefixes.

Each issue is fixed, set with a Status Override, or recorded as a confirmed exception so it is not flagged again (for example, Region Midtjylland units with different sectors by design).

### 9.3 Skills matching quality

The share of skill phrases matched to the reference list is tracked each round. After the December 2026 round, 70% of all skill and tool phrases matched a skill.

---

## 10. Role of AI and human decisions

| AI (Claude) does | The human decides |
|---|---|
| Browses Jobindex weekly and reads each posting (read-only, never applies or fills forms) | The scope, sources and all classification rules |
| Extracts the 26 fields from each posting following the written rules | Every ambiguous case (`CHECK HR ROLE`, `NEW CATEGORY?`, `CHECK KOMMUNE`) |
| Translates titles, skills and summaries into English | Which postings are reposts or cross-posts when the formula cannot tell (Status Override) |
| Looks up company size and sector (CVR register, company pages) | New skills, aliases and merges in the skills reference list |
| Runs the audit, skills and export scripts and reports the results | Fixes in the tracker |
| Helped write the scripts and the dashboard code | Dashboard content, wording and design; what is published |

**Principles**

- Rules are written down before they are applied, and every rule change is recorded with the case that caused it.
- AI must not invent values: missing information means an empty field.
- When AI is unsure, it flags the case instead of guessing.
- The same rules are used for both sources, so differences in the data come from the market, not from the tool.

---

## 11. Privacy and publishing rules

- **No personal data.** The tracker records job postings and employers only. Names and contact details of contact persons in postings are not collected.
- Only publicly available job postings are used. Collection is read-only.
- Employer data (size, sector) comes from public sources (CVR register, company websites).
- The public dashboard links to the original postings; posting texts are not republished.
- Salary is shown only when the posting itself states it.

---

## 12. Limitations

- **Coverage:** only Jobindex and LinkedIn. Jobs posted only on other portals or company career pages are missing. LinkedIn depends on a daily manual search, so a few postings may be missed.
- **Jobindex category:** the collection uses Jobindex's HR category; HR roles filed under other categories may be missed.
- **Cross-portal matching:** `Seen on = Both` is reliable from 27 October 2026. Pairs are found only when the key matches; a reworded title or a different link can hide a pair until it is fixed by hand.
- **Same listing pasted twice with different links** on one portal gets `Repost` and is counted twice, unless found by the audit.
- **AI classification** can be wrong. Rules, flags and the weekly audit reduce errors but do not remove them.
- **Language requirement** is taken from the posting text only. A requirement that comes from the work itself (patients, customers, colleagues) is not recorded.
- **Skills** are matched by keywords, so a skill described in unusual words may not match.
- **Salary** is rarely stated in Danish HR job postings, so salary data covers only a small share of postings.
- **Region Midtjylland** posts many postings as one employer (about 10% of unique postings in December 2026); its units are shown under one name, which makes it look like one very large employer. The unit of each posting is kept in Notes (`Unit: …`), so a per-unit view can be added later without collecting the data again.

---

## 13. Lessons learned and next steps

**Lessons learned**

- **Write the rule before you need it.** Most data errors came from cases with no rule. Each one became a rule, recorded in the changelog with the posting that caused it.
- **The same rules for every source.** The two sources drifted apart until the collection instructions and the intake form used exactly the same wording.
- **Separate "the same role" from "the same listing".** Two keys (Dedup Key and Job ID Key) were needed to tell cross-posts, refreshes and reposts apart.
- **Choose dates on purpose.** Switching weekly counts from the collection date to the portal's posting date made the two sources comparable.
- **Be careful with words.** "Danish language required" and "posting in Danish" are not the same thing; the dashboard now shows both.
- **Keep documentation outside the tool.** When a workspace was lost, the rules could be rebuilt only because they had been written down in files.

**Next steps**

- Trends over time per role and per skill as more weeks are collected.
- Time-to-fill signal from reposts and from how long postings stay open.
- A downloadable, anonymised data extract.

---

## 14. Glossary

| Term | Meaning |
|---|---|
| **Posting / unique posting** | One job posting for one role. A unique posting is a row with status New or Repost. |
| **Row** | One publication of a posting on one portal. |
| **Listing** | One publication of a posting on a portal, with its own listing number (e.g. the Jobindex or LinkedIn job number). |
| **Cross-post** | The same job found on the other portal. |
| **Refresh** | The same listing (same listing number) appearing again, e.g. bumped. |
| **Repost** | The same role at the same employer posted again as a new listing. |
| **Dedup Key** | Company + original title + municipality: "the same role". |
| **Job ID Key** | The listing number from the URL: "the same listing". |
| **ISO week** | A Monday–Sunday week, numbered by the ISO 8601 standard. |
| **Kommune** | Danish municipality. Region Midtjylland has 19. |
| **CVR** | The Danish central business register. |
| **SKILLS_REF** | The skills reference list with aliases used for skill matching. |

---

*This specification describes the rules in force on 15 December 2026 (rule set v2.38).*
