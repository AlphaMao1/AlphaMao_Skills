"""Exact daily market features and minimum routing; no chart interpretation here."""
import math
from datetime import datetime
DEFAULTS={"enabled":True,"review_daily_move":0.05,"urgent_daily_drop":0.15,"review_drawdown":0.10,"urgent_drawdown":0.20,"lookback_observations":20,"relative_lag":0.05,"max_age_seconds":259200}
def finite(value):return type(value) in (int,float) and math.isfinite(value)
def timestamp(value):
    result=datetime.fromisoformat(value.replace('Z','+00:00'))
    if result.tzinfo is None:raise ValueError('Market timestamp needs timezone')
    return result
def value(obs,name):
    item=obs.get('values',{}).get(name,{})
    return item.get('value') if isinstance(item,dict) else None
def close_of(obs):return value(obs,'close') if value(obs,'close') is not None else value(obs,'close_price')
def currency_of(obs):return obs.get('currency') or obs.get('values',{}).get('close',obs.get('values',{}).get('close_price',{})).get('unit')
def classify(observation, history, policy=None, as_of=None):
    policy={**DEFAULTS,**(policy or {})}
    if not policy['enabled']:return {'status':'disabled','level':'none','reasons':[],'features':{}}
    for name in ('review_daily_move','urgent_daily_drop','review_drawdown','urgent_drawdown','relative_lag'):
        if not finite(policy[name]) or not 0<policy[name]<1:raise ValueError('Invalid market policy threshold')
    if type(policy['lookback_observations']) is not int or not 2<=policy['lookback_observations']<=252:raise ValueError('Invalid lookback')
    close=close_of(observation);supplied=value(observation,'daily_return')
    if close is None and supplied is None:return {'status':'not_applicable','level':'none','reasons':[],'features':{}}
    quality=[];gaps=[]
    if not finite(close) or close<=0 or supplied is not None and (not finite(supplied) or supplied<=-1):quality.append('invalid_price_or_return')
    t=timestamp(observation['as_of']);at=timestamp(as_of or observation['as_of'])
    if t>at or (at-t).total_seconds()>policy['max_age_seconds']:quality.append('stale_or_future_market_data')
    if observation.get('corporate_action_pending'):quality.append('corporate_action_unverified')
    current_session=observation.get('market_session',t.date().isoformat())
    unique={}
    for item in sorted(history,key=lambda h:timestamp(h['as_of'])):
        it=timestamp(item['as_of']);session=item.get('market_session',it.date().isoformat())
        if it>=t or session==current_session:continue
        if currency_of(item)!=currency_of(observation) or item.get('adjustment')!=observation.get('adjustment'):continue
        if finite(close_of(item)) and close_of(item)>0:unique[session]=item
    prior=list(unique.values())[-max(60,policy['lookback_observations']):]
    closes=[close_of(x) for x in prior]
    computed=close/closes[-1]-1 if closes and finite(close) and close>0 else None
    if finite(supplied) and computed is not None and abs(supplied-computed)>0.002:quality.append('return_disagrees_with_close_history')
    if quality:return {'status':'unknown','level':'review','reasons':['market_data_quality'],'gaps':quality,'features':{},'policy':policy,'news_required_to_trigger':False}
    change=computed if computed is not None else supplied
    full=closes+[close];window=full[-policy['lookback_observations']:]
    drawdown=close/max(window)-1
    ret5=close/closes[-5]-1 if len(closes)>=5 else None
    ret20=close/closes[-20]-1 if len(closes)>=20 else None
    ma20=sum(full[-20:])/20 if len(full)>=20 else None
    old_ma20=sum(full[-25:-5])/20 if len(full)>=25 else None
    benchmark=value(observation,'benchmark_return');relative=change-benchmark if finite(change) and finite(benchmark) else None
    meta=observation.get('values',{}).get('benchmark_return',{})
    if meta.get('as_of') and timestamp(meta['as_of']).date()!=t.date():relative=None;gaps.append('benchmark_period_mismatch')
    volumes=[value(x,'volume') for x in prior[-20:]];volume=value(observation,'volume')
    volume_ratio=volume/(sum(volumes)/20) if len(volumes)==20 and all(finite(x) and x>0 for x in volumes) and finite(volume) and volume>=0 else None
    if relative is None:gaps.append('benchmark_missing')
    if volume_ratio is None:gaps.append('volume_context_missing')
    if len(closes)<20:gaps.append('short_price_history')
    features={'close':close,'daily_return':change,'return_5_sessions':ret5,'return_20_sessions':ret20,'drawdown':drawdown,'drawdown_observations':len(window),'ma20':ma20,'distance_to_ma20':close/ma20-1 if ma20 else None,'ma20_change_5_sessions':ma20/old_ma20-1 if ma20 and old_ma20 else None,'relative_daily_return':relative,'volume_ratio_20':volume_ratio,'prior_observations':len(closes)}
    reasons=[];level='normal'
    if finite(change) and abs(change)>=policy['review_daily_move']:reasons.append('large_daily_move');level='review'
    if drawdown<=-policy['review_drawdown']:reasons.append('material_drawdown');level='review'
    if relative is not None and relative<=-policy['relative_lag']:reasons.append('benchmark_underperformance');level='review'
    if finite(change) and change<=-policy['urgent_daily_drop']:reasons.append('extreme_daily_drop');level='urgent'
    if drawdown<=-policy['urgent_drawdown']:reasons.append('extreme_drawdown');level='urgent'
    return {'status':'evaluated','level':level,'reasons':reasons,'daily_return':change,'drawdown_from_observed_peak':drawdown,'relative_return':relative,'features':features,'history_points':len(closes),'gaps':gaps,'news_required_to_trigger':False,'policy':policy}
