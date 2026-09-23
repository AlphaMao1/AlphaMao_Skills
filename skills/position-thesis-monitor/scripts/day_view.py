"""Render an evidence-backed daily monitoring chain, not a test-score report."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from engine import stamp
import json

LABELS = {"supported": "有证据支持", "mixed": "正反证并存", "challenged": "受到挑战", "falsified": "被证伪", "unknown": "待验证"}


def daily_view(engine, case_id, day, timezone_name="America/New_York"):
    zone = ZoneInfo(timezone_name)
    start = datetime.fromisoformat(day).replace(tzinfo=zone)
    end = start + timedelta(days=1)
    plan, version = engine.plan(case_id, (end-timedelta(microseconds=1)).isoformat())
    def today(value): return start <= stamp(value) < end
    def states(at):
        result = {}
        for row in engine.db.execute("SELECT * FROM assessments WHERE case_id=?", (case_id,)).fetchall():
            t = stamp(row["as_of"])
            if t < at and (row["hypothesis_id"] not in result or t > stamp(result[row["hypothesis_id"]]["as_of"])):
                result[row["hypothesis_id"]] = {"as_of":row["as_of"], **json.loads(row["data"])}
        return result
    before, after = states(start), states(end)
    events = [];market_events=[]
    event_ids = set()
    for row in engine.db.execute("SELECT DISTINCT e.data FROM events e JOIN mappings m ON m.event_id=e.event_id WHERE m.case_id=?", (case_id,)).fetchall():
        ev=json.loads(row["data"])
        if today(ev["available_at"]):
            event_ids.add(ev['id'])
            if ev.get('evidence_type')=='market':market_events.append({k:ev.get(k) for k in ('id','available_at','source_url','market_signal')})
            else:events.append({k:ev.get(k) for k in ('id','title','source_url','available_at','period')})
    observations=[]
    for row in engine.db.execute("SELECT * FROM observations WHERE case_id=?", (case_id,)).fetchall():
        if today(row['as_of']): observations.append(json.loads(row['data']))
    scans=[]
    for row in engine.db.execute("SELECT * FROM scans WHERE case_id=?", (case_id,)).fetchall():
        if today(row['as_of']):scans.append(json.loads(row['data']))
    decisions=[]
    for row in engine.db.execute("SELECT * FROM decisions WHERE case_id=?", (case_id,)).fetchall():
        if row['event_id'] in event_ids:
            d=json.loads(row['data']);decisions.append({'event_id':row['event_id'],'chunk':row['chunk_index'],'stage':d.get('stage','legacy'),'answers':d['response']['answers']})
    reviews=[]
    for row in engine.db.execute("SELECT * FROM jobs WHERE case_id=?", (case_id,)).fetchall():
        job=json.loads(row['data'])
        if job.get('as_of') and today(job['as_of']):
            reviews.append({'id':job['id'],'status':row['status'],'trigger':job['reasons'],'depth':job.get('result',{}).get('review_depth') or job.get('review_depth'), 'result':job.get('result'), 'blockers':job.get('blockers',[]),'priority':job.get('priority'),'market_review_required':job.get('market_review_required',False),'market_signal':job.get('market_signal'),'fused_evidence':job.get('fused_evidence')})
    changes=[]
    for h in plan['hypotheses']:
        old=before.get(h['id'],{});new=after.get(h['id'],{})
        changes.append({'id':h['id'],'claim':h['claim'],'before':old.get('assessment','unknown'),'after':new.get('assessment','unknown'),'status_changed':old.get('assessment','unknown')!=new.get('assessment','unknown'),'evidence_updated':old.get('job_id')!=new.get('job_id'),'reason':new.get('conclusion','本日没有已完成的证据复核，不改变判断。')})
    user_actions=[r['result'].get('user_action', {'needed':False,'instruction':'复核没有提出需要用户执行的行动。'}) for r in reviews if r.get('result')]
    failed_sources=sorted({source for scan in scans for source in scan.get('coverage_failures',[])})
    default_action='不提出交易调整。系统需补抓失败来源，本日覆盖不完整。' if failed_sources else '本日没有形成买卖调整建议；按原计划观察。'
    pending=[r for r in reviews if r['status']!='completed']
    urgent_ids={r['id'] for r in pending if r.get('priority')=='urgent'}
    for row in engine.db.execute('SELECT data FROM outbox WHERE case_id=?',(case_id,)).fetchall():
        alert=json.loads(row['data'])
        if alert.get('job_id') in urgent_ids and alert.get('user_action'):user_actions.append(alert['user_action'])
    if pending:default_action='复核尚未解决，保留市场风险提示；不要把缺少新闻或资料当作风险已解除。'
    return {'date':day,'case_id':case_id,'plan_version':version,'coverage_scope':plan.get('replay_coverage','仅展示已收录的输入；没有输入公告不代表当日市场无新闻。'), 'inputs':{'documents':events,'observations':observations,'market_events':market_events}, 'jev':{'called':any(s['calls'] for s in scans),'scope_calls':sum(s.get('scope_calls',0) for s in scans),'direction_calls':sum(s.get('direction_calls',0) for s in scans),'market_calls':sum(s.get('market_calls',0) for s in scans),'raw_decisions':decisions},'fusion':[s.get('fusion') for s in scans if s.get('fusion')],'scans':scans,'coverage_failures':failed_sources,'reviews':reviews,'hypothesis_changes':changes,'user_actions':user_actions or [{'needed':False,'instruction':default_action}]}
