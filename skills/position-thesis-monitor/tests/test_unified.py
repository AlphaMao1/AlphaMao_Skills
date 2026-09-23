import copy,json,tempfile,unittest,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from engine import Engine
from market_signal import classify
from test_engine import sample_plan,event,answer,ASOF

def obs(price=100,ret=0,date=ASOF,benchmark=None):
    values={'close':{'value':price,'unit':'USD'},'daily_return':{'value':ret,'unit':'ratio'},'volume':{'value':1000,'unit':'shares'}}
    if benchmark is not None:values['benchmark_return']={'value':benchmark,'unit':'ratio'}
    return {'as_of':date,'currency':'USD','adjustment':'raw','provider':'fixture','source_url':'https://example.com/prices','values':values}

def mock_market(payload,key,effect='not_linked',move='ordinary'):
    if 'trend' not in payload['questions']:return answer(payload,key,basis='reported_fact',relation='supports')
    picks={'trend':'unknown','move_type':move,'market_scope':'unknown','next_research':'record_only'}
    ans={}
    for qid,q in payload['questions'].items():
        selected=effect if qid.endswith('_market_effect') else picks[qid]
        ans[qid]={'type':'choice','choice':selected,'confidence':1.0,'probabilities':{k:float(k==selected) for k in q['criteria']}}
    return {'model':'jev-1.13.0','answers':ans,'usage':{'input_tokens':100,'output_tokens':10}}

class UnifiedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.e=Engine(self.tmp.name);self.plan=sample_plan();self.plan['policy']['review_positive_evidence']=False;self.e.add_plan(self.plan)
    def tearDown(self):self.e.close();self.tmp.cleanup()
    def test_normal_market_still_calls_jev_and_can_end(self):
        r=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[obs()],judge_fn=mock_market)
        self.assertEqual(r['scan']['market_calls'],1);self.assertEqual(r['state']['jobs'],[])
    def test_no_news_twenty_percent_loss_cannot_be_silenced(self):
        r=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[obs(80,-.2)],judge_fn=mock_market)
        self.assertEqual(r['scan']['market_calls'],1)
        job=r['state']['jobs'][0];self.assertEqual(job['status'],'qualified');self.assertEqual(job['data']['priority'],'urgent')
        self.assertTrue(r['state']['outbox'][0]['data']['user_action']['needed'])
    def test_missing_key_keeps_urgent_review(self):
        r=self.e.cycle('CASE',ASOF,'',market_observations=[obs(80,-.2)],judge_fn=mock_market)
        self.assertEqual(r['scan']['status'],'partial');self.assertEqual(r['state']['jobs'][0]['data']['priority'],'urgent')
    def test_market_failure_cannot_prevent_later_annual_obligation(self):
        r=self.e.cycle('CASE',ASOF,'',documents=[event(text='FORM 10-K Annual report.')],market_observations=[obs(100,0,date='2025-02-26T16:00:00+00:00')])
        self.assertEqual(r['scan']['status'],'partial')
        self.assertTrue(any('periodic_report' in job['data']['reasons'] for job in r['state']['jobs']))
    def test_both_channels_use_same_daily_job(self):
        r=self.e.cycle('CASE',ASOF,'test-secret',documents=[event(text='FORM 10-K Reported data center revenue grew sharply.')],market_observations=[obs(80,-.2)],judge_fn=lambda p,k:mock_market(p,k,'indirect_pressure','shock'))
        self.assertEqual(len(r['state']['jobs']),1)
        self.assertEqual(len(r['state']['jobs'][0]['data']['event_ids']),2)
        self.assertEqual(r['scan']['fusion']['hypotheses'][0]['state'],'conflict')
    def test_price_before_document_is_not_its_reaction(self):
        market=obs(80,-.2,date='2025-02-26T16:00:00+00:00')
        r=self.e.cycle('CASE',ASOF,'test-secret',documents=[event()],market_observations=[market],judge_fn=lambda p,k:mock_market(p,k,'indirect_pressure','shock'))
        f=r['scan']['fusion']['hypotheses'][0];self.assertNotEqual(f['state'],'conflict');self.assertEqual(f['timing'],'price_precedes_disclosure')
    def test_later_empty_document_cannot_erase_same_origin_support(self):
        first=event(text='Substantive Data Center growth.',origin='one-disclosure',date='2025-02-26T20:00:00+00:00')
        second=event(text='Calendar detail only.',origin='one-disclosure',date='2025-02-26T21:00:00+00:00')
        def judge(p,k):
            return answer(p,k) if p['state']['document']['text'].startswith('Calendar') else answer(p,k,basis='reported_fact',relation='supports')
        r=self.e.cycle('CASE',ASOF,'test-secret',documents=[first,second],judge_fn=judge)
        f=r['scan']['fusion']['hypotheses'][0]
        self.assertIn('supports',f['document_relations']);self.assertIn(r['source_events'][0],f['evidence_ids'])
    def test_same_origin_positive_and_negative_are_retained(self):
        first=event(text='Positive result.',origin='one-disclosure',date='2025-02-26T20:00:00+00:00')
        second=event(text='Negative result.',origin='one-disclosure',date='2025-02-26T21:00:00+00:00')
        def judge(p,k):return answer(p,k,basis='reported_fact',relation='weakens' if p['state']['document']['text'].startswith('Negative') else 'supports')
        r=self.e.cycle('CASE',ASOF,'test-secret',documents=[first,second],judge_fn=judge)
        f=r['scan']['fusion']['hypotheses'][0]
        self.assertEqual(set(f['document_relations']),{'supports','weakens'});self.assertEqual(f['state'],'document_mixed')
    def test_guidance_affects_fusion_without_becoming_reported_fact(self):
        def judge(p,k):
            if 'trend' in p['questions']:return mock_market(p,k,'indirect_pressure','shock')
            return answer(p,k,basis='guidance_only',relation='weakens')
        r=self.e.cycle('CASE',ASOF,'test-secret',documents=[event(text='Future revenue guidance was reduced.',date='2025-02-26T20:00:00+00:00')],market_observations=[obs(80,-.2)],judge_fn=judge)
        f=r['scan']['fusion']['hypotheses'][0]
        self.assertEqual(f['state'],'aligned_pressure');self.assertEqual(f['document_observed_relations'],[]);self.assertEqual(f['document_guidance_relations'],['weakens'])
    def test_direct_market_hypothesis_updates_only_when_configured(self):
        self.plan['hypotheses'][0].update(market_role='direct',auto_assessment=True,claim='Market path remains intact')
        self.e.add_plan(self.plan)
        r=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[obs(80,-.2)],judge_fn=lambda p,k:mock_market(p,k,'direct_counter','shock'))
        self.assertEqual(r['state']['assessments'][0]['data']['assessment'],'challenged')
    def test_fundamental_is_not_automatically_falsified_by_market(self):
        r=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[obs(80,-.2)],judge_fn=lambda p,k:mock_market(p,k,'direct_counter','shock'))
        self.assertEqual(r['state']['assessments'],[])
        signal=json.loads(self.e.db.execute('SELECT data FROM signals').fetchone()[0]);self.assertEqual(signal['effect'],'indirect_pressure')
    def test_market_review_cannot_close_as_limited_no_news(self):
        r=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[obs(80,-.2)],judge_fn=mock_market)
        job=self.e.claim_job(r['state']['jobs'][0]['data']['id'])
        with self.assertRaises(ValueError):self.e.complete_job(job['id'],{'lease_token':job['lease_token'],'completed_checks':job['required_checks'],'review_depth':'limited'})
    def test_repeated_cycle_has_no_new_call_or_alert(self):
        one=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[obs(80,-.2)],judge_fn=mock_market)
        two=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[obs(80,-.2)],judge_fn=lambda *a:self.fail('duplicate request'))
        self.assertEqual(two['scan']['calls'],0);self.assertEqual(len(two['state']['outbox']),len(one['state']['outbox']))
    def test_same_observation_replayed_next_day_creates_no_new_task(self):
        observation=obs(80,-.2)
        one=self.e.cycle('CASE',ASOF,'test-secret',market_observations=[observation],judge_fn=mock_market)
        two=self.e.cycle('CASE','2025-02-27T23:00:00+00:00','test-secret',market_observations=[observation],judge_fn=lambda *a:self.fail('duplicate model call'))
        self.assertEqual(two['scan']['calls'],0)
        self.assertEqual(len(two['state']['jobs']),len(one['state']['jobs']))
        self.assertEqual(len(two['state']['outbox']),len(one['state']['outbox']))
    def test_failed_market_recovers_next_day_into_original_job(self):
        observation=obs(80,-.2)
        one=self.e.cycle('CASE',ASOF,'',market_observations=[observation])
        two=self.e.cycle('CASE','2025-02-27T23:00:00+00:00','test-secret',market_observations=[observation],judge_fn=lambda p,k:mock_market(p,k,'indirect_pressure','shock'))
        self.assertEqual(two['scan']['market_calls'],1)
        self.assertEqual(len(two['state']['jobs']),len(one['state']['jobs']))
        self.assertEqual(len(two['state']['outbox']),len(one['state']['outbox']))
    def test_short_history_not_fabricated(self):
        s=classify(obs(),[]);self.assertIsNone(s['features']['ma20']);self.assertIsNone(s['features']['volume_ratio_20']);self.assertIsNone(s['features']['relative_daily_return'])
    def test_features_use_only_past_observations(self):
        t=datetime(2025,1,1,tzinfo=timezone.utc)
        history=[obs(100+i,0,date=(t+timedelta(days=i)).isoformat()) for i in range(25)]
        current=obs(125,125/124-1,date=(t+timedelta(days=25)).isoformat())
        s=classify(current,history+[obs(999,0,date=(t+timedelta(days=30)).isoformat())]);self.assertEqual(s['features']['ma20'],115.5);self.assertEqual(s['features']['volume_ratio_20'],1)
    def test_return_mismatch_is_quality_issue(self):
        s=classify(obs(90,-.2),[obs(100,0,date='2025-02-25T23:00:00+00:00')]);self.assertEqual(s['status'],'unknown')
    def test_incompatible_adjustments_not_compared(self):
        old=obs(200,0,date='2025-02-25T23:00:00+00:00');old['adjustment']='split_adjusted'
        s=classify(obs(100,0),[old]);self.assertEqual(s['history_points'],0)
    def test_new_evidence_invalidates_an_active_review_lease(self):
        r=self.e.cycle('CASE',ASOF,'test-secret',documents=[event(text='FORM 10-K Periodic report.')],judge_fn=mock_market)
        old=self.e.claim_job(r['state']['jobs'][0]['data']['id'])
        self.e.cycle('CASE',ASOF,'test-secret',documents=[event(origin='second',text='FORM 10-K Updated periodic report.')],judge_fn=mock_market)
        with self.assertRaises(ValueError):self.e.complete_job(old['id'],{'lease_token':old['lease_token']})

if __name__=='__main__':unittest.main()
