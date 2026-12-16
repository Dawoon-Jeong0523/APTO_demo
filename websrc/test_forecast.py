"""Synthetic, internal APTO fixtures. Never copy to a workshop export."""
import contextlib
import io
import json
import sqlite3
import unittest
from unittest.mock import patch

try:
    import forecast as f
except ModuleNotFoundError:
    from . import forecast as f

NOW = "2026-12-17T00:00:00Z"


def evidence(key, layer="trade", **overrides):
    item = dict(id=key, work_id=key, layer=layer, subject_ref="USA-CHN-HS2007-AI103",
                snapshot_id="APTO-replay-2023", available_on="2026-12-01",
                expires_on="2027-06-01", share="approved", revoked=False,
                scope="public_summary", contains_model_score=False,
                source="Synthetic source", summary="Synthetic note " + key,
                limitation="Testing only.", counterevidence="No real observations.")
    return dict(item, **overrides)


def packet(arm="P1", rows=None, **kwargs):
    if rows is None:
        rows = [evidence("history"), evidence("study", "research")]
    clearance = kwargs.pop("clearances", {r["id"]: f.digest(r) for r in rows})
    return f.preview(arm=arm, evidence=rows, clearances=clearance, as_of=NOW[:10], **kwargs)


class MockTransport:
    """Create and bind fixture IDs in memory. No transport for real runs."""
    def __init__(self, db):
        self.db = db

    def receive(self, preview):
        r = preview["local_record"]
        event = {k: r[k] for k in ("event_id", "snapshot_id", "subject_ref", "cutoff",
                                   "target_end", "criteria", "source", "rule_version")}
        self.db.execute("INSERT OR IGNORE INTO event VALUES (?,?,?)",
                        (r["event_id"], r["snapshot_id"], f.encode(event).decode()))
        receipt = {k: r[k] for k in ("run_id", "event_id", "snapshot_id", "arm", "replicate",
                                      "request_hash", "evidence_hash", "idempotency_key")}
        receipt.update(settings=f.encode(r["settings"]).decode(), local_hash=f.digest(r),
                       question_id="fixture-q-" + r["run_id"], task_id="fixture-t-" + r["run_id"],
                       created_at="2026-12-16T17:00:00Z", owner="fixture")
        self.db.execute("""INSERT INTO run VALUES (
            :run_id,:event_id,:snapshot_id,:arm,:replicate,:settings,
            :request_hash,:evidence_hash,:local_hash,:question_id,:task_id,
            :idempotency_key,:created_at,:owner)""", receipt)
        response = dict(id=receipt["task_id"], status="completed", partial=False,
                        question=dict(preview["body_preview"]["question"], id=receipt["question_id"]),
                        forecast=dict(generated_at="2026-12-16T17:30:00Z",
                                      forecast_data=dict(value=0.25, unit="probability"),
                                      sources=["Fixture only"], write_up="Synthetic unit test."))
        return receipt, response


def review(raw):
    return dict(response_hash=f.digest(raw), decision="approved", reviewer="second-tester",
                reviewed_at="2026-12-16T18:00:00Z")


def exercise_fixture(name):
    """Load a predetermined synthetic response in an isolated, ephemeral registry."""
    if name not in f.FIXTURES:
        raise ValueError("Unknown test case.")
    with contextlib.closing(f.fresh_registry()) as db:
        p = packet()
        receipt, raw = MockTransport(db).receive(p)
        data = raw["forecast"]["forecast_data"]
        if name == "partial":
            raw["partial"] = True
        elif name == "pending":
            raw["status"] = "synthesizing"
        elif name == "wrong-task":
            raw["id"] = "different"
        elif name == "stale":
            receipt["snapshot_id"] = "old"
        elif name == "bad-units":
            data["unit"] = "unspecified"
        elif name == "zero":
            data["value"] = 0
        elif name == "missing":
            data["value"] = None
        approval = {} if name == "unreviewed" else review(raw)
        if name == "duplicate":
            f.normalize(db, p, receipt, raw, approval, NOW)
        return dict(f.normalize(db, p, receipt, raw, approval, NOW), fixture=name)


class TestPreview(unittest.TestCase):
    def test_cli_offline(self):
        with patch("socket.socket", side_effect=AssertionError("network attempted")):
            for args, status in [(["preview", "--event", "national-2035", "--arm", "P1"], "blocked"),
                                 (["import-response", "--fixture", "partial", "--dry-run"], "held")]:
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(f.main(args), 0)
                self.assertEqual(json.loads(out.getvalue())["status"], status)

    def test_blocked_drafts(self):
        for event in f.EVENTS:
            for arm in f.ARMS:
                preview = f.preview(event, arm)
                r = preview["local_record"]
                self.assertFalse(r["dispatch_allowed"])
                self.assertIsNone(r["forecast_probability"])
                self.assertTrue(r["blockers"])
                self.assertEqual(r["selected_for_dispatch"], [])
                self.assertNotIn("context", preview["body_preview"])
        first, second = [f.preview("optical-2028", reach_km=n) for n in (2, 10)]
        self.assertNotEqual(first["local_record"]["event_id"], second["local_record"]["event_id"])
        self.assertIn("2 km", first["body_preview"]["question"]["title"])
        self.assertIn("10 km", second["body_preview"]["question"]["title"])
        with self.assertRaises(ValueError):
            f.preview(arm="M")
        with self.assertRaises(ValueError):
            f.preview(replicate=0)

    def test_nested_arms_and_retries(self):
        rows = [evidence("second"), evidence("study", "research"), evidence("first")]
        arms = [packet(a, rows) for a in f.ARMS]
        a, b, c = [x["body_preview"] for x in arms]
        self.assertNotIn("context", a)
        self.assertEqual(a["question"], c["question"])
        self.assertEqual(b["context"], c["context"][:-1])
        self.assertEqual(arms[1]["local_record"]["history_hash"], arms[2]["local_record"]["history_hash"])
        self.assertEqual(f.encode(arms[2]), f.encode(packet("P2", rows)))
        arms.append(packet("P2", rows, replicate=2))
        for field in ["run_id", "question_ref", "idempotency_key"]:
            self.assertEqual(len({x["local_record"][field] for x in arms}), 4)
        with contextlib.closing(f.fresh_registry()) as db:
            ids = [MockTransport(db).receive(p)[0] for p in arms]
            self.assertEqual(len({x["question_id"] for x in ids}), 4)
            self.assertEqual(len({x["task_id"] for x in ids}), 4)

    def test_screen(self):
        for k, value in dict(available_on=None, share="review", revoked=True, expires_on="2026-10-30",
                             subject_ref="wrong", snapshot_id="wrong", summary="/internal/data",
                             limitation="ask person@example.com", source="unpublished draft",
                             counterevidence="", scope="raw_text", contains_model_score=True).items():
            with self.subTest(k=k):
                item = evidence("history", **{k:value})
                self.assertNotIn("context", packet(rows=[item])["body_preview"])
        item = evidence("history")
        for rows in [[item, item], [item, evidence("other", work_id="history")],
                     [dict(item, available_on="2026-12-17")]]:
            self.assertNotIn("context", packet(rows=rows)["body_preview"])
        self.assertNotIn("context", packet(rows=[item], clearances={})["body_preview"])
        self.assertNotIn("context", packet("P2", [item])["body_preview"])
        self.assertNotIn("context", packet("P2", [evidence("study", "research")])["body_preview"])


class TestImport(unittest.TestCase):
    def test_all_fixtures(self):
        for name in f.FIXTURES:
            with self.subTest(name=name):
                result = exercise_fixture(name)
                self.assertIsNone(result["published_probability"])
                self.assertFalse(result["booth_export_allowed"])
                if name in ("complete", "zero"):
                    self.assertEqual(result["probability"], 0 if name == "zero" else 0.25)
                    self.assertEqual(result["status"], "reviewed_fixture")
                else:
                    self.assertIsNone(result["probability"])
                    self.assertEqual(result["status"], "held")

    def test_foreign_keys(self):
        with contextlib.closing(f.fresh_registry()) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO accepted VALUES ('missing','x',0,'tester','date')")

    def test_invalid_inputs(self):
        with contextlib.closing(f.fresh_registry()) as db:
            p = packet()
            receipt, raw = MockTransport(db).receive(p)
            base = raw["forecast"]
            altered = [dict(raw, partial=x) for x in (None, 0, "false")]
            altered.extend([dict(raw, question=dict(raw["question"], id="other")),
                            dict(raw, question=dict(raw["question"], title="Changed")),
                            dict(raw, status="failed")])
            for change in [dict(generated_at=t) for t in ("2026-12-16", "bad", "2026-12-16T20:00:00Z",
                           "2026-12-16T12:00:00Z", "2026-12-16T17:20:00")] + [
                           dict(sources=[]), dict(write_up=""), dict(forecast_data={})] + [
                           dict(forecast_data=dict(unit="probability", value=n)) for n in (-1, 1.01, "0", False)]:
                altered.append(dict(raw, forecast=dict(base, **change)))
            for bad in altered:
                self.assertEqual(f.normalize(db,p,receipt,bad,review(bad),NOW)["status"], "held")
            for k in ("task_id", "local_hash", "question_id", "evidence_hash", "request_hash", "settings"):
                bad = dict(receipt, **{k:"wrong"})
                self.assertEqual(f.normalize(db,p,bad,raw,review(raw),NOW)["status"], "held")
            for change in [dict(reviewer="fixture"), dict(response_hash="other"), dict(decision="pending")]:
                verdict = dict(review(raw), **change)
                self.assertEqual(f.normalize(db,p,receipt,raw,verdict,NOW)["status"], "held")
            changed = dict(p, body_preview={"question":{}})
            self.assertEqual(f.normalize(db,changed,receipt,raw,review(raw),NOW)["status"], "held")
            raw["forecast"]["forecast_data"] = {"unit":"percent", "value":25}
            self.assertEqual(f.normalize(db,p,receipt,raw,review(raw),NOW)["probability"], 0.25)


if __name__ == "__main__":
    unittest.main()
