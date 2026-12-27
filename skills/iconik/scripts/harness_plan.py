#!/usr/bin/env python3
"""Plan an Iconik harness as files, check it, show it, then list the tool calls that build it.

  python3 harness_plan.py new DIR --title "Growth"     start a plan folder
  python3 harness_plan.py check DIR                    find problems (exit code 1 when there are any)
  python3 harness_plan.py preview DIR                  one page to show the user before building
  python3 harness_plan.py steps DIR                    the tool calls still to make, as JSON (the plan
                                                       must be the one preview showed)
  python3 harness_plan.py done DIR STEP [STEP ...] [--harness-id hn_...]   record finished steps

The folder: plan.json, prompt.md, schema.sql, playbooks/*.md, artifacts/*.md. state.json records what
is built, so a setup that stops halfway continues instead of starting a second harness.
Python 3 standard library only. It reads and writes that folder and nothing else: no network, and it
never calls Iconik. The agent makes the calls that `steps` lists.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

# Iconik's limits. test_plugin.py keeps them equal to the server's.
LIMITS = {
    "TITLE_MAX": 120,
    "PERSONA_MAX": 40,
    "ABOUT_MAX": 4_000,
    "PROMPT_MAX": 20_000,
    "SKILLS_MAX": 1_000,
    "CONNECTORS_MAX": 1_000,
    "MEMBERS_MAX": 200,
    "SQL_MAX_CHARS": 20_000,
    "TASK_TITLE_MAX": 200,
    "TASK_NOTES_MAX": 8_000,
    "TASK_TAGS_MAX": 10,
    "TAG_NAME_MAX": 40,
    "ARTIFACTS_MAX": 1_000,
    "ARTIFACT_BODY_BYTES_MAX": 200_000,
    "ARTIFACT_QUERIES_MAX": 10,
    "FILE_ABOUT_MAX": 2_000,
    "FILE_TEXT_MAX": 100_000,
    "FACT_MAX_CHARS": 1_000,
    "FACTS_PER_SAVE": 20,
    "SPACE_NAME_MAX": 80,
    "JOBS_PER_CALL": 100,
    "JOB_NAME_MAX": 120,
    "JOB_NOTES_MAX": 500,
    "JOB_TIMES_MAX": 20,
    "TRACKS_PER_CALL": 20,
}
TRACK_FIELDS = {"name", "goal", "goal_target", "goal_due", "note", "next_review_at"}
FACT_KINDS = ("preference", "decision", "project", "note")
MODES = ("always", "on_demand")
GUARDRAILS = {
    "auto": "before anything that cannot be undone or that leaves Iconik",
    "ask": "before every change",
    "fewer_questions": "only when the job does not clearly call for it",
}
SHARE_MODES = ("private", "team", "members")
EVERY = ("run", "day", "week", "month")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
JOB_FIELDS = {
    "name",
    "notes",
    "playbook",
    "every",
    "times",
    "days",
    "month_day",
    "at",
    "starts_on",
    "active",
    "if_missed",
    "track",
}
# Iconik puts this job in every new harness, so it needs no playbook.
FIRST_JOB = "Plan the week"
FIRST_JOB_NOTES = "Compare the goal with last week's results and choose this week's work"
TODO = "TODO"
# Headings the prompt needs. Without a goal nobody can tell whether a run worked; without the
# approved list every agent has to guess what it may do. What happens when is the schedule, in plan.json.
REQUIRED_HEADINGS = ("Goal", "What is approved", "Done")

SECRET = re.compile(
    r"\b(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,})"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(password|api[_ ]?key|secret|token)\s*[:=]\s*[^\s<{]{8,}",
    re.I,
)
SAFE_SQL = re.compile(
    r"^\s*(CREATE\s+(UNIQUE\s+)?(TABLE|INDEX|VIEW)\s+IF\s+NOT\s+EXISTS\b|INSERT\b.*\bON\s+CONFLICT\b"
    r"|INSERT\s+OR\s+IGNORE\b)",
    re.I | re.S,
)
READ_SQL = re.compile(r"^\s*(SELECT|WITH)\b", re.I)
PLAYBOOK_REF = re.compile(r"playbooks/[\w./-]+\.md")
VALUE_REF = re.compile(r"\{\{\s*(\w+)\.(\w+)(?:\.\d+)?\s*\}\}")
ANY_REF = re.compile(r"\{\{(.*?)\}\}", re.S)
BLOCK_QUERY = re.compile(r"^query:\s*(\w+)\s*$", re.M)

PROMPT = """# Goal
TODO: one clear goal with a number and a date, and how it is measured.

# Choosing the work
The schedule says what is due. Each job's playbook says how it is done and is part of this prompt.
TODO: only what the schedule cannot say, such as which job goes first when there is no time for all.

# What is approved
TODO: what an agent may do without a question each time, with any limits (how many a day, how much money).
Everything else needs a yes first: anything that cannot be undone, spends money or reaches other people.

# Rules
TODO: rules that hold for every job. Which one wins when two disagree.

# Done
TODO: what must be true at the end of a run (rows saved, files uploaded, pages right). Then finish each
job's task with update_task (status done, the result as the comment), and post_session_summary.
"""
PLAYBOOK = """# TODO: name of the job

**Done when:** TODO
**Skills:** TODO: the skills this job uses and for which step, or "none".

1. TODO: where the data comes from, and what earlier runs already did with it.
2. TODO: the work, step by step.
3. TODO: the checks before anything is published or sent. If one fails, publish nothing and say why.
4. TODO: what to save, and where.
"""
SCHEMA = """-- One statement per table or index, each safe to run twice.
-- That a job was done is not a table: its finished task says so.
CREATE TABLE IF NOT EXISTS goal_numbers (
  day TEXT NOT NULL,
  metric TEXT NOT NULL,
  value REAL NOT NULL,
  note TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (day, metric)
);
"""
DASHBOARD = """# Overview

```stats
Newest number | {{newest.value}} | {{newest.day}}
```

```table
query: recent
columns: day, metric, value, note
caption: The goal, day by day
```
"""


def skeleton(title: str) -> dict:
    return {
        "title": title,
        "persona": "",
        "about": "TODO: one or two sentences people read.",
        "goal": "TODO: the goal in one line, with a number and a date.",
        "guardrails": "auto",
        "tracks": [],
        "schedule": {
            "jobs": [
                {"name": FIRST_JOB, "every": "week", "days": ["mon"]},
                {
                    "name": "TODO: what must happen",
                    "playbook": "playbooks/first-job.md",
                    "every": "day",
                    "times": 1,
                },
            ],
        },
        "team_id": None,
        "share_mode": "private",
        "members": [],
        "skills": [],
        "tools": [],
        "memory": [],
        "tasks": [],
        "playbooks": {"playbooks/first-job.md": "TODO: one line on what this playbook is for."},
        "artifacts": [
            {
                "name": "Overview",
                "file": "artifacts/overview.md",
                "queries": {
                    "newest": "SELECT coalesce((SELECT value FROM goal_numbers ORDER BY day DESC LIMIT 1), "
                    "'None yet') AS value, coalesce(max(day), '') AS day FROM goal_numbers",
                    "recent": "SELECT day, metric, value, note FROM goal_numbers ORDER BY day DESC LIMIT 60",
                },
            }
        ],
    }


def stop(message: str) -> None:
    sys.exit(f"harness_plan: {message}")


def read(folder: Path, name: str) -> str:
    path = folder / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def load(folder: Path) -> dict:
    try:
        plan = json.loads(read(folder, "plan.json") or stop(f"no plan.json in {folder}. Run: new") or "{}")
    except json.JSONDecodeError as exc:
        stop(f"plan.json is not valid JSON: {exc}")
    if not isinstance(plan, dict):
        stop("plan.json must hold one object.")
    return plan


def load_state(folder: Path) -> dict:
    text = read(folder, "state.json")
    return json.loads(text) if text else {"harness_id": None, "done": []}


def statements(sql: str) -> list[str]:
    """The SQL split into single statements, because each tool call takes one."""
    out, current = [], ""
    for line in sql.splitlines(keepends=True):
        if not current.strip() and line.strip().startswith("--"):
            continue
        current += line
        if sqlite3.complete_statement(current):
            out.append(current.strip().rstrip(";").strip())
            current = ""
    if current.strip():
        out.append(current.strip())
    return [s for s in out if s]


def jobs_of(plan: dict) -> list[dict]:
    schedule = plan.get("schedule")
    jobs = schedule.get("jobs") if isinstance(schedule, dict) else None
    return [j for j in jobs if isinstance(j, dict)] if isinstance(jobs, list) else []


def playbook_files(folder: Path) -> list[str]:
    return sorted(p.relative_to(folder).as_posix() for p in folder.glob("playbooks/**/*.md"))


def job_problems(job: dict, on_disk: set[str]) -> list[str]:
    """What Iconik would refuse in one job of the schedule, or would quietly leave out."""
    out = []
    if extra := sorted(set(job) - JOB_FIELDS):
        out.append(f"unknown field {', '.join(extra)}. A job has: {', '.join(sorted(JOB_FIELDS))}")
    for field, limit in (("name", "JOB_NAME_MAX"), ("notes", "JOB_NOTES_MAX")):
        if len(str(job.get(field) or "")) > LIMITS[limit]:
            out.append(f"{field} is over {LIMITS[limit]} characters")
    every, times, days, at = job.get("every"), job.get("times"), job.get("days") or [], job.get("at") or []
    if every not in EVERY:
        out.append(f"every must be one of: {', '.join(EVERY)}")
    if times is not None and not (type(times) is int and 1 <= times <= LIMITS["JOB_TIMES_MAX"]):
        out.append(f"times must be a whole number from 1 to {LIMITS['JOB_TIMES_MAX']}")
        times = None
    if not isinstance(days, list) or any(d not in DAYS for d in days):
        out.append(f"days must be a list of: {', '.join(DAYS)}")
        days = []
    if not isinstance(at, list) or not all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(t)) for t in at):
        out.append('at must be a list of times, such as ["09:00", "17:30"]')
        at = []
    day = job.get("month_day")
    if day is not None and not (type(day) is int and 1 <= day <= 28):
        out.append("month_day must be a whole number from 1 to 28")
    if days and every not in ("day", "week"):
        out.append("days only works with every day or week")
    if day is not None and every != "month":
        out.append("month_day only works with every month")
    if every == "run" and (at or (times or 1) > 1):
        out.append("a job for every run has no times or at")
    if every in ("week", "month") and len(at) > 1:
        out.append(f"a job for every {every} takes one time in at")
    named = len(set(at)) if every == "day" else len(set(days)) if every == "week" else 0
    if times and named > times:
        out.append(f"it names {named} {'times' if every == 'day' else 'days'}, but times is {times}")
    if job.get("starts_on") is not None:
        try:
            real = date.fromisoformat(job["starts_on"]).isoformat() == job["starts_on"]
        except (TypeError, ValueError):
            real = False
        if not real:
            out.append("starts_on must look like 2027-01-31")
    if not isinstance(job.get("active", True), bool):
        out.append("active must be true or false")
    playbook = job.get("playbook") or ""
    if not playbook and job.get("name") != FIRST_JOB:
        out.append("no playbook. Say how the job is done in a file, such as playbooks/post-a-reel.md")
    if playbook and playbook not in on_disk:
        out.append(f"its playbook {playbook} does not exist")
    return out


def how_often(job: dict) -> str:
    """ "Twice a day, from 11:00 and 18:00": the words Iconik uses on the harness page."""

    def join(items: list[str]) -> str:
        return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"

    every, at = job["every"], sorted(set(job.get("at") or []))
    if every == "run":
        return "Every run"
    days = sorted(set(job.get("days") or []), key=DAYS.index)
    # A run for each time of the day, or each day of the week, that is named.
    named = len(at) if every == "day" else len(days) if every == "week" else 1
    times = max(job.get("times") or 1, named)
    out = f"{ {1: 'Once', 2: 'Twice'}.get(times, f'{times} times') } a {every}"
    shown = [d.capitalize() for d in days]
    if every == "month":
        out += f", from day {job.get('month_day') or 1}"
    elif every == "day" and days == list(DAYS[:5]):
        out += ", on weekdays"
    elif shown:
        out += f", {'on' if every == 'day' else 'from'} {join(shown)}"
    if at and every == "day":
        out += f", from {join(at)}"
    elif at:
        out += f" at {at[0]}"
    return out


def tracks_of(plan: dict) -> list[dict]:
    tracks = plan.get("tracks")
    return [t for t in tracks if isinstance(t, dict)] if isinstance(tracks, list) else []


def track_problems(plan: dict) -> tuple[list[str], list[str]]:
    """(errors, warnings) of the lines of work, and of the jobs and first tasks that name one."""
    errors, warnings, names = [], [], set()
    if not isinstance(plan.get("tracks") or [], list):
        return ["plan.json: tracks must be a list."], []
    for i, track in enumerate(plan.get("tracks") or [], 1):
        name = " ".join(str(track.get("name") or "").split()) if isinstance(track, dict) else ""
        if not name:
            errors.append(f"tracks: track {i} has no name.")
            continue
        if extra := sorted(set(track) - TRACK_FIELDS):
            errors.append(f"track '{name}': unknown field {', '.join(extra)}.")
        if name.lower() == "general" or len(name) > 80 or name.lower() in names:
            errors.append(
                f"track '{name}': a name is used once, has at most 80 characters and is not General."
            )
        for field, most in (("goal", 300), ("note", 2_000)):
            if len(str(track.get(field) or "")) > most:
                errors.append(f"track '{name}': {field} is longer than {most} characters.")
        if not str(track.get("goal") or "").strip():
            warnings.append(f"track '{name}' has no goal, so nobody can tell whether it earns its place.")
        names.add(name.lower())
    if len(names) > LIMITS["TRACKS_PER_CALL"]:
        errors.append(f"{len(names)} tracks; start with at most {LIMITS['TRACKS_PER_CALL']}.")
    named = [(f"job '{j.get('name')}'", j.get("track")) for j in jobs_of(plan)]
    named += [
        (f"task '{t.get('title')}'", t.get("track")) for t in plan.get("tasks") or [] if isinstance(t, dict)
    ]
    for what, track in named:
        if track and str(track).strip().lower() not in names | {"general"}:
            errors.append(f"{what} names the track '{track}', which is not in tracks.")
    if names and (idle := names - {str(j.get("track") or "").strip().lower() for j in jobs_of(plan)}):
        warnings.append(f"no job for: {', '.join(sorted(idle))}. Nothing will be due there by itself.")
    return errors, warnings


def schedule_problems(plan: dict, on_disk: set[str]) -> tuple[list[str], list[str]]:
    schedule = plan.get("schedule")
    if not isinstance(schedule, dict) or not isinstance(schedule.get("jobs") or [], list):
        return ["plan.json: schedule must hold a list of jobs."], []
    errors, warnings, seen = [], [], set()
    jobs = schedule.get("jobs") or []
    if "timezone" in schedule:
        errors.append(
            "schedule: take timezone out. It belongs to the team or the user's personal settings "
            "(update_team or update_profile), and every harness there uses it."
        )
    if len(jobs) > LIMITS["JOBS_PER_CALL"]:
        errors.append(f"schedule: {len(jobs)} jobs; the limit is {LIMITS['JOBS_PER_CALL']}.")
    for i, job in enumerate(jobs, 1):
        if not isinstance(job, dict) or not str(job.get("name") or "").strip():
            errors.append(f"schedule: job {i} has no name.")
            continue
        errors += [f"schedule, '{job['name']}': {problem}." for problem in job_problems(job, on_disk)]
        if (key := job["name"].strip().lower()) in seen:
            errors.append(f"schedule: two jobs are called '{job['name']}'.")
        seen.add(key)
    if not seen - {FIRST_JOB.lower()}:
        warnings.append(f"schedule has no job besides '{FIRST_JOB}', so nothing else will ever be due.")
    return errors, warnings


def check(folder: Path) -> tuple[list[str], list[str]]:
    """(errors, warnings). Errors stop the build; warnings are for the agent to think about."""
    plan, errors, warnings = load(folder), [], []
    prompt = read(folder, "prompt.md")

    def too_long(what: str, text: str, limit: str) -> None:
        if len(text or "") > LIMITS[limit]:
            errors.append(f"{what} is {len(text)} characters; the limit is {LIMITS[limit]}.")

    # What it is
    title = (plan.get("title") or "").strip()
    if not title:
        errors.append("plan.json: title is empty.")
    too_long("title", title, "TITLE_MAX")
    too_long("persona", plan.get("persona") or "", "PERSONA_MAX")
    if not re.fullmatch(r"[\w .'-]*", plan.get("persona") or ""):
        errors.append("persona: letters, spaces, dots, dashes and apostrophes only.")
    too_long("about", plan.get("about") or "", "ABOUT_MAX")
    goal = plan.get("goal") or ""
    if not goal.strip():
        errors.append("plan.json: goal is empty. A harness without a goal cannot be checked or improved.")
    elif not re.search(r"\d", goal):
        warnings.append("goal has no number or date, so nobody can tell whether it was reached.")
    if plan.get("guardrails", "auto") not in GUARDRAILS:
        errors.append(f"guardrails must be one of: {', '.join(GUARDRAILS)}.")

    # Who sees it
    share, members = plan.get("share_mode", "private"), plan.get("members") or []
    if share not in SHARE_MODES:
        errors.append(f"share_mode must be one of: {', '.join(SHARE_MODES)}.")
    if share != "private" and not plan.get("team_id"):
        errors.append(f"share_mode '{share}' needs a team_id (list_teams).")
    if members and share != "members":
        errors.append("members are set, but share_mode is not 'members'.")
    if share == "members" and not members:
        errors.append("share_mode is 'members', but members is empty.")
    if len(members) > LIMITS["MEMBERS_MAX"]:
        errors.append(f"at most {LIMITS['MEMBERS_MAX']} members.")

    # Prompt and playbooks
    if not prompt.strip():
        errors.append("prompt.md is empty.")
    too_long("prompt.md", prompt, "PROMPT_MAX")
    headings = [h.strip().lower() for h in re.findall(r"^#+\s*(.+)$", prompt, re.M)]
    for needed in REQUIRED_HEADINGS:
        if not any(needed.lower() in h for h in headings):
            errors.append(f"prompt.md has no '{needed}' section.")
    on_disk, named = set(playbook_files(folder)), set(PLAYBOOK_REF.findall(prompt))
    if any(re.search(r"\b(jobs|schedule)\b", h) for h in headings):
        warnings.append(
            "prompt.md has a section about jobs. When a job is due belongs in the schedule only: two lists "
            "drift apart."
        )
    for missing in sorted(named - on_disk):
        errors.append(f"prompt.md names {missing}, but the file does not exist.")
    schedule_errors, schedule_warnings = schedule_problems(plan, on_disk)
    track_errors, track_warnings = track_problems(plan)
    errors = errors + schedule_errors + track_errors
    warnings = warnings + schedule_warnings + track_warnings
    for unused in sorted(on_disk - named - {j.get("playbook") for j in jobs_of(plan)}):
        errors.append(f"{unused} is used by no job and not named in prompt.md, so no agent will open it.")
    about = plan.get("playbooks") or {}
    for name in sorted(on_disk):
        too_long(name, read(folder, name), "FILE_TEXT_MAX")
        if not (about.get(name) or "").strip():
            errors.append(f"plan.json: playbooks has no line about {name}. It is how agents find the file.")
        too_long(f"the line about {name}", about.get(name) or "", "FILE_ABOUT_MAX")

    # Skills and tools
    skills, tools = plan.get("skills") or [], plan.get("tools") or []
    if len(skills) > LIMITS["SKILLS_MAX"]:
        errors.append(f"{len(skills)} skills; the limit is {LIMITS['SKILLS_MAX']}.")
    if len(tools) > LIMITS["CONNECTORS_MAX"]:
        errors.append(f"{len(tools)} tools; the limit is {LIMITS['CONNECTORS_MAX']}.")
    for sk in skills:
        if not sk.get("skill"):
            errors.append("a skill has no 'skill' (an id or '@owner/slug').")
        if sk.get("mode", "always") not in MODES:
            errors.append(f"skill {sk.get('skill')}: mode must be one of: {', '.join(MODES)}.")
    always = [sk for sk in skills if sk.get("mode", "always") == "always"]
    if len(always) > 3:
        warnings.append(
            f"{len(always)} skills load on every run. Make the ones only some jobs need on_demand."
        )
    errors += ["a tool has no 'slug' (from list_connector_accounts)." for t in tools if not t.get("slug")]

    # Database: run everything twice, as a retried setup would
    db = sqlite3.connect(":memory:")
    for i, sql in enumerate(statements(read(folder, "schema.sql")), 1):
        if len(sql) > LIMITS["SQL_MAX_CHARS"]:
            errors.append(f"schema.sql statement {i} is over {LIMITS['SQL_MAX_CHARS']} characters.")
        if not SAFE_SQL.match(sql):
            errors.append(
                f"schema.sql statement {i} is not safe to run twice. "
                "Use IF NOT EXISTS, or INSERT with ON CONFLICT."
            )
        try:
            db.execute(sql)
            db.execute(sql)
        except sqlite3.Error as exc:
            errors.append(f"schema.sql statement {i} fails: {exc}")
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        if table.startswith("sqlite_"):
            continue
        if table.lower() in ("job_runs", "runs", "job_log"):
            warnings.append(f"table {table}: a finished task already says that a job was done.")
        columns = db.execute(f'PRAGMA table_info("{table}")').fetchall()
        if not any(c[5] for c in columns):
            errors.append(f"table {table} has no primary key.")
        if not any(ix[2] for ix in db.execute(f'PRAGMA index_list("{table}")')):
            warnings.append(
                f"table {table} has no UNIQUE key, so running a job twice can add the same row twice."
            )

    # Artifacts: their queries run on those tables
    artifacts = plan.get("artifacts") or []
    if len(artifacts) > LIMITS["ARTIFACTS_MAX"]:
        errors.append(f"at most {LIMITS['ARTIFACTS_MAX']} artifacts.")
    for art in artifacts:
        name, queries, columns = art.get("name") or "?", art.get("queries") or {}, {}
        body = read(folder, art.get("file") or "")
        if not body.strip():
            errors.append(f"artifact '{name}': file {art.get('file')} is missing or empty.")
        if len(body.encode()) > LIMITS["ARTIFACT_BODY_BYTES_MAX"]:
            errors.append(f"artifact '{name}' is over {LIMITS['ARTIFACT_BODY_BYTES_MAX']} bytes.")
        if len(queries) > LIMITS["ARTIFACT_QUERIES_MAX"]:
            errors.append(f"artifact '{name}': at most {LIMITS['ARTIFACT_QUERIES_MAX']} queries.")
        for q, sql in queries.items():
            if not re.fullmatch(r"\w+", q):
                errors.append(f"artifact '{name}': query name '{q}' must be letters, digits and underscores.")
            if isinstance(sql, dict):  # a live read from one of the harness's tools: checked when saved
                if not sql.get("tool") or not sql.get("path"):
                    errors.append(f"artifact '{name}': live read '{q}' needs tool and path.")
                continue
            if not READ_SQL.match(sql):
                errors.append(f"artifact '{name}': query '{q}' must be one SELECT.")
                continue
            try:
                named = dict.fromkeys(re.findall(r"(?<![:\w]):([A-Za-z_]\w*)", sql))  # filter values
                columns[q] = {c[0] for c in db.execute(sql, named).description}
            except sqlite3.Error as exc:
                errors.append(f"artifact '{name}': query '{q}' fails: {exc}")
        for q, col in VALUE_REF.findall(body):
            if q == "filter" and art.get("filters"):
                continue  # {{filter.name}} shows what the person viewing chose
            if q not in queries:
                errors.append(f"artifact '{name}' shows {{{{{q}.{col}}}}}, but has no query '{q}'.")
            elif q in columns and col not in columns[q]:
                errors.append(f"artifact '{name}': query '{q}' returns no column '{col}'.")
        for ref in ANY_REF.findall(VALUE_REF.sub("", body)):
            errors.append(
                f"artifact '{name}': {{{{{ref}}}}} would show as plain text. One value is "
                "{{query.column}}; rows are a ```table block with a query: line."
            )
        for q in BLOCK_QUERY.findall(body):
            if q not in queries:
                errors.append(f"artifact '{name}': a block uses query '{q}', which does not exist.")

    # First facts and tasks
    for i, fact in enumerate(plan.get("memory") or [], 1):
        text = (fact.get("text") or "").strip()
        if not text:
            errors.append(f"memory fact {i} is empty.")
        too_long(f"memory fact {i}", text, "FACT_MAX_CHARS")
        too_long(f"the space of memory fact {i}", fact.get("space") or "", "SPACE_NAME_MAX")
        if not fact.get("space"):
            errors.append(f"memory fact {i} has no space (a short topic name).")
        if fact.get("kind") not in FACT_KINDS:
            errors.append(f"memory fact {i}: kind must be one of: {', '.join(FACT_KINDS)}.")
    for i, task in enumerate(plan.get("tasks") or [], 1):
        if not (task.get("title") or "").strip():
            errors.append(f"task {i} has no title.")
        too_long(f"the title of task {i}", task.get("title") or "", "TASK_TITLE_MAX")
        too_long(f"the notes of task {i}", task.get("notes") or "", "TASK_NOTES_MAX")
        if task.get("start_date") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", task["start_date"]):
            errors.append(f"task {i}: start_date must look like 2027-01-31.")
        tags = task.get("tags") or []
        if not isinstance(tags, list) or len(tags) > LIMITS["TASK_TAGS_MAX"]:
            errors.append(f"task {i}: tags is a list of at most {LIMITS['TASK_TAGS_MAX']} names.")
            continue
        for tag in tags:
            too_long(f"a tag of task {i}", str(tag), "TAG_NAME_MAX")

    # Nothing unfinished, nothing secret
    texts = ["plan.json", "prompt.md", "schema.sql", *on_disk, *(a.get("file") or "" for a in artifacts)]
    for name in sorted(set(filter(None, texts))):
        text = read(folder, name)
        if TODO in text:
            errors.append(f"{name} still has {text.count(TODO)} TODO to fill in.")
        if SECRET.search(text):
            errors.append(
                f"{name} seems to hold a key or password. Connect the service instead; never store it."
            )
    return errors, warnings


def build_steps(folder: Path, harness_id: str) -> list[dict]:
    """Every call that builds the harness, in order. '@file' stands for that file's whole text."""
    plan = load(folder)
    out = [
        {
            "step": "create",
            "tool": "create_harness",
            "arguments": {
                "title": plan["title"],
                "persona": plan.get("persona") or "",
                "about": plan.get("about") or "",
                "harness_prompt": "@prompt.md",
                "skills": plan.get("skills") or [],
                "tools": plan.get("tools") or [],
                "team_id": plan.get("team_id"),
                "share_mode": plan.get("share_mode", "private"),
                "members": plan.get("members") or [],
                "guardrails": plan.get("guardrails", "auto"),
            },
            "then": "Record the id: done DIR create --harness-id hn_... If the answer was unclear, look in "
            "list_harnesses for this title before calling again.",
        }
    ]
    if tracks := tracks_of(plan):  # before the schedule and the tasks, which name them
        out.append(
            {
                "step": "tracks",
                "tool": "update_tracks",
                "arguments": {"harness_id": harness_id, "tracks": tracks},
            }
        )
    for i, sql in enumerate(statements(read(folder, "schema.sql")), 1):
        out.append(
            {
                "step": f"db-{i}",
                "tool": "harness_sql_write",
                "arguments": {"harness_id": harness_id, "sql": sql},
                "then": "A new database can take a minute. If it is still being set up, wait and call again.",
            }
        )
    about = plan.get("playbooks") or {}
    files = [(name, about.get(name, ""), ["playbook"]) for name in playbook_files(folder)]
    # The plan stays with the harness: it is what a later improvement compares with and goes back to.
    files += [
        (
            "setup/plan.json",
            "How this harness was planned: goal, schedule, skills, tools, first tasks",
            ["setup"],
        ),
        ("setup/prompt.md", "The first harness prompt, kept because an update replaces it", ["setup"]),
        ("setup/schema.sql", "The first database tables", ["setup"]),
    ]
    for name, line, tags in files:
        local = folder / name.removeprefix("setup/")
        if not local.is_file():
            continue
        where, _, base = name.rpartition("/")
        out.append(
            {
                "step": f"file-{name}",
                "tool": "upload_harness_file",
                "arguments": {
                    "harness_id": harness_id,
                    "name": base,
                    "path": where,
                    "size": local.stat().st_size,
                    "mime": "application/json" if base.endswith(".json") else "text/plain",
                },
                "local_file": str(local.resolve()),
                "then": {
                    "do": "Run the upload command it returns with local_file, then finish with its file_id.",
                    "tool": "finish_harness_file",
                    "arguments": {
                        "harness_id": harness_id,
                        "about": line,
                        "tags": tags,
                        "text": f"@{local.relative_to(folder).as_posix()}",
                    },
                },
            }
        )
    # After the playbooks, because its jobs name them.
    out.append(
        {
            "step": "schedule",
            "tool": "update_schedule",
            "arguments": {
                "harness_id": harness_id,
                "jobs": jobs_of(plan),
            },
        }
    )
    facts, per = plan.get("memory") or [], LIMITS["FACTS_PER_SAVE"]
    for i in range(0, len(facts), per):
        out.append(
            {
                "step": f"memory-{i // per + 1}",
                "tool": "save_memory",
                "arguments": {"harness_id": harness_id, "facts": facts[i : i + per]},
            }
        )
    for art in plan.get("artifacts") or []:
        out.append(
            {
                "step": f"artifact-{art['name']}",
                "tool": "save_artifact",
                "arguments": {
                    "harness_id": harness_id,
                    "name": art["name"],
                    "markdown": f"@{art['file']}",
                    "queries": art.get("queries") or {},
                },
            }
        )
    for i, task in enumerate(plan.get("tasks") or [], 1):
        out.append({"step": f"task-{i}", "tool": "add_task", "arguments": {"harness_id": harness_id, **task}})
    return out


def preview(folder: Path) -> str:
    plan, db = load(folder), sqlite3.connect(":memory:")
    for sql in statements(read(folder, "schema.sql")):
        try:
            db.execute(sql)
        except sqlite3.Error:
            pass  # check reports it
    tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    share = plan.get("share_mode", "private")
    who = {"private": "Only you", "team": "Everyone in the team"}.get(
        share, "These people: " + ", ".join(plan.get("members") or [])
    )

    def rows(items: list[str]) -> str:
        return "\n".join(f"- {i}" for i in items) or "- None"

    about = plan.get("playbooks") or {}
    jobs = jobs_of(plan)
    if not any(j["name"].strip().lower() == FIRST_JOB.lower() for j in jobs):
        jobs = [{"name": FIRST_JOB, "every": "week", "days": ["mon"]}, *jobs]  # Iconik adds it

    def job_line(job: dict) -> str:
        starts = f", starting on {job['starts_on']}" if job.get("starts_on") else ""
        paused = "" if job.get("active", True) else " (paused)"
        how = f". How: {job['playbook']}" if job.get("playbook") else ""
        why = job.get("notes") or (FIRST_JOB_NOTES if job["name"] == FIRST_JOB else "")
        often = how_often(job)
        often = often[0].lower() + often[1:]
        part = f" [{job['track']}]" if job.get("track") else ""
        return f"**{job['name']}**{part}{paused}: {often}{starts}{'. ' if why else ''}{why.rstrip('.')}{how}"

    sections = [
        f"# {plan.get('title')}",
        f"{plan.get('about')}\n\n**Goal:** {plan.get('goal')}\n**Who can open it:** {who}\n"
        f"**When agents ask you first:** {GUARDRAILS.get(plan.get('guardrails', 'auto'), '?')}",
        "## What it is told to do\n\n"
        + re.sub(r"^#+ ", "### ", read(folder, "prompt.md").strip(), flags=re.M),
        *(
            [
                "## Lines of work\n"
                + rows([f"**{t.get('name')}**: {t.get('goal') or 'no goal yet'}" for t in tracks_of(plan)])
            ]
            if tracks_of(plan)
            else []
        ),
        "## Schedule\nTimes are in the timezone of "
        f"{'the team' if plan.get('team_id') else 'your personal settings'}.\n"
        + rows([job_line(j) for j in jobs]),
        "## Playbooks\n" + rows([f"{n}: {about.get(n, '')}" for n in playbook_files(folder)]),
        "## Skills\n"
        + rows(
            [
                f"{s.get('skill')} ({'every run' if s.get('mode', 'always') == 'always' else 'when needed'})"
                for s in plan.get("skills") or []
            ]
        ),
        "## Connected tools\n" + rows([t.get("slug", "?") for t in plan.get("tools") or []]),
        "## Remembered from the start\n" + rows([f.get("text", "") for f in plan.get("memory") or []]),
        "## Database tables\n" + rows([t for t in tables if not t.startswith("sqlite_")]),
        "## Pages you can come back to\n" + rows([a.get("name", "") for a in plan.get("artifacts") or []]),
        "## First tasks\n"
        + rows(
            [
                t.get("title", "")
                + (f" (for {t['assignee']})" if t.get("assignee") else "")
                + (f" (from {t['start_date']})" if t.get("start_date") else "")
                + (f" (tags: {', '.join(map(str, t['tags']))})" if t.get("tags") else "")
                for t in plan.get("tasks") or []
            ]
        ),
    ]
    return "\n\n".join(sections)


def cmd_new(folder: Path, title: str) -> None:
    if (folder / "plan.json").exists():
        stop(f"{folder} already has a plan. Edit it, or choose another folder.")
    for name, text in {
        "plan.json": json.dumps(skeleton(title), indent=2, ensure_ascii=False) + "\n",
        "prompt.md": PROMPT,
        "schema.sql": SCHEMA,
        "playbooks/first-job.md": PLAYBOOK,
        "artifacts/overview.md": DASHBOARD,
    }.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    print(f"Plan started in {folder}. Fill in every TODO, then run: check")


def cmd_check(folder: Path) -> bool:
    errors, warnings = check(folder)
    for line in errors:
        print(f"ERROR   {line}")
    for line in warnings:
        print(f"WARNING {line}")
    print(f"{len(errors)} errors, {len(warnings)} warnings." + ("" if errors else " Ready to preview."))
    return not errors


def fingerprint(folder: Path) -> str:
    """Changes when any file of the plan does."""
    names = ["plan.json", "prompt.md", "schema.sql", *playbook_files(folder)]
    names += sorted(p.relative_to(folder).as_posix() for p in folder.glob("artifacts/**/*.md"))
    return hashlib.sha256("\0".join(f"{n}\0{read(folder, n)}" for n in names).encode()).hexdigest()


def save_state(folder: Path, state: dict) -> None:
    (folder / "state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def cmd_preview(folder: Path) -> None:
    if check(folder)[0]:
        stop("the plan has errors. Run: check")
    print(preview(folder))
    save_state(folder, {**load_state(folder), "shown": fingerprint(folder)})
    print(
        "\n(For you: show the user this page, then stop and wait for their yes. Then run: steps)",
        file=sys.stderr,
    )


def cmd_steps(folder: Path) -> None:
    if check(folder)[0]:
        stop("the plan has errors. Run: check")
    state = load_state(folder)
    # Until the harness exists, the user must have seen exactly this plan: what they said yes to is what
    # gets built.
    if state["harness_id"] is None and state.get("shown") != fingerprint(folder):
        stop(
            "the user has not seen this version of the plan. Run: preview. Show them the page and wait for "
            "their yes. Answers to your questions are not a yes to a plan they have not seen."
        )
    left = [s for s in build_steps(folder, state["harness_id"] or "hn_...") if s["step"] not in state["done"]]
    if state["harness_id"] is None:
        left = left[:1]  # everything else needs the harness id
    note = "'@file' means: pass that file's whole text. Record each finished step with: done"
    print(json.dumps({"note": note, "left": len(left), "steps": left}, indent=2, ensure_ascii=False))


def cmd_done(folder: Path, names: list[str], harness_id: str | None) -> None:
    state = load_state(folder)
    known = [s["step"] for s in build_steps(folder, "hn_...")]
    if unknown := [n for n in names if n not in known]:
        stop(f"no such step: {', '.join(unknown)}")
    if harness_id:
        if not harness_id.startswith("hn_"):
            stop("a harness id starts with hn_.")
        if state["harness_id"] not in (None, harness_id):
            stop(f"this plan already built {state['harness_id']}.")
        state["harness_id"] = harness_id
    if "create" in names and not state["harness_id"]:
        stop("give the new harness's id: done DIR create --harness-id hn_...")
    state["done"] += [n for n in names if n not in state["done"]]
    save_state(folder, state)
    left = [n for n in known if n not in state["done"]]
    print(
        f"{len(state['done'])} of {len(known)} done."
        + (f" Next: {left[0]}" if left else " The harness is built.")
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan an Iconik harness and list the calls that build it.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("new", "check", "preview", "steps", "done"):
        p = sub.add_parser(name)
        p.add_argument("dir", type=Path)
        if name == "new":
            p.add_argument("--title", required=True)
        if name == "done":
            p.add_argument("steps", nargs="+")
            p.add_argument("--harness-id")
    args = parser.parse_args()
    if args.command == "new":
        cmd_new(args.dir, args.title)
    elif args.command == "check":
        sys.exit(0 if cmd_check(args.dir) else 1)
    elif args.command == "preview":
        cmd_preview(args.dir)
    elif args.command == "steps":
        cmd_steps(args.dir)
    else:
        cmd_done(args.dir, args.steps, args.harness_id)


if __name__ == "__main__":
    main()
