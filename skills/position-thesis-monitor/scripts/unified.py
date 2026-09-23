"""Both evidence channels converge on case hypotheses and one case/day review."""
import json
from datetime import timedelta
from zoneinfo import ZoneInfo
from source_io import digest

def signature(h):return digest(json.dumps({k:h.get(k) for k in ('claim','counter_condition')},sort_keys=True,ensure_ascii=False))

def origin(plan,as_of):
    from engine import stamp
    tz=plan.get('timezone') or ('Asia/Shanghai' if plan.get('asset',{}).get('market')=='CN' else 'America/New_York')
    return 'case-day:'+stamp(as_of).astimezone(ZoneInfo(tz)).date().isoformat()

def event_origin(plan,event):
    from engine import stamp
    effective=max(stamp(plan['effective_at']),stamp(event['available_at']))
    return origin(plan,effective.isoformat())

def enqueue_market(engine,plan,version,observation,signal):
    from engine import dump
    if signal['status'] in {'not_applicable','disabled'}:return None
    asset=plan.get('asset',{});ticker=observation.get('ticker',asset.get('ticker',plan['id']))
    if asset.get('ticker') and ticker!=asset['ticker']:raise ValueError('Market observation ticker mismatch')
    event_id=digest(dump([plan['id'],'market',observation,signal]))
    data={'id':event_id,'evidence_type':'market','source_id':'market:'+observation.get('provider','simulation'),'source_url':observation.get('source_url'),'origin_id':'market:'+observation['as_of'],'available_at':observation['as_of'],'period':observation.get('market_session'),'title':ticker+' daily market observation','text':dump(observation),'form':None,'family':'market:'+observation.get('provider','simulation'),'observation':observation,'market_signal':signal,'simulation':plan['mode']=='simulation'}
    engine.db.execute('INSERT OR IGNORE INTO events VALUES(?,?,?,?,?)',(event_id,data['source_id'],data['origin_id'],data['available_at'],dump(data)))
    engine.db.execute("INSERT OR IGNORE INTO mappings VALUES(?,?,?,'pending',NULL)",(plan['id'],version,event_id))
    return event_id

def market_signals(engine,plan,version,event,response,as_of):
    from engine import dump
    a=response['answers'];threshold=plan.get('policy',{}).get('review_confidence',0.8);reasons=set()
    valid=event['market_signal']['status']=='evaluated'
    for i,h in enumerate(plan['hypotheses']):
        raw=a[f'h{i}_market_effect'];effect=raw['choice']
        if not valid:effect='insufficient_context'
        elif raw['confidence']<threshold:effect='insufficient_context'
        if effect=='direct_counter' and h.get('market_role')!='direct':effect='indirect_pressure'
        if effect=='supports' and h.get('market_role')!='direct':effect='not_linked'
        relations={'direct_counter':['weakens'],'indirect_pressure':['pressure'],'supports':['supports']}.get(effect,[])
        signal={'channel':'market','hypothesis_signature':signature(h),'observed_relations':relations,'guidance_relations':[],'effect':effect,'model_effect':raw['choice'],'confidence':raw['confidence'],'uncertain':effect=='insufficient_context','family':event['family'],'origin_id':event['origin_id'],'available_at':event['available_at'],'evaluated_as_of':as_of,'technical':{k:a[k] for k in ('trend','move_type','market_scope','next_research')},'interpretation':'candidate_not_formal_belief'}
        engine.db.execute('INSERT OR REPLACE INTO signals VALUES(?,?,?,?,?,?)',(plan['id'],version,event['id'],h['id'],event.get('period'),dump(signal)))
        if effect in {'direct_counter','indirect_pressure'}:reasons.add('market_pressure:'+h['id'])
        if valid and h.get('market_role')=='direct' and h.get('auto_assessment') is True and effect in {'direct_counter','supports'}:
            assessment={'assessment':'challenged' if effect=='direct_counter' else 'supported','basis':'inference','conclusion':'已配置的直接市场假设获得新的市场证据；不修改原命题。','event_id':event['id'],'hypothesis_signature':signature(h),'automatic_market_assessment':True}
            engine.db.execute('INSERT OR REPLACE INTO assessments VALUES(?,?,?,?)',(plan['id'],h['id'],as_of,dump(assessment)))
    move=a['move_type'];trend=a['trend']
    if valid and min(move['confidence'],trend['confidence'])>=threshold and move['choice'] in {'persistent_weakness','shock'}:
        reasons.add('technical_pattern:'+move['choice'])
    return sorted(reasons)

def fuse(engine,plan,version,as_of):
    from engine import dump,stamp
    cutoff=stamp(as_of);lower=cutoff-timedelta(days=plan.get('policy',{}).get('evidence_lookback_days',120))
    rows=engine.db.execute('SELECT * FROM signals WHERE case_id=? ORDER BY rowid',(plan['id'],)).fetchall()
    groups=[];all_ids=set();reasons=set()
    for h in plan['hypotheses']:
        selected={'document':{},'market':{}}
        for row in rows:
            if row['hypothesis_id']!=h['id']:continue
            s=json.loads(row['data'])
            if s.get('hypothesis_signature')!=signature(h) or not lower<=stamp(s['available_at'])<=cutoff:continue
            if stamp(s.get('evaluated_as_of',s['available_at']))>cutoff:continue
            channel=s.get('channel','document');oid=s['origin_id']
            if channel not in selected:continue
            if channel=='document':
                # Distinct documents in one disclosure can contribute different facts.
                # Keep each content identity; empty later passages cannot erase prior facts.
                selected[channel].setdefault(oid,{})[row['event_id']]=s
                continue
            prev=selected[channel].get(oid)
            if not prev or stamp(s['available_at'])>=stamp(prev[1]['available_at']):selected[channel][oid]=(row['event_id'],s)
        docs=[(eid,s) for group in selected['document'].values() for eid,s in group.items() if s.get('observed_relations') or s.get('guidance_relations') or s.get('uncertain') or s.get('counter_candidate')]
        markets=list(selected['market'].values())
        latest=max(markets,key=lambda x:stamp(x[1]['available_at'])) if markets else None
        doc_observed=set(x for _,s in docs for x in s['observed_relations'])
        doc_guidance=set(x for _,s in docs for x in s.get('guidance_relations',[]))
        doc_relation=doc_observed|doc_guidance
        market_relation=set(latest[1]['observed_relations']) if latest else set()
        # Only price observations AFTER disclosure may be treated as its market reaction.
        prior_docs=[(eid,s) for eid,s in docs if latest and stamp(s['available_at'])<=stamp(latest[1]['available_at'])]
        prior_support=any('supports' in s['observed_relations'] or 'supports' in s.get('guidance_relations',[]) for _,s in prior_docs)
        market_current=latest and origin(plan,latest[1]['available_at'])==origin(plan,as_of)
        if not prior_support:
            for a in engine.db.execute('SELECT * FROM assessments WHERE case_id=? AND hypothesis_id=?',(plan['id'],h['id'])).fetchall():
                v=json.loads(a['data'])
                if v.get('hypothesis_signature')==signature(h) and latest and lower<=stamp(a['as_of'])<=stamp(latest[1]['available_at']) and v.get('assessment')=='supported':prior_support=True
        state='insufficient_evidence'
        if 'supports' in doc_relation and doc_relation & {'weakens','mixed'}:state='mixed_evidence_under_pressure' if market_relation & {'pressure','weakens'} else 'document_mixed'
        elif prior_support and market_relation & {'pressure','weakens'}:state='conflict'
        elif doc_relation & {'weakens','mixed'} and market_relation & {'pressure','weakens'}:state='aligned_pressure'
        elif 'supports' in doc_relation and 'supports' in market_relation:state='aligned_support'
        elif market_relation & {'pressure','weakens'}:state='market_pressure'
        elif doc_relation & {'supports'}:state='document_support'
        elif doc_relation & {'weakens','mixed'}:state='document_pressure'
        elif market_relation & {'supports'}:state='market_support'
        if docs and latest and not prior_docs:timing='price_precedes_disclosure'
        else:timing='ordered_or_single_channel'
        evidence_ids=[eid for eid,_ in docs]+([latest[0]] if latest else [])
        groups.append({'hypothesis_id':h['id'],'state':state,'document_relations':sorted(doc_relation),'document_observed_relations':sorted(doc_observed),'document_guidance_relations':sorted(doc_guidance),'market_relations':sorted(market_relation),'timing':timing,'evidence_ids':evidence_ids})
        if market_current and state in {'conflict','aligned_pressure','market_pressure','mixed_evidence_under_pressure'}:
            reasons.add('fused_'+state+':'+h['id']);all_ids.update(evidence_ids)
    data={'case_id':plan['id'],'as_of':as_of,'plan_version':version,'hypotheses':groups,'reasons':sorted(reasons)}
    engine.db.execute('INSERT OR REPLACE INTO fusions VALUES(?,?,?,?)',(plan['id'],version,as_of,dump(data)))
    jid=digest(plan['id']+':'+origin(plan,as_of))
    if reasons:engine._job(plan['id'],origin(plan,as_of),sorted(all_ids),sorted(reasons),['reconcile_channels','hypothesis_impact','risk_and_position_review'],as_of)
    row=engine.db.execute('SELECT data FROM jobs WHERE job_id=?',(jid,)).fetchone()
    if row:
        job=json.loads(row['data']);job['fused_evidence']=data
        engine.db.execute('UPDATE jobs SET data=? WHERE job_id=?',(dump(job),jid))
    return data
