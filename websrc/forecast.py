"""Private, offline APTO preview and fixture verifier. No submit command.

An authorized connected worker would need to revalidate the exact bytes,
scope, permission expiry, quota and cost, submit and poll the same task,
then return its binding receipt and unmodified response. This module uses
an in-memory test registry and an invented fixture envelope only. Its
normalization must be checked against the then-current API before live use.
No output from this module constitutes approval to publish at the booth.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import re
import sqlite3
from collections import Counter

ARMS = ("P0", "P1", "P2")
EVENTS = ("national-2035", "optical-2028", "optical-2km", "optical-10km")
CUTOFF = "2026-12-16"
SETTINGS = {"version": "offline-v1", "include_model_score": False}
FIXTURES = ("partial", "pending", "wrong-task", "stale", "bad-units",
            "unreviewed", "missing", "duplicate", "zero", "complete")


def encode(obj):
    """Canonical request bytes for local replay and hashing."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def event_definition(alias, reach_km=10):
    if alias not in EVENTS or reach_km not in (2, 10):
        raise ValueError("Choose an available event and 2 or 10 km.")
    common = dict(cutoff=CUTOFF, policy_condition=None,
                  rule_version="workshop-v1", snapshot_id="APTO-replay-2023")
    if alias == "national-2035":
        return dict(common, event_id="us-china-ai-export-breadth-2035-v1",
            event_kind="national", subject_ref="USA-CHN-HS2007-AI103",
            target_end="2035-12-31", resolve_after=None, layer="trade",
            source="CEPII BACI HS 2007, first agreed release covering 2035",
            title="Will the United States lead China in AI-enabling export breadth in 2035?",
            description="Compare the same 103 HS 2007 goods. No policy intervention is assumed.",
            criteria=("Use the first agreed CEPII BACI HS 2007 release covering 2035. "
                      "Count distinct basket goods with export RCA strictly above 1 "
                      "using all merchandise denominators. Resolve Yes for a strict U.S. "
                      "lead and No for a tie or lower count. Defer for missing coverage."),
            blockers=["Freeze the 103-code basket and coverage rules.",
                      "Confirm the release, replication and resolution date."])
    if alias != "optical-2028":
        reach_km = 2 if alias == "optical-2km" else 10
    return dict(common, event_id=f"optical-800g-{reach_km}km-2028-v1",
        event_kind="milestone", subject_ref=f"optical-800g-{reach_km}km",
        target_end="2028-12-31", resolve_after=None, layer="frontier",
        source="Independent public test report, registry to be specified",
        title=(f"Will independent evidence that the selected 800 Gbps prototype passed "
               f"the {reach_km} km reach test be public by December 31, 2028?"),
        description="A technical milestone with no automatic link to national exports.",
        criteria=(f"Require a public independent report confirming 800 Gbps at {reach_km} km "
                  "under the agreed test protocol by the deadline. Resolve No if no "
                  "qualifying report exists in the complete registry. Defer if coverage "
                  "is incomplete. A tie rule does not apply."),
        blockers=["Specify the prototype, fiber, allowable error rate and independent test method.",
                  "Fix the public resolution source and review date."])


def date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


# Defense in depth for short, previously reviewed notes. This screen alone
# never authorizes a note. The independent clearance digest binds every field.
RESTRICTED = re.compile(
    r"[/\\@]|\b(?:private|confidential|unpublished|internal|bearer|password|"
    r"api[ _-]?key|model[ _-]?(?:probability|score)|pre_\w+)\b|"
    r"(?:\d[ .()_-]*){10,}|[\x00-\x1f]", re.I)


def screen(event, evidence, clearances, arm, as_of):
    """Only allow reviewed claims. Keep input order within each layer."""
    rows = list(evidence)
    ids = Counter(str(x.get("id")) for x in rows)
    works = Counter(str(x.get("work_id")) for x in rows)
    summaries = Counter(str(x.get("summary")).strip().casefold() for x in rows)
    decisions, history, research = [], [], []
    for x in rows:
        key = str(x.get("id", ""))
        layer = x.get("layer")
        released = date(x.get("available_on"))
        expires = date(x.get("expires_on"))
        fields = [x.get(k) for k in ("summary", "limitation", "counterevidence", "source")]
        text = " ".join(str(f) for f in fields)
        reason = None
        if arm == "P0" or (layer == "research" and arm != "P2"):
            reason = "Excluded by arm."
        elif layer not in (event["layer"], "research"):
            reason = "Wrong history layer."
        elif x.get("subject_ref") != event["subject_ref"] or x.get("snapshot_id") != event["snapshot_id"]:
            reason = "Subject or snapshot mismatch."
        elif not released or released > date(event["cutoff"]):
            reason = "Unknown or post-cutoff release."
        elif (x.get("share") not in ("public", "approved") or x.get("revoked") is not False
              or not expires or expires < as_of):
            reason = "Permission absent, expired or revoked."
        elif (not key or not x.get("work_id") or ids[key] > 1 or works[str(x["work_id"])] > 1
              or summaries[str(x.get("summary")).strip().casefold()] > 1):
            reason = "Missing or duplicate evidence identity, source or summary."
        elif (any(not isinstance(v, str) or not v.strip() for v in fields)
              or x.get("scope") != "public_summary" or RESTRICTED.search(text)
              or x.get("contains_model_score") is not False or len(text) > 49500):
            reason = "Restricted, incomplete or unsuitable note."
        elif clearances.get(key) != digest(x):
            reason = "No independent clearance for this exact evidence version."
        else:
            summary, limit, opposing, source = fields
            note = (f"{summary} Limitation — {limit} Counterevidence — {opposing} "
                    f"Source — {source} ({released.isoformat()}).")
            target = history if layer == event["layer"] else research
            target.append((key, {"text": note}))
        decisions.append({"id": key, "included": reason is None,
                          "reason": reason or "Relevant and independently cleared."})
    return history, research, decisions


def preview(event="national-2035", arm="P1", replicate=1, reach_km=10,
            evidence=(), clearances=None, as_of=None):
    if arm not in ARMS or type(replicate) is not int or replicate < 1:
        raise ValueError("Use P0, P1 or P2 and a positive integer replicate.")
    ev = event_definition(event, reach_km)
    blockers = ev.pop("blockers")
    ev["data_version"] = "reported-counts-only" if ev["event_kind"] == "national" else "no-compatible-catalog"
    when = date(as_of) if as_of else dt.datetime.now(dt.timezone.utc).date()
    if not when or (as_of and when < date(ev["cutoff"])):
        raise ValueError("Review date must be valid and no earlier than cutoff.")
    history, research, decisions = screen(ev, evidence, clearances or {}, arm, when)
    if arm != "P0" and not history:
        blockers.append("No approved history for this event.")
    if arm == "P2" and not research:
        blockers.append("Insufficient research evidence.")
    blockers.append("Offline draft. No dispatch or billing is allowed.")
    body = {"question": {"type": "binary", "title": ev["title"],
                         "description": ev["description"], "resolution_criteria": ev["criteria"]}}
    # An incomplete evidence arm never gets relabeled as an executable copy of P0/P1.
    complete = arm == "P0" or bool(history and (arm == "P1" or research))
    selected = history + research if complete else []
    if selected:
        body["context"] = [note for _, note in selected]
    request_hash = digest(body)
    evidence_hash = digest([(key, clearances[key]) for key, _ in selected])
    key = digest([ev, arm, replicate, SETTINGS, request_hash, evidence_hash])
    local = dict(ev, preview_only=True, dispatch_allowed=False, selected_for_dispatch=[],
                 status="blocked", review_state="not_reviewed", blockers=blockers,
                 evidence_review=decisions, evidence_ids=[key for key, _ in selected],
                 evidence_hash=evidence_hash, history_hash=digest(history),
                 evidence_complete=complete, arm=arm, replicate=replicate,
                 settings=dict(SETTINGS), request_hash=request_hash,
                 run_id="run-"+key, question_ref="draft-"+key,
                 idempotency_key="offline-"+key, external_question_id=None,
                 external_task_id=None, forecast_probability=None)
    return {"status": "blocked", "local_record": local, "body_preview": body}


def fresh_registry():
    """Minimal in-memory adaptation of the appendix for isolated fixture tests."""
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
      CREATE TABLE event(event_id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL,
                         event_json TEXT NOT NULL, UNIQUE(event_id,snapshot_id));
      CREATE TABLE run(run_id TEXT PRIMARY KEY, event_id TEXT NOT NULL,
        snapshot_id TEXT NOT NULL, arm TEXT CHECK(arm IN ('P0','P1','P2')),
        replicate INTEGER CHECK(replicate>0), settings TEXT NOT NULL,
        request_hash TEXT NOT NULL, evidence_hash TEXT NOT NULL, local_hash TEXT NOT NULL,
        question_id TEXT UNIQUE NOT NULL, task_id TEXT UNIQUE NOT NULL,
        idempotency_key TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL, owner TEXT NOT NULL,
        UNIQUE(event_id,arm,replicate),
        FOREIGN KEY(event_id,snapshot_id) REFERENCES event(event_id,snapshot_id));
      CREATE TABLE accepted(task_id TEXT PRIMARY KEY REFERENCES run(task_id),
        response_hash TEXT UNIQUE NOT NULL, probability REAL NOT NULL CHECK(probability BETWEEN 0 AND 1),
        reviewed_by TEXT NOT NULL, reviewed_at TEXT NOT NULL);
      CREATE TABLE quarantine(response_hash TEXT NOT NULL, reason TEXT NOT NULL);
    """)
    db.row_factory = sqlite3.Row
    return db


def timestamp(value):
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("Missing timestamp")
    t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("Missing time zone")
    return t.astimezone(dt.timezone.utc)


def normalize(db, packet, receipt, raw, review, now):
    """Verify a synthetic envelope, retaining no raw text in public-facing output."""
    default = dict(dry_run=True, synthetic=True, dispatch_allowed=False,
                   booth_export_allowed=False, published_probability=None)
    def held(reason):
        db.execute("INSERT INTO quarantine VALUES (?,?)", (raw_hash, reason))
        return dict(default, status="held", probability=None, reason=reason)

    raw_hash = "invalid"
    try:
        raw_hash = digest(raw)
        local = packet["local_record"]
        task = db.execute("SELECT * FROM run WHERE run_id=?", (local["run_id"],)).fetchone()
        if not task or task["owner"] != "fixture" or not local["evidence_complete"]:
            return held("Missing fixture registration or evidence.")
        event = db.execute("SELECT event_json FROM event WHERE event_id=?", (task["event_id"],)).fetchone()
        if (not event or any(local[k] != v for k, v in json.loads(event[0]).items())
                or task["local_hash"] != digest(local)
                or digest(packet["body_preview"]) != task["request_hash"]):
            return held("Stale event, request body or evidence version.")
        if any(receipt[k] != task[k] for k in task.keys()):
            return held("Receipt differs from the registered run.")
        if raw["id"] != task["task_id"] or raw["question"]["id"] != task["question_id"]:
            return held("Task or question mismatch.")
        if any(raw["question"][k] != v for k, v in packet["body_preview"]["question"].items()):
            return held("Changed question or resolution rule.")
        if (raw["status"] != "completed" or raw["partial"] is not False):
            return held("A complete, nonpartial result is required.")
        if (review["response_hash"] != raw_hash or review["decision"] != "approved"
                or not review["reviewer"].strip() or review["reviewer"].strip() == task["owner"]):
            return held("Independent review of these exact bytes is required.")
        if db.execute("SELECT 1 FROM accepted WHERE task_id=? OR response_hash=?",
                      (task["task_id"], raw_hash)).fetchone():
            return held("Duplicate result.")
        forecast = raw["forecast"]
        if not (timestamp(task["created_at"]) <= timestamp(forecast["generated_at"])
                <= timestamp(review["reviewed_at"]) <= timestamp(now)):
            return held("Invalid timestamp ordering.")
        if not (date(local["cutoff"]) <= timestamp(task["created_at"]).date()
                <= timestamp(forecast["generated_at"]).date() <= date(local["target_end"])):
            return held("Forecast outside its valid window.")
        if (not isinstance(forecast["sources"], list) or not forecast["sources"]
                or not all(isinstance(s, str) and s.strip() for s in forecast["sources"])
                or not isinstance(forecast["write_up"], str) or not forecast["write_up"].strip()):
            return held("Missing evidence or explanation.")
        data = forecast["forecast_data"]
        value = data["value"]
        limit = {"probability": 1, "percent": 100}.get(data["unit"])
        if (not limit or type(value) not in (float, int) or not math.isfinite(value)
                or not 0 <= value <= limit):
            return held("Missing, out-of-range or ambiguous probability.")
        probability = value / limit
        db.execute("INSERT INTO accepted VALUES (?,?,?,?,?)",
                   (task["task_id"], raw_hash, probability, review["reviewer"], review["reviewed_at"]))
        return dict(default, status="reviewed_fixture", probability=probability,
                    reason="Synthetic dry run. Separate release review required.")
    except (KeyError, TypeError, AttributeError, OverflowError, ValueError, sqlite3.IntegrityError):
        return held("Malformed, incomplete or conflicting fixture.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Internal APTO offline forecast checks")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("preview")
    p.add_argument("--event", choices=EVENTS, default="national-2035")
    p.add_argument("--reach-km", type=int, choices=(2, 10), default=10)
    p.add_argument("--arm", choices=ARMS, default="P1")
    p.add_argument("--replicate", type=int, default=1)
    i = sub.add_parser("import-response")
    i.add_argument("--fixture", choices=FIXTURES, required=True)
    i.add_argument("--dry-run", action="store_true", required=True)
    args = parser.parse_args(argv)
    if args.command == "preview":
        try:
            result = preview(args.event, args.arm, args.replicate, args.reach_km)
        except ValueError as err:
            parser.error(str(err))
    else:
        try:
            if __package__:
                from .test_forecast import exercise_fixture
            else:
                from test_forecast import exercise_fixture
        except ModuleNotFoundError:
            from tests.test_forecast import exercise_fixture
        result = exercise_fixture(args.fixture)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
