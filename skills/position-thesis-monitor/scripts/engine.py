"""Durable single-writer monitoring, bounded semantic work, and review handoff."""
from __future__ import annotations
import json
import math
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from jev_client import JevError, judge, validate_response
from questions import PACK_VERSION, build, scope_request, direction_request
from source_io import chunks, digest
from evaluate_predicate import evaluate_contract
from market_signal import classify as classify_market
from market_questions import build as build_market, VERSION as MARKET_VERSION
import unified

POLICY_VERSION = "ptm-policy-3.0"


def now():
    return datetime.now(timezone.utc)


def stamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Time must include timezone")
    return parsed


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_plan(plan):
    require(isinstance(plan, dict), "Plan must be an object")
    require(isinstance(plan.get("id"), str) and plan["id"], "Case id required")
    require(plan.get("mode") in {"simulation", "live"}, "mode must be simulation or live")
    effective = stamp(plan["effective_at"])
    require(isinstance(plan.get("hypotheses"), list), "hypotheses must be a list; thin start may use []")
    ids = set()
    for h in plan["hypotheses"]:
        require(all(isinstance(h.get(k), str) and h[k].strip() for k in ("id", "claim", "counter_condition")), "Hypothesis needs id, claim and counter-condition")
        require(h["id"] not in ids, "Duplicate hypothesis")
        ids.add(h["id"])
        require(h.get("status") in {"draft", "core"}, "Hypothesis status must be draft or core")
        if plan["mode"] == "live" and h["status"] == "core":
            require(h.get("user_confirmed") is True and h.get("confirmation_ref"), "Live core belief requires actual user confirmation")
        require(h.get("origin") in {"user_stated", "agent_inferred", "simulation"}, "Explicit hypothesis origin required")
        if plan["mode"] == "live":
            require(h["origin"] != "simulation", "Simulation beliefs cannot enter a live plan")
    for fact in plan.get("baseline", []):
        require(stamp(fact["available_at"]) <= effective, "Future information in the initial baseline")
        require(fact.get("source_url") and fact.get("summary"), "Baseline needs source and summary")
    sources = plan.get("sources", [])
    require(isinstance(sources, list) and sources, "At least one registered source required")
    require(len({s["id"] for s in sources}) == len(sources), "Duplicate source id")
    for source in sources:
        require(source.get("family") and source.get("url_prefix", "").startswith("https://"), "Source needs a provenance family and HTTPS scope")
        require(source.get("cadence") in {"daily", "weekly", "event", "manual"}, "Explicit source cadence required")
    budget = plan.get("budget", {})
    for key in ("max_calls", "max_events", "max_chunks_per_event"):
        require(type(budget.get(key)) is int and 0 < budget[key] <= 200, f"Bounded positive budget required: {key}")
    threshold = plan.get("policy", {}).get("review_confidence", 0.8)
    require(type(threshold) in (int, float) and math.isfinite(threshold) and 0 <= threshold <= 1, "Invalid review threshold")
    if plan["mode"] == "live":
        require(plan.get("policy", {}).get("calibration_status") in {"pilot", "validated"}, "Live policy must declare pilot or validated")
    for action in plan.get("actions", []):
        require(action.get("user_confirmed") is True or plan["mode"] == "simulation", "Action contract needs user confirmation")
        require(action.get("id") and action.get("predicate"), "Incomplete action contract")
    dump(plan)


class Engine:
    def __init__(self, workspace):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.workspace / "monitor.sqlite", timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS plans(case_id TEXT, version INTEGER, effective TEXT, data TEXT, PRIMARY KEY(case_id,version));
        CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY, source_id TEXT, origin_id TEXT, available TEXT, data TEXT);
        CREATE TABLE IF NOT EXISTS mappings(case_id TEXT, version INTEGER, event_id TEXT, status TEXT, error TEXT, PRIMARY KEY(case_id,version,event_id));
        CREATE TABLE IF NOT EXISTS decisions(decision_id TEXT PRIMARY KEY, case_id TEXT, event_id TEXT, chunk_index INTEGER, data TEXT);
        CREATE TABLE IF NOT EXISTS signals(case_id TEXT, version INTEGER, event_id TEXT, hypothesis_id TEXT, period TEXT, data TEXT, PRIMARY KEY(case_id,version,event_id,hypothesis_id));
        CREATE TABLE IF NOT EXISTS jobs(job_id TEXT PRIMARY KEY, case_id TEXT, status TEXT, lease_until TEXT, data TEXT);
        CREATE TABLE IF NOT EXISTS outbox(alert_id TEXT PRIMARY KEY, case_id TEXT, status TEXT, data TEXT);
        CREATE TABLE IF NOT EXISTS watermarks(case_id TEXT, source_id TEXT, cursor TEXT, status TEXT, data TEXT, PRIMARY KEY(case_id,source_id));
        CREATE TABLE IF NOT EXISTS scans(scan_id TEXT PRIMARY KEY, case_id TEXT, as_of TEXT, status TEXT, data TEXT);
        CREATE TABLE IF NOT EXISTS actions(case_id TEXT, action_id TEXT, data TEXT, PRIMARY KEY(case_id,action_id));
        CREATE TABLE IF NOT EXISTS locks(case_id TEXT PRIMARY KEY, owner TEXT, expires TEXT);
        CREATE TABLE IF NOT EXISTS assessments(case_id TEXT,hypothesis_id TEXT,as_of TEXT,data TEXT,PRIMARY KEY(case_id,hypothesis_id,as_of));
        CREATE TABLE IF NOT EXISTS observations(observation_id TEXT PRIMARY KEY,case_id TEXT,as_of TEXT,data TEXT);
        CREATE TABLE IF NOT EXISTS fusions(case_id TEXT,version INTEGER,as_of TEXT,data TEXT,PRIMARY KEY(case_id,version,as_of));
        """)

    def close(self):
        self.db.close()

    def add_plan(self, plan):
        validate_plan(plan)
        previous = self.db.execute("SELECT * FROM plans WHERE case_id=? ORDER BY version DESC LIMIT 1", (plan["id"],)).fetchone()
        if previous and json.loads(previous["data"]) == plan:
            return previous["version"]
        require(not previous or stamp(plan["effective_at"]) >= stamp(previous["effective"]), "Plan revisions cannot silently rewrite the past")
        version = previous["version"] + 1 if previous else 1
        with self.db:
            self.db.execute("INSERT INTO plans VALUES(?,?,?,?)", (plan["id"], version, plan["effective_at"], dump(plan)))
            for action in plan.get("actions", []):
                old_action = self.db.execute("SELECT data FROM actions WHERE case_id=? AND action_id=?", (plan["id"], action["id"])).fetchone()
                new_action = dict(action)
                if old_action:
                    existing = json.loads(old_action["data"])
                    spec_keys = ("predicate", "trigger_semantics", "rearm_rule", "cooldown_seconds", "minimum_duration_seconds")
                    if all(existing.get(k) == action.get(k) for k in spec_keys):
                        for field in ("status", "last_predicate_result", "condition_true_since", "last_triggered_at", "last_evaluated_at"):
                            if field in existing: new_action[field] = existing[field]
                self.db.execute("INSERT OR REPLACE INTO actions VALUES(?,?,?)", (plan["id"], action["id"], dump(new_action)))
        return version

    def plan(self, case_id, as_of=None):
        rows = self.db.execute("SELECT * FROM plans WHERE case_id=? ORDER BY version DESC", (case_id,)).fetchall()
        for row in rows:
            if as_of is None or stamp(row["effective"]) <= stamp(as_of):
                return json.loads(row["data"]), row["version"]
        raise ValueError("No plan exists at this replay time")

    def ingest(self, case_id, event, *, as_of):
        plan, version = self.plan(case_id, as_of)
        require(stamp(event["available_at"]) <= stamp(as_of), "Future document rejected by replay cutoff")
        source = next((s for s in plan["sources"] if s["id"] == event["source_id"]), None)
        require(source is not None, "Unregistered source")
        parsed, prefix = urlparse(event["source_url"]), urlparse(source["url_prefix"])
        require(parsed.scheme == "https" and parsed.hostname == prefix.hostname and parsed.path.startswith(prefix.path), "Source URL outside registered scope")
        require(isinstance(event.get("text"), str) and event["text"].strip(), "Empty source is a failure, not no-change")
        require(event.get("origin_id"), "Original source event identity required")
        if plan["mode"] == "live":
            require(event.get("capture_path"), "Live text requires a capture receipt")
            receipt_path = Path(event["capture_path"])
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            require(receipt["source_url"] == event["source_url"] and receipt["text_sha256"] == digest(event["text"]), "Capture text provenance mismatch")
            require(digest((receipt_path.parent / receipt["raw_file"]).read_bytes()) == receipt["sha256"], "Capture raw hash mismatch")
        clean = {k: event[k] for k in ("source_id", "source_url", "origin_id", "available_at", "text")}
        for k in ("title", "period", "capture_path"):
            if k in event:
                clean[k] = event[k]
        clean["family"] = source["family"]
        clean["source_kind"] = source.get("kind", "public")
        clean["text_hash"] = digest(clean["text"])
        clean["simulation"] = plan["mode"] == "simulation"
        # Only parse official SEC document headers; input labels never issue hard triggers.
        import re
        form = re.search(r"\bFORM\s+(10-K|10-Q|8-K)\b", clean["text"][:6500], re.I) if parsed.hostname == "www.sec.gov" else None
        clean["form"] = form.group(1).upper() if form else None
        event_id = digest(dump([case_id, source["family"], clean["origin_id"], clean["text_hash"]]))
        clean["id"] = event_id
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?)", (event_id, source["id"], clean["origin_id"], clean["available_at"], dump(clean)))
            self.db.execute("INSERT OR IGNORE INTO mappings VALUES(?,?,?,'pending',NULL)", (case_id, version, event_id))
        return event_id

    def source_result(self, case_id, source_id, as_of, *, status, cursor=None, event_ids=(), error=None):
        plan, _ = self.plan(case_id, as_of)
        require(any(s["id"] == source_id for s in plan["sources"]), "Unregistered source status")
        require(status in {"success", "failed", "partial"}, "Invalid source status")
        old = self.db.execute("SELECT * FROM watermarks WHERE case_id=? AND source_id=?", (case_id, source_id)).fetchone()
        for event_id in event_ids:
            row = self.db.execute("SELECT e.* FROM events e JOIN mappings m ON e.event_id=m.event_id WHERE m.case_id=? AND e.event_id=?", (case_id, event_id)).fetchone()
            require(row is not None and row["source_id"] == source_id and stamp(row["available"]) <= stamp(as_of), "Cannot commit watermark before matching evidence is persisted")
        if status == "success":
            require(isinstance(cursor, str) and cursor, "Successful capture requires a cursor")
            # Cursors are ISO instants here, making accidental backwards writes rejectable.
            require(stamp(cursor) <= stamp(as_of), "Future source watermark")
            require(not old or not old["cursor"] or stamp(cursor) >= stamp(old["cursor"]), "Watermark cannot move backwards")
        else:
            cursor = old["cursor"] if old else None
        prior = json.loads(old["data"]) if old else {}
        epoch = prior.get("failure_epoch") if old and old["status"] != "success" else as_of
        record = {"as_of": as_of, "error": error, "event_ids": list(event_ids), "failure_epoch": None if status == "success" else epoch, "last_success_at": as_of if status == "success" else prior.get("last_success_at")}
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO watermarks VALUES(?,?,?,?,?)", (case_id, source_id, cursor, status, dump(record)))
            if status != "success":
                self._alert(case_id, f"coverage:{source_id}:{epoch}", {"kind": "coverage", "as_of": as_of, "title": "来源覆盖下降", "summary": "指定来源本次未完成采集，不能据此判断没有变化。", "source_id": source_id})

    def _alert(self, case_id, key, data):
        alert_id = digest(case_id + ":" + key)
        self.db.execute("INSERT OR IGNORE INTO outbox VALUES(?,?,'pending',?)", (alert_id, case_id, dump({**data, "id": alert_id})))
        return alert_id

    def _job(self, case_id, origin, event_ids, reasons, checks=None, as_of=None):
        job_id = digest(case_id + ":" + origin)
        row = self.db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        checks = checks or ["read_primary", "scope_and_period", "hypothesis_impact", "counterevidence"]
        old = json.loads(row["data"]) if row else {}
        ids = sorted(set(old.get("event_ids", [])) | set(event_ids))
        # A completed event family is reopened only by new source content, not another scan.
        changed = bool(set(ids) - set(old.get("event_ids", [])))
        data = {**old, "id": job_id, "case_id": case_id, "origin": origin, "event_ids": ids, "reasons": sorted(set(old.get("reasons", [])) | set(reasons)), "required_checks": sorted(set(old.get("required_checks", [])) | set(checks)), "as_of": as_of or old.get("as_of"), "attempts": old.get("attempts", 0)}
        data.setdefault('triggered_at',data['as_of'])
        status = "qualified" if not row or (row["status"] in {"completed","running"} and changed) else row["status"]
        lease=row['lease_until'] if row else None
        if changed and row and row['status'] in {'completed','running'}:
            lease=None;data.pop('lease_token',None)
            if data.get('result'):data.setdefault('result_history',[]).append(data.pop('result'))
        self.db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?)", (job_id, case_id, status, lease, dump(data)))
        return job_id

    def _claim_run(self, case_id):
        owner = str(uuid.uuid4())
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old = self.db.execute("SELECT * FROM locks WHERE case_id=?", (case_id,)).fetchone()
            require(not old or stamp(old["expires"]) <= now(), "Another scan owns this case")
            self.db.execute("INSERT OR REPLACE INTO locks VALUES(?,?,?)", (case_id, owner, (now() + timedelta(minutes=15)).isoformat()))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return owner

    def run(self, case_id, as_of, key, *, judge_fn=judge, progress=None):
        plan, version = self.plan(case_id, as_of)
        owner = self._claim_run(case_id)
        scan_id = str(uuid.uuid4())
        report = {"id": scan_id, "case_id": case_id, "as_of": as_of, "plan_version": version, "question_pack": PACK_VERSION, "policy_version": POLICY_VERSION, "calls": 0, "cached_chunks": 0, "cached_requests": 0, "scope_calls": 0, "direction_calls": 0, "market_calls":0, "input_tokens": 0, "output_tokens": 0, "processed": [], "errors": [], "jobs": [], "simulation": plan["mode"] == "simulation"}
        with self.db:
            self.db.execute("INSERT INTO scans VALUES(?,?,?,'running',?)", (scan_id, case_id, as_of, dump(report)))
        try:
            pending=self.db.execute("SELECT e.* FROM events e JOIN mappings m ON e.event_id=m.event_id WHERE m.case_id=? AND m.version=? AND m.status!='completed' ORDER BY e.available,e.event_id", (case_id, version)).fetchall()
            # Establish deterministic obligations before ANY semantic failure or budget exit.
            with self.db:
                for row in pending:
                    if stamp(row['available'])>stamp(as_of):continue
                    event=json.loads(row['data'])
                    if event.get('form') in {'10-K','10-Q'}:
                        report['jobs'].append(self._job(case_id,unified.event_origin(plan,event),[event['id']],['periodic_report'],as_of=as_of))
            for row in pending:
                if stamp(row["available"]) > stamp(as_of):
                    continue
                if len(report["processed"]) >= plan["budget"]["max_events"]:
                    report["errors"].append("event_budget_exhausted")
                    break
                event = json.loads(row["data"])
                is_market=event.get('evidence_type')=='market'
                parts = [{'index':0,'start':0,'end':len(event['text']),'text':event['text']}] if is_market else chunks(event["text"])
                if len(parts) > plan["budget"]["max_chunks_per_event"]:
                    report["errors"].append("document_chunk_budget_exhausted:" + event["id"])
                    continue
                prior = []
                for prior_row in self.db.execute("SELECT data FROM jobs WHERE case_id=? AND status='completed'", (case_id,)).fetchall():
                    prior_job = json.loads(prior_row["data"])
                    result = prior_job.get("result", {})
                    if result and stamp(prior_job["as_of"]) <= stamp(event["available_at"]):
                        prior.append(result.get("summary", ""))
                results = []
                try:
                    for part in parts:
                        full_request = build_market(plan,event['observation'],event['market_signal']) if is_market else build(plan, event, part, prior[-3:])
                        calls_before = report["calls"]
                        def request_stage(request, stage):
                            pack=MARKET_VERSION if stage=='market' else PACK_VERSION
                            decision_id = digest(dump([pack, stage, request]))
                            cached = self.db.execute("SELECT data FROM decisions WHERE decision_id=?", (decision_id,)).fetchone()
                            if cached:
                                report["cached_requests"] += 1
                                return validate_response(request, json.loads(cached["data"])["response"])
                            require(report["calls"] < plan["budget"]["max_calls"], "semantic_call_budget_exhausted")
                            if not key: raise JevError("Jev is required for semantic monitoring; key missing")
                            report["calls"] += 1
                            report[stage + "_calls"] += 1
                            response = validate_response(request, judge_fn(request, key))
                            record = {"id": decision_id, "stage": stage, "pack_version": pack, "request": request, "response": response, "chunk": {k: part[k] for k in ("index", "start", "end")}, "created_at": now().isoformat()}
                            require(key not in dump(record), "Credential unexpectedly present in a record")
                            with self.db:
                                self.db.execute("INSERT OR IGNORE INTO decisions VALUES(?,?,?,?,?)", (decision_id, case_id, event["id"], part["index"], dump(record)))
                            report["input_tokens"] += response["usage"]["input_tokens"]
                            report["output_tokens"] += response["usage"]["output_tokens"]
                            return response
                        if is_market:
                            answers=request_stage(full_request,'market')['answers']
                        else:
                            scope = request_stage(scope_request(full_request), "scope")
                            second = direction_request(full_request, scope, plan.get("policy", {}).get("review_confidence", 0.8))
                            answers = dict(scope["answers"])
                            if second: answers.update(request_stage(second, "direction")["answers"])
                        results.append({"answers": answers})
                        if calls_before == report["calls"]: report["cached_chunks"] += 1
                        with self.db:
                            self.db.execute("UPDATE locks SET expires=? WHERE case_id=? AND owner=?", ((now() + timedelta(minutes=15)).isoformat(), case_id, owner))
                        if progress:
                            progress({"event": event["id"][:12], "chunk": part["index"] + 1, "total": len(parts), "calls": report["calls"]})
                    with self.db:
                        reasons = unified.market_signals(self,plan,version,event,results[0],as_of) if is_market else self._signals(plan, version, event, results,as_of)
                    if reasons:
                        with self.db:
                            extra=['verify_market_data','benchmark_volume_liquidity','search_market_explanation','hypothesis_impact','risk_and_position_review'] if is_market else None
                            jid=self._job(case_id, unified.event_origin(plan,event), [event["id"]], reasons, checks=extra, as_of=as_of)
                            report['jobs'].append(jid)
                            if is_market:
                                j=json.loads(self.db.execute('SELECT data FROM jobs WHERE job_id=?',(jid,)).fetchone()['data'])
                                j.update(market_review_required=True,market_observation=event['observation'],market_signal=event['market_signal'],review_depth='deep')
                                j.setdefault('priority','high')
                                self.db.execute('UPDATE jobs SET data=? WHERE job_id=?',(dump(j),jid))
                    with self.db:
                        self.db.execute("UPDATE mappings SET status='completed',error=NULL WHERE case_id=? AND version=? AND event_id=?", (case_id, version, event["id"]))
                    report["processed"].append({"event_id": event["id"], "chunks": len(parts), "reasons": reasons})
                except (JevError, ValueError):
                    report["errors"].append("assessment_incomplete:" + event["id"])
                    with self.db:
                        self.db.execute("UPDATE mappings SET status='failed',error='assessment_incomplete' WHERE case_id=? AND version=? AND event_id=?", (case_id, version, event["id"]))
                    # A provider failure should not fan out into more failing calls.
                    break
            self._expected_events(plan, as_of, report)
            with self.db:report['fusion']=unified.fuse(self,plan,version,as_of)
            day_job=self.db.execute('SELECT job_id FROM jobs WHERE job_id=?',(digest(case_id+':'+unified.origin(plan,as_of)),)).fetchone()
            if day_job:report['jobs'].append(day_job['job_id'])
            failed_sources = [r["source_id"] for r in self.db.execute("SELECT * FROM watermarks WHERE case_id=? AND status!='success'", (case_id,)).fetchall() if stamp(json.loads(r["data"])["as_of"]) <= stamp(as_of)]
            report["coverage_failures"] = failed_sources
            report["jobs"] = sorted(set(report["jobs"]))
            report["status"] = "partial" if report["errors"] or failed_sources else "completed"
            return report
        finally:
            report.setdefault("status", "failed")
            with self.db:
                self.db.execute("UPDATE scans SET status=?,data=? WHERE scan_id=?", (report["status"], dump(report), scan_id))
                self.db.execute("DELETE FROM locks WHERE case_id=? AND owner=?", (case_id, owner))

    def _signals(self, plan, version, event, results,as_of=None):
        reasons = set()
        cutoff = plan.get("policy", {}).get("review_confidence", 0.8)
        for i, hypothesis in enumerate(plan["hypotheses"]):
            facts, guidance, uncertain, counters = set(), set(), False, False
            excluded_directions = []
            for result in results:
                a = result["answers"]
                not_asked = {"choice": "not_evaluated", "confidence": 0.0}
                basis, relation, counter = a[f"h{i}_basis"], a.get(f"h{i}_relation", not_asked), a.get(f"h{i}_counter", not_asked)
                scope = a[f"h{i}_scope"]
                scope_ok = scope["choice"] == "matches" and scope["confidence"] >= cutoff
                substantive = scope_ok and basis["choice"] in {"reported_fact", "guidance_only"}
                if not scope_ok and relation["choice"] in {"supports", "weakens", "mixed"}:
                    excluded_directions.append({"scope": scope["choice"], "scope_confidence": scope["confidence"], "raw_relation": relation["choice"]})
                relation_ok = min(basis["confidence"], relation["confidence"]) >= cutoff
                inconsistent = basis["choice"] in {"not_addressed", "risk_only"} and relation["choice"] in {"supports", "weakens", "mixed"} and relation_ok
                if inconsistent:
                    reasons.add("inconsistent_judgment:" + hypothesis["id"])
                    uncertain = True
                if substantive and relation_ok:
                    (facts if basis["choice"] == "reported_fact" else guidance).add(relation["choice"])
                if basis["choice"] == "unclear" or substantive and (not relation_ok or relation["choice"] == "unknown"):
                    uncertain = True
                if scope["choice"] == "unclear" or scope["confidence"] < cutoff and basis["choice"] in {"reported_fact", "guidance_only", "unclear"}:
                    uncertain = True
                if scope_ok and counter["choice"] == "occurred" and counter["confidence"] >= cutoff:
                    # Counter wording asks about realized/binding change, independently of basis.
                    counters = True
            signal = {"channel":"document","hypothesis_signature":unified.signature(hypothesis),"observed_relations": sorted(facts), "guidance_relations": sorted(guidance), "uncertain": uncertain, "counter_candidate": counters, "excluded_out_of_scope_directions": excluded_directions, "family": event["family"], "origin_id": event["origin_id"], "available_at": event["available_at"], "interpretation": "candidate_not_formal_belief"}
            signal['evaluated_as_of']=as_of or event['available_at']
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO signals VALUES(?,?,?,?,?,?)", (plan["id"], version, event["id"], hypothesis["id"], event.get("period"), dump(signal)))
            if counters:
                reasons.add("explicit_counter_candidate:" + hypothesis["id"])
            if facts & {"weakens", "mixed"} or guidance & {"weakens", "mixed"}:
                reasons.add("adverse_or_mixed_evidence:" + hypothesis["id"])
            if facts & {"supports"} and plan.get("policy", {}).get("review_positive_evidence", False):
                reasons.add("positive_evidence:" + hypothesis["id"])
            if uncertain:
                reasons.add("needs_context:" + hypothesis["id"])
            # Count native reporting periods, never chunk count, rereads, or story count.
            periods = set()
            import re
            def period_kind(value):
                if not isinstance(value, str): return None
                if re.fullmatch(r"FY\d{4}-Q[1-4]", value): return "quarter"
                if re.fullmatch(r"FY\d{4}", value): return "year"
                return None
            current_kind = period_kind(event.get("period"))
            for r in self.db.execute("SELECT period,data FROM signals WHERE case_id=? AND version=? AND hypothesis_id=?", (plan["id"], version, hypothesis["id"])).fetchall():
                s = json.loads(r["data"])
                if current_kind and period_kind(r["period"]) == current_kind and stamp(s["available_at"]) <= stamp(event["available_at"]) and set(s["observed_relations"]) & {"weakens", "mixed"}:
                    periods.add(r["period"])
            if len(periods) >= 2:
                reasons.add("multi_period_weakness:" + hypothesis["id"])
        for result in results:
            a = result["answers"]["outside_change"]
            if a["choice"] == "new_material_candidate" and a["confidence"] >= cutoff:
                reasons.add("unmapped_material_candidate")
        return sorted(reasons)

    def _expected_events(self, plan, as_of, report):
        for expected in plan.get("expected_events", []):
            if stamp(expected["due_at"]) > stamp(as_of):
                continue
            candidates = self.db.execute("SELECT e.available FROM events e JOIN mappings m ON e.event_id=m.event_id WHERE m.case_id=? AND e.origin_id=?", (plan["id"], expected["origin_id"])).fetchall()
            observed = any(stamp(row["available"]) <= stamp(as_of) for row in candidates)
            if not observed:
                with self.db:
                    report["jobs"].append(self._job(plan["id"], "due:" + expected["id"], [], ["expected_evidence_not_observed"], ["check_source_health", "confirm_release_or_delay"], as_of))

    def evaluate_actions(self, case_id, as_of, observation):
        plan, version = self.plan(case_id, as_of)
        require(stamp(observation["as_of"]) <= stamp(as_of), "Future observation")
        observation_id=digest(dump([case_id,observation]))
        cached=self.db.execute('SELECT as_of,data FROM observations WHERE observation_id=?',(observation_id,)).fetchone()
        if cached and json.loads(cached['data']).get('plan_version')==version:return json.loads(cached['data'])['action_results']
        if plan["mode"] == "live":
            require(observation.get("source_url") and observation.get("provider") and observation.get("currency") and observation.get("market_session"), "Live market observation needs provenance and session")
        results = []
        with self.db:
            for row in self.db.execute("SELECT * FROM actions WHERE case_id=?", (case_id,)).fetchall():
                action = json.loads(row["data"])
                require(not action.get("last_evaluated_at") or stamp(as_of) >= stamp(action["last_evaluated_at"]), "Action observations must advance chronologically")
                result = evaluate_contract(action, observation, stamp(as_of))
                action.update(result.get("next_state", {}))
                action["last_evaluated_at"] = as_of
                self.db.execute("UPDATE actions SET data=? WHERE case_id=? AND action_id=?", (dump(action), case_id, row["action_id"]))
                if result.get("triggered") is True:
                    origin = unified.origin(plan,observation['as_of'])
                    job_id = self._job(case_id, origin, [], ["action_condition_met:" + action["id"]], ["thesis_freshness", "market_context", "payoff", "counterevidence"], as_of)
                    job_row = self.db.execute("SELECT data FROM jobs WHERE job_id=?", (job_id,)).fetchone()
                    job = json.loads(job_row["data"])
                    job["market_observation"] = observation
                    last_assessments = self.db.execute("SELECT hypothesis_id,as_of FROM assessments WHERE case_id=?", (case_id,)).fetchall()
                    relevant_ids = {h["id"] for h in plan["hypotheses"] if h["status"] == "core"} or {h["id"] for h in plan["hypotheses"]}
                    fresh_ids = {r["hypothesis_id"] for r in last_assessments if 0 <= (stamp(as_of) - stamp(r["as_of"])).total_seconds() <= plan.get("policy", {}).get("thesis_max_age_days", 45) * 86400}
                    fresh = bool(relevant_ids) and relevant_ids <= fresh_ids
                    if not fresh:
                        job["blockers"] = ["thesis_freshness"]
                    current=self.db.execute('SELECT status FROM jobs WHERE job_id=?',(job_id,)).fetchone()['status']
                    target=current if job.get('market_review_required') or current in {'running','completed'} else 'qualified' if fresh else 'blocked'
                    self.db.execute("UPDATE jobs SET status=?,data=? WHERE job_id=?", (target, dump(job), job_id))
                    self._alert(case_id, origin, {"kind": "action_condition", "as_of": as_of, "title": "关注条件命中", "summary": "价格关注条件已命中；论点尚需刷新，暂不能给出行动判断。" if not fresh else "价格关注条件已命中，进入论点与市场语境复核，不自动执行交易。", "job_id": job_id, "observation": observation})
                results.append({"action_id": action["id"], **result})
            history=[]
            for record in self.db.execute('SELECT as_of,data FROM observations WHERE case_id=? ORDER BY as_of',(case_id,)).fetchall():
                old=json.loads(record['data'])['observation']
                if stamp(old['as_of']) < stamp(observation['as_of']):history.append(old)
            signal=classify_market(observation,history,plan.get('market_policy'),as_of)
            market_event_id=unified.enqueue_market(self,plan,version,observation,signal)
            market_trigger=signal['level'] in {'review','urgent'}
            if market_trigger:
                origin=unified.origin(plan,observation['as_of'])
                existing=self.db.execute('SELECT status,data FROM jobs WHERE job_id=?',(digest(case_id+':'+origin),)).fetchone()
                checks=['verify_market_data','benchmark_volume_liquidity','search_market_explanation','hypothesis_impact','risk_and_position_review']
                job_id=self._job(case_id,origin,[market_event_id] if market_event_id else [],['market:'+r for r in signal['reasons']],checks,as_of)
                job=json.loads(self.db.execute('SELECT data FROM jobs WHERE job_id=?',(job_id,)).fetchone()['data'])
                prior_priority=job.get('priority')
                job.update(market_observation=observation,market_signal=signal,market_review_required=True,review_depth='deep',priority='urgent' if signal['level']=='urgent' or prior_priority=='urgent' else 'high')
                # Stale thesis and missing news become research tasks; neither prevents starting.
                job['blockers']=[]
                current=self.db.execute('SELECT status FROM jobs WHERE job_id=?',(job_id,)).fetchone()['status']
                if current not in {'completed','running'}:
                    self.db.execute("UPDATE jobs SET status='qualified',data=? WHERE job_id=?",(dump(job),job_id))
                alert={'kind':'market_risk','as_of':as_of,'urgency':'immediate' if signal['level']=='urgent' else 'digest','title':'市场异常：投资判断需要重新评估' if signal['level']=='urgent' else '行情变化需要调查','summary':'即使没有新闻解释，也需核验行情、对比行业与成交、查找遗漏信息并复核原投资判断。','job_id':job_id,'observation':observation,'market_signal':signal,'investment_status':'needs_urgent_reassessment' if signal['level']=='urgent' else 'under_market_review','user_action':{'needed':signal['level']=='urgent','instruction':'立即查看持仓与风险敞口，确认行情及账户约束；不等待新闻才介入。系统未下单。' if signal['level']=='urgent' else '关注这次行情变化；系统进入调查，随后给出是否调整判断的依据。'}}
                alert_id=digest(case_id+':'+origin)
                old_alert=self.db.execute('SELECT status,data FROM outbox WHERE alert_id=?',(alert_id,)).fetchone()
                keep_urgent=old_alert and json.loads(old_alert['data']).get('urgency')=='immediate' and signal['level']!='urgent'
                if keep_urgent:pass
                elif not old_alert or old_alert['status']!='sent':
                    self.db.execute("INSERT OR REPLACE INTO outbox VALUES(?,?,'pending',?)",(alert_id,case_id,dump({**alert,'id':alert_id})))
                elif signal['level']=='urgent':self._alert(case_id,origin+':urgent',alert)
            if signal['status'] not in {'not_applicable','disabled'}:results.append({'action_id':'market_evidence','status':signal['status'],'triggered':market_trigger,'market_signal':signal,'event_id':market_event_id})
            observation_id = digest(dump([case_id, observation]))
            self.db.execute("INSERT OR REPLACE INTO observations VALUES(?,?,?,?)", (observation_id, case_id, as_of, dump({"observation": observation, "action_results": results,"plan_version":version})))
        return results

    def cycle(self,case_id,as_of,key,*,documents=(),market_observations=(),source_results=(),judge_fn=judge,progress=None):
        """One cycle receives both channels and emits one joint state/review view."""
        event_ids=[self.ingest(case_id,event,as_of=as_of) for event in documents]
        market_results=[self.evaluate_actions(case_id,as_of,observation) for observation in market_observations]
        for result in source_results:self.source_result(case_id,as_of=as_of,**result)
        report=self.run(case_id,as_of,key,judge_fn=judge_fn,progress=progress)
        return {'source_events':event_ids,'market_evaluations':market_results,'scan':report,'state':self.view(case_id,as_of)}

    def claim_job(self, job_id):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            require(row is not None and row["status"] != "completed", "No unfinished job")
            data = json.loads(row["data"])
            require(row["status"] != "running" or not row["lease_until"] or stamp(row["lease_until"]) <= now(), "Job lease is still owned")
            require(row["status"] != "blocked", "Resolve the job's blockers first")
            require(not data.get("next_retry_at") or stamp(data["next_retry_at"]) <= now(), "Retry is not yet due")
            data["attempts"] += 1
            data["lease_token"] = str(uuid.uuid4())
            data["claimed_at"] = now().isoformat()
            self.db.execute("UPDATE jobs SET status='running',lease_until=?,data=? WHERE job_id=?", ((now() + timedelta(minutes=30)).isoformat(), dump(data), job_id))
            self.db.commit()
            return data
        except Exception:
            self.db.rollback()
            raise

    def defer_job(self, job_id, token, *, status, reason, retry_at=None):
        require(status in {"blocked", "failed"}, "Invalid deferral")
        row = self.db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        require(row is not None and row["status"] == "running", "Job must be running")
        data = json.loads(row["data"])
        require(data.get("lease_token") == token and stamp(row["lease_until"]) > now(), "Stale job lease")
        require(reason, "Recovery reason required")
        if status == "failed":
            require(retry_at and stamp(retry_at) > now(), "Future retry time required")
        data.update(blockers=[reason] if status == "blocked" else [], last_error=reason, next_retry_at=retry_at)
        with self.db:
            self.db.execute("UPDATE jobs SET status=?,lease_until=NULL,data=? WHERE job_id=?", (status, dump(data), job_id))

    def resume_job(self, job_id, resolved, as_of=None):
        row = self.db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        require(row is not None and row["status"] == "blocked", "Job is not blocked")
        data = json.loads(row["data"])
        require(set(data.get("blockers", [])) <= set(resolved), "Blockers not resolved")
        if as_of:
            require(stamp(as_of)>=stamp(data['as_of']),'Resume cutoff cannot move backwards')
            data['as_of']=as_of
        data["blockers"] = []
        with self.db:
            self.db.execute("UPDATE jobs SET status='qualified',data=? WHERE job_id=?", (dump(data), job_id))

    def complete_job(self, job_id, result):
        row = self.db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        require(row is not None and row["status"] == "running", "Claim the review before completing it")
        job = json.loads(row["data"])
        require(result.get("lease_token") == job.get("lease_token") and stamp(row["lease_until"]) > now(), "Stale review result")
        require(set(job["required_checks"]) <= set(result.get("completed_checks", [])), "Required review checks missing")
        if job.get('market_review_required'):
            require(result.get('review_depth')=='deep','Material market evidence cannot be closed as a limited review')
            require(result.get('market_investigation') and result['market_investigation'].get('evidence_refs'),'Market review requires recorded investigation evidence; missing news alone cannot close it')
            for ref in result['market_investigation']['evidence_refs']:
                if ref.get('event_id'):
                    ev=self.db.execute('SELECT e.available FROM events e JOIN mappings m ON e.event_id=m.event_id WHERE e.event_id=? AND m.case_id=?',(ref['event_id'],job['case_id'])).fetchone()
                    require(ev is not None and stamp(ev['available'])<=stamp(job['as_of']),'Market investigation cites unavailable evidence')
                else:
                    obs=self.db.execute('SELECT as_of FROM observations WHERE observation_id=? AND case_id=?',(ref.get('observation_id'),job['case_id'])).fetchone()
                    require(obs is not None and stamp(obs['as_of'])<=stamp(job['as_of']),'Market investigation cites unavailable observation')
            require(result.get('user_action',{}).get('instruction'),'Market review must state the investor-facing action or unresolved risk')
            require(any(f.get('basis') in {'fact','inference'} for f in result.get('findings',[])),'An entirely unknown market review remains unresolved; defer it instead of completing')
        require(result.get("summary") and result.get("findings"), "Review needs findings and a reader-facing summary")
        plan, _ = self.plan(job["case_id"], job["as_of"])
        hids = {h["id"] for h in plan["hypotheses"]}
        for finding in result["findings"]:
            require(finding.get("conclusion") and finding.get("basis") in {"fact", "inference", "unknown"}, "Finding needs a conclusion and evidence type")
            references = finding.get("evidence", [])
            require(references or finding["basis"] == "unknown", "Substantive conclusions need evidence")
            for ref in references:
                require(ref["event_id"] in job["event_ids"], "Review cites an event outside this job")
                ev = self.db.execute("SELECT data FROM events WHERE event_id=?", (ref["event_id"],)).fetchone()
                require(ev is not None and isinstance(ref.get("quote"), str) and len(ref["quote"]) >= 12 and ref["quote"] in json.loads(ev["data"])["text"], "Evidence quote not present in source")
            if finding.get("hypothesis_id"):
                require(finding["hypothesis_id"] in hids, "Unknown hypothesis in review")
                require(finding.get("assessment") in {"supported", "mixed", "challenged", "falsified", "unknown"}, "Invalid evidence assessment")
        require(result.get("urgency") in {"immediate", "digest", "none"}, "Invalid review notification urgency")
        job["result"] = result
        job["completed_at"] = now().isoformat()
        with self.db:
            for finding in result["findings"]:
                if finding.get("hypothesis_id"):
                    h=next(h for h in plan['hypotheses'] if h['id']==finding['hypothesis_id'])
                    self.db.execute("INSERT OR REPLACE INTO assessments VALUES(?,?,?,?)", (job["case_id"], finding["hypothesis_id"], job["as_of"], dump({**finding, "job_id": job_id,"hypothesis_signature":unified.signature(h)})))
            self.db.execute("UPDATE jobs SET status='completed',lease_until=NULL,data=? WHERE job_id=?", (dump(job), job_id))
            if result["urgency"] != "none":
                self._alert(job["case_id"], "review:" + job_id + ":" + digest(dump(job["event_ids"])), {"kind": "review", "as_of": job["as_of"], "urgency": result["urgency"], "title": result.get("title", "投资判断复核"), "summary": result["summary"], "job_id": job_id, "next_check": result.get("next_check"), "simulation": plan["mode"] == "simulation"})
        return job

    def ack_alert(self, alert_id, receipt):
        require(isinstance(receipt, str) and receipt.strip(), "Actual delivery receipt required")
        row = self.db.execute("SELECT * FROM outbox WHERE alert_id=?", (alert_id,)).fetchone()
        require(row is not None, "Unknown alert")
        data = json.loads(row["data"])
        data["delivery_receipt"] = receipt
        with self.db:
            self.db.execute("UPDATE outbox SET status='sent',data=? WHERE alert_id=?", (dump(data), alert_id))

    def view(self, case_id, as_of=None):
        plan, version = self.plan(case_id, as_of)
        output = {"case_id": case_id, "plan_version": version, "mode": plan["mode"], "hypotheses": plan["hypotheses"]}
        for table in ("jobs", "outbox", "watermarks", "scans", "assessments","fusions"):
            records = []
            for row in self.db.execute(f"SELECT * FROM {table} WHERE case_id=?", (case_id,)).fetchall():
                data = json.loads(row["data"])
                effective = row["as_of"] if "as_of" in row.keys() else data.get("as_of")
                if as_of and effective and stamp(effective) > stamp(as_of):
                    continue
                record = {"data": data}
                if "status" in row.keys():
                    record["status"] = row["status"]
                records.append(record)
            output[table] = records
        return output

    def export(self):
        tables = ("plans", "events", "mappings", "decisions", "signals", "jobs", "outbox", "watermarks", "scans", "actions", "assessments", "observations","fusions")
        return {"schema": "ptm-3.0", "exported_at": now().isoformat(), "tables": {table: [dict(r) for r in self.db.execute(f"SELECT * FROM {table}").fetchall()] for table in tables}}

    def restore(self, snapshot):
        require(snapshot.get("schema") == "ptm-3.0", "Unsupported snapshot")
        require(not self.db.execute("SELECT 1 FROM plans LIMIT 1").fetchone(), "Restore only into an empty workspace; never overwrite live state")
        allowed = set(self.export()["tables"])
        require(set(snapshot["tables"]) == allowed, "Snapshot table set mismatch")
        with self.db:
            for table, rows in snapshot["tables"].items():
                columns = [r[1] for r in self.db.execute(f"PRAGMA table_info({table})")]
                for row in rows:
                    require(set(row) == set(columns), "Snapshot columns mismatch")
                    self.db.execute(f"INSERT INTO {table} VALUES({','.join('?' for _ in columns)})", [row[c] for c in columns])
