import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from engine import Engine, validate_plan
from jev_client import JevError, MODEL
from source_io import chunks, html_text
from evaluate_predicate import evaluate
from forensic_risk import evaluate_financials
from day_view import daily_view

ASOF = "2025-02-26T23:00:00+00:00"


def sample_plan():
    return {"id": "CASE", "mode": "simulation", "effective_at": "2025-01-01T00:00:00+00:00", "hypotheses": [{"id": "H1", "claim": "Data center demand is growing", "counter_condition": "A realized decrease in data center demand", "status": "draft", "origin": "simulation"}], "baseline": [], "sources": [{"id": "sec", "family": "issuer:1045810", "kind": "primary", "url_prefix": "https://www.sec.gov/Archives/edgar/data/1045810/", "cadence": "manual"}], "budget": {"max_calls": 100, "max_events": 20, "max_chunks_per_event": 120}, "policy": {"review_confidence": 0.8, "review_positive_evidence": True}, "expected_events": [], "actions": []}


def event(text="The company reports unchanged operating conditions. No special event occurred.", origin="filing-1", date=ASOF, period="FY2025"):
    return {"source_id": "sec", "origin_id": origin, "source_url": "https://www.sec.gov/Archives/edgar/data/1045810/test.htm", "available_at": date, "text": text, "period": period}


def answer(payload, key, *, basis="not_addressed", relation="no_evidence", counter="absent", kind="background_risk", outside="none", scope="matches"):
    answers = {}
    for qid, q in payload["questions"].items():
        choice = scope if qid.endswith("_scope") else basis if qid.endswith("_basis") else relation if qid.endswith("_relation") else counter if qid.endswith("_counter") else kind if qid == "document_kind" else outside
        answers[qid] = {"type": "choice", "choice": choice, "confidence": 1.0, "probabilities": {option: float(option == choice) for option in q["criteria"]}}
    return {"model": MODEL, "answers": answers, "usage": {"input_tokens": 100, "output_tokens": 10}}


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = Engine(self.tmp.name)
        self.plan = sample_plan()
        self.engine.add_plan(self.plan)

    def tearDown(self):
        self.engine.close()
        self.tmp.cleanup()

    def ingest(self, data=None):
        return self.engine.ingest("CASE", data or event(), as_of=ASOF)

    def test_future_baseline_rejected(self):
        self.plan["baseline"] = [{"summary": "future", "source_url": "https://example.com", "available_at": ASOF}]
        with self.assertRaises(ValueError): validate_plan(self.plan)

    def test_unconfirmed_live_core_rejected(self):
        self.plan["mode"] = "live"
        self.plan["hypotheses"][0].update(origin="agent_inferred", status="core")
        with self.assertRaises(ValueError): validate_plan(self.plan)

    def test_future_evidence_rejected(self):
        with self.assertRaises(ValueError): self.ingest(event(date="2025-04-15T20:00:00+00:00"))

    def test_out_of_scope_source_rejected(self):
        data = event(); data["source_url"] = "https://evil.example/"
        with self.assertRaises(ValueError): self.ingest(data)

    def test_missing_source_text_rejected(self):
        with self.assertRaises(ValueError): self.ingest(event(text=""))

    def test_repeated_event_has_zero_calls_and_no_duplicate_jobs(self):
        ident = self.ingest()
        first = self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="reported_fact",relation="supports"))
        self.assertEqual(ident, self.ingest())
        second = self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda *a: self.fail("duplicate model call"))
        self.assertEqual(first["calls"], 2)
        self.assertEqual(second["calls"], 0)
        self.assertEqual(len(self.engine.view("CASE")["jobs"]), 1)

    def test_hypothetical_risk_is_not_a_realized_counter(self):
        self.ingest()
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="risk_only",counter="possible_only"))
        self.assertEqual(result["jobs"], [])

    def test_unrelated_evidence_never_receives_a_direction_question(self):
        self.ingest()
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="not_addressed",relation="supports"))
        self.assertEqual(self.engine.view('CASE')['jobs'],[])
        self.assertEqual(result['direction_calls'],0)

    def test_out_of_scope_negative_does_not_change_observation_direction(self):
        self.ingest()
        result=self.engine.run('CASE',ASOF,'test-secret',judge_fn=lambda p,k: answer(p,k,basis='reported_fact',relation='weakens',scope='different_scope'))
        signal=json.loads(self.engine.db.execute('SELECT data FROM signals').fetchone()[0])
        self.assertEqual(signal['observed_relations'],[])
        self.assertEqual(result['direction_calls'],0)
        raw=json.loads(self.engine.db.execute('SELECT data FROM decisions').fetchone()[0])
        self.assertNotIn('h0_relation',raw['response']['answers'])

    def test_uncertain_scope_rejection_does_not_silently_drop_reported_facts(self):
        self.ingest()
        def uncertain_scope(p,k):
            result=answer(p,k,basis='reported_fact',relation='supports',scope='different_scope')
            result['answers']['h0_scope']['confidence']=0.35
            return result
        self.engine.run('CASE',ASOF,'test-secret',judge_fn=uncertain_scope)
        job=self.engine.view('CASE')['jobs'][0]['data']
        self.assertIn('needs_context:H1',job['reasons'])

    def test_calendar_notice_is_not_a_business_change(self):
        self.ingest()
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,kind="calendar"))
        self.assertEqual(result["jobs"], [])

    def test_model_labels_cannot_create_official_hard_trigger(self):
        data = event(); data["trigger_type"] = "official_material_event"; data["trusted"] = True
        self.ingest(data)
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=answer)
        self.assertEqual(result["jobs"], [])

    def test_real_periodic_report_review_survives_jev_failure(self):
        ident = self.ingest(event(text="UNITED STATES SECURITIES AND EXCHANGE COMMISSION FORM 10-K Annual report."))
        result = self.engine.run("CASE", ASOF, "", judge_fn=lambda *a: self.fail("No key must not send"))
        self.assertEqual(result["status"], "partial")
        self.assertEqual(len(self.engine.view("CASE")["jobs"]), 1)
        self.assertEqual(self.engine.db.execute("SELECT count(*) FROM events").fetchone()[0], 1)

    def test_successful_watermark_requires_persisted_event(self):
        with self.assertRaises(ValueError): self.engine.source_result("CASE", "sec", ASOF, status="success", cursor=ASOF, event_ids=["missing"])

    def test_source_failure_preserves_watermark_and_deduplicates_alert(self):
        ident = self.ingest()
        self.engine.source_result("CASE", "sec", ASOF, status="success", cursor=ASOF, event_ids=[ident])
        later = "2025-02-27T23:00:00+00:00"
        for _ in range(2): self.engine.source_result("CASE", "sec", later, status="failed", error="fixture_timeout")
        row = self.engine.db.execute("SELECT * FROM watermarks").fetchone()
        self.assertEqual(row["cursor"], ASOF)
        self.assertEqual(len(self.engine.view("CASE")["outbox"]), 1)

    def test_cross_period_accumulation_not_chunk_count(self):
        self.ingest(event(text=("Data center demand declined. " * 400), period="FY2025-Q3"))
        self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="reported_fact",relation="weakens"))
        job = self.engine.view("CASE")["jobs"][0]["data"]
        self.assertNotIn("multi_period_weakness:H1", job["reasons"])
        self.ingest(event(origin="filing-2", period="FY2025-Q4"))
        self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="reported_fact",relation="weakens"))
        reasons = [reason for j in self.engine.view("CASE")["jobs"] for reason in j["data"]["reasons"]]
        self.assertIn("multi_period_weakness:H1", reasons)

    def test_partial_document_resumes_cached_chunks(self):
        self.ingest(event(text="Long reported operating data. " * 650))
        calls = []
        def fail_second(p,k):
            calls.append(1)
            if len(calls) == 2: raise JevError("simulated")
            return answer(p,k)
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=fail_second)
        self.assertEqual(result["status"], "partial")
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=answer)
        self.assertEqual(result["cached_chunks"], 1)
        self.assertEqual(result["status"], "completed")

    def test_annual_and_its_quarter_are_not_two_independent_periods(self):
        self.ingest(event(period="FY2026"))
        self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="reported_fact",relation="weakens"))
        self.ingest(event(origin="quarter",period="FY2026-Q4"))
        self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="reported_fact",relation="weakens"))
        reasons = [reason for j in self.engine.view("CASE")["jobs"] for reason in j["data"]["reasons"]]
        self.assertNotIn("multi_period_weakness:H1", reasons)

    def test_plan_method_revision_preserves_action_state(self):
        self.plan['actions'] = [{'id':'A1','predicate':{'type':'metric','metric':'price','operator':'lte','value':180,'unit':'USD','max_age_seconds':86400},'trigger_semantics':'enter','status':'armed','rearm_rule':'rearm_after_exit'}]
        self.engine.add_plan(self.plan)
        for date, price in [('2025-02-24T20:00:00+00:00',190),('2025-02-25T20:00:00+00:00',170)]:
            self.engine.evaluate_actions('CASE',date,{'as_of':date,'values':{'price':{'value':price,'unit':'USD'}}})
        self.plan['monitoring_methods']=[{'observable':'clarified text'}]
        self.engine.add_plan(self.plan)
        results=self.engine.evaluate_actions('CASE',ASOF,{'as_of':ASOF,'values':{'price':{'value':175,'unit':'USD'}}})
        self.assertFalse(results[0]['triggered'])
        jobs=self.engine.view('CASE')['jobs']
        self.assertEqual(len(jobs),1)
        self.assertEqual(jobs[0]['status'],'blocked')

    def test_future_filing_does_not_satisfy_an_earlier_due_window(self):
        self.plan['expected_events']=[{'id':'due','origin_id':'future','due_at':ASOF}]
        self.engine.add_plan(self.plan)
        self.engine.ingest('CASE',event(origin='future',date='2025-03-01T00:00:00+00:00'),as_of='2025-03-01T00:00:00+00:00')
        result=self.engine.run('CASE',ASOF,'test-secret',judge_fn=answer)
        self.assertEqual(result['calls'],0)
        self.assertEqual(len(result['jobs']),1)

    def test_review_lease_and_evidence_guard(self):
        ident = self.ingest()
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,basis="reported_fact",relation="weakens"))
        job = self.engine.claim_job(result["jobs"][0])
        with self.assertRaises(ValueError): self.engine.claim_job(job["id"])
        data = {"lease_token": job["lease_token"], "completed_checks": job["required_checks"], "summary": "Review summary", "urgency": "digest", "findings": [{"basis": "fact", "conclusion": "A finding", "hypothesis_id": "H1", "assessment": "mixed", "evidence": [{"event_id": ident, "quote": "made up citation that is not in source"}]}]}
        with self.assertRaises(ValueError): self.engine.complete_job(job["id"], data)
        data["findings"][0]["evidence"][0]["quote"] = "The company reports unchanged operating conditions."
        self.engine.complete_job(job["id"], data)
        self.assertEqual(len(self.engine.view("CASE")["outbox"]), 1)
        self.assertEqual(self.engine.plan("CASE")[0]["hypotheses"][0]["claim"], self.plan["hypotheses"][0]["claim"])
        with self.assertRaises(ValueError): self.engine.complete_job(job["id"], data)

    def test_stale_worker_cannot_complete(self):
        self.ingest()
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=lambda p,k: answer(p,k,outside="new_material_candidate"))
        job = self.engine.claim_job(result["jobs"][0])
        with self.engine.db: self.engine.db.execute("UPDATE jobs SET lease_until='2000-01-01T00:00:00+00:00'")
        new = self.engine.claim_job(job["id"])
        self.assertNotEqual(new["lease_token"], job["lease_token"])
        with self.assertRaises(ValueError): self.engine.complete_job(job["id"], {"lease_token": job["lease_token"]})

    def test_due_event_has_a_review_without_news(self):
        self.plan["expected_events"] = [{"id": "earnings", "origin_id": "never_arrived", "due_at": ASOF}]
        self.engine.add_plan(self.plan)
        result = self.engine.run("CASE", ASOF, "test-secret", judge_fn=answer)
        self.assertEqual(result["calls"], 0)
        self.assertEqual(len(result["jobs"]), 1)

    def test_simulation_state_not_silently_imported_over_live(self):
        snapshot = self.engine.export()
        with self.assertRaises(ValueError): self.engine.restore(snapshot)
        with tempfile.TemporaryDirectory() as folder:
            second = Engine(folder)
            second.restore(snapshot)
            self.assertEqual(second.plan("CASE"), self.engine.plan("CASE"))
            second.close()

    def test_all_characters_covered_by_chunks(self):
        text = ("para one\n" * 1000) + "TAIL-SENTINEL"
        parts = chunks(text, 1000, 100)
        covered = set()
        for p in parts: covered.update(range(p["start"], p["end"]))
        self.assertEqual(len(covered), len(text))
        self.assertTrue(parts[-1]["text"].endswith("TAIL-SENTINEL"))

    def test_hidden_xbrl_removed_but_visible_amount_kept(self):
        text = html_text(b'<html><ix:header><ix:hidden>999999</ix:hidden></ix:header><div>Revenue <span>130,497</span></div></html>')
        self.assertNotIn("999999", text)
        self.assertIn("130,497", text)

    def test_nan_does_not_trigger_numeric_action(self):
        result = evaluate({"type": "metric", "metric": "price", "operator": "lte", "value": 10}, {"values": {"price": {"value": float("nan")}}}, datetime.now(timezone.utc))
        self.assertEqual(result["status"], "unknown")

    def test_empty_financials_are_unknown(self):
        self.assertEqual(evaluate_financials({})["status"], "unknown")

    def test_daily_view_keeps_ordinary_price_without_calling_it_jev(self):
        self.engine.evaluate_actions('CASE',ASOF,{'as_of':ASOF,'values':{'close':{'value':190,'unit':'USD'}}})
        report=daily_view(self.engine,'CASE','2025-02-26')
        self.assertEqual(len(report['inputs']['observations']),1)
        self.assertFalse(report['jev']['called'])
        self.assertFalse(any(h['status_changed'] for h in report['hypothesis_changes']))

    def test_daily_view_does_not_show_tomorrows_assessment(self):
        with self.engine.db:self.engine.db.execute('INSERT INTO assessments VALUES(?,?,?,?)',('CASE','H1','2025-02-27T12:00:00+00:00',json.dumps({'assessment':'supported','job_id':'future'})))
        report=daily_view(self.engine,'CASE','2025-02-26')
        self.assertEqual(report['hypothesis_changes'][0]['after'],'unknown')

    def test_one_fresh_hypothesis_is_not_whole_thesis_fresh(self):
        self.plan['hypotheses'].append({**self.plan['hypotheses'][0],'id':'H2'})
        self.plan['actions']=[{'id':'price','predicate':{'type':'metric','metric':'price','operator':'lte','value':180,'unit':'USD','max_age_seconds':86400},'trigger_semantics':'level','status':'armed'}]
        self.engine.add_plan(self.plan)
        with self.engine.db:self.engine.db.execute('INSERT INTO assessments VALUES(?,?,?,?)',('CASE','H1',ASOF,json.dumps({'assessment':'supported','job_id':'one'})))
        self.engine.evaluate_actions('CASE',ASOF,{'as_of':ASOF,'values':{'price':{'value':170,'unit':'USD'}}})
        self.assertEqual(self.engine.view('CASE')['jobs'][0]['status'],'blocked')

    def test_financial_scope_mismatch_is_unknown(self):
        base = {"currency": "USD", "accounting_scope": "consolidated", "accounting_standard": "US-GAAP", "period_months": 12, "metrics": {"revenue": 10, "net_income": 2, "operating_cash_flow": 2}}
        prior = copy.deepcopy(base); prior["period_months"] = 3
        self.assertEqual(evaluate_financials({"current": base, "prior": prior})["status"], "unknown")


if __name__ == "__main__": unittest.main()
