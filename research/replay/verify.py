"""Run offline from the extracted Unreset research pack (Python 3.10+)."""
from pathlib import Path
import csv, json, statistics as st, hashlib
from collections import Counter
from math import isclose
here=Path(__file__).resolve().parent
root=here.parent

def read(name):
    return [json.loads(s) for s in (here/name).read_text(encoding='utf-8-sig').splitlines()]

def table(n):
    with next((root/'data').glob(f'{n:02}-*.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def check(ok,where):
    if not ok:
        raise ValueError(where)

def total(rows,k):
    return sum(float(x[k]) for x in rows)

def main():
    inv=(root/'SHA256.txt').read_text(encoding='utf8').splitlines()
    for entry in inv:
        digest,name=entry.split('  ',1)
        check(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name)
    print('SHA-256 OK',len(inv))
    a=read('checks/alias-counts.jsonl')
    print('aliases hits before/after, count before/after',*[total(a,k) for k in ('hits_before','hits_after','size_before','size_after')])
    for k in 'AC':
        rows=read('checks/rerank.jsonl')
        noise=sum(x[k]['probability']>=.5 and not x['relevant'] for x in rows)
        print(rows[0][k]['model'],'false positives',noise)
    for k in 'ABC':
        rs=[x for x in read('checks/retrieval.jsonl') if x['arm']==k]
        print('retrieval',k,total(rs,'passed'),round(st.mean(x['seconds'] for x in rs),1),'s',total(rs,'calls'),'tools')
    short=read('short/answers.jsonl')
    check(len(short)==72 and len(read('short/messages.jsonl'))==108,'short')
    for arm in ['Unreset','Hindsight','Mem0']:
        scores={x['id']:x['score'] for x in short if x['arm']==arm}
        check(scores=={x['题号']:int(x[arm]) for x in table(2)},arm)
        print('short',arm,sum(scores.values()),'/ 48')
    peak=read('long/messages.jsonl')
    check([x['seq'] for x in peak]==list(range(1,264)),'sequence')
    detail=table(6)
    calls=read('long/calls.jsonl')
    judges=read('long/judgments.jsonl')
    names={'default':'默认单阶段','two':'两阶段','sync':'原生同步','native':'原生默认'}
    points={}; costs={}
    for key,name in names.items():
        rs=[x for x in detail if x['方案']==name]
        bs=[x for x in table(7) if x['方案']==name]
        check((len(rs),len(bs))==(24,5),key)
        points[key]={x['题号']:int(x['得分 /4']) for x in rs}
        check(points[key]=={x['id']:x['score'] for x in judges if x['arm']==key},key+' marks')
        trace={x['id']:x for x in calls if x['arm']==key}
        for x in rs:
            t=trace[x['题号']]
            check((len(t['tools']),t['front'],t['back'])==tuple(int(x[c]) for c in ['工具调用','前台模型调用','后台模型调用']),x['题号'])
        def cost(x):
            return (2*int(x['未缓存输入'])+.2*int(x['缓存输入'])+8*int(x['输出']))/1e6
        for x in rs+bs:
            check(isclose(cost(x),float(x['参考美元']),abs_tol=1e-6),key+' price')
        costs[key]=[sum(map(cost,group)) for group in (bs,rs,bs+rs)]
        times=sorted(float(x['秒']) for x in rs)
        p50=st.median(times);p90=times[20]*.3+times[21]*.7
        n=sum(points[key].values())
        ref=next(x for x in table(4) if x['方案']==name)
        for k,v in [('得分 /96',n),('P50 秒',round(p50,1)),('P90 秒',round(p90,1)),('参考美元',round(costs[key][-1],2))]:
            check(v==float(ref[k]),(key,k,v,ref[k]))
        cache=total(bs,'缓存输入')/(total(bs,'缓存输入')+total(bs,'未缓存输入'))
        print(key,n,'/96',f'P50 {p50:.1f}s P90 {p90:.1f}s review cache {cache:.1%}',
              'USD review/answer/all',*[round(x,4) for x in costs[key]],
              'model calls review/front/back',*[int(total(group,col)) for group,col in
              [(bs,'模型尝试次数'),(rs,'前台模型调用'),(rs,'后台模型调用')]],
              dict(Counter(z for t in trace.values() for z in t['tools'])))
    diffs=[v-points['sync'][k] for k,v in points['default'].items()]
    print('default v sync W/T/L',sum(v>0 for v in diffs),diffs.count(0),sum(v<0 for v in diffs))
    print('USD reduction review/answer/all',*[f'{1-a/b:.1%}' for a,b in zip(costs['default'],costs['sync'])])
    pref=table(11); allrows=table(13)
    key=lambda x:tuple(x[k] for k in ['轮次','场景','类型','组别','局部编号'])
    keys={key(x) for x in allrows}
    items=read('ablation/items.jsonl')
    check(len(keys)==len(items)==405 and keys=={tuple(x[k] for k in ['round','scene','type','arm','id']) for x in items},'405 keys')
    print('all items',dict(Counter(x['type'] for x in items)),'control',total(pref,'初始对照'),'/52')
    for arm in 'ABCD':
        ref=next(x for x in table(12) if x['组']==arm)
        votes=0
        for who in ('个人','Astra','Neon'):
            opts=[r[who+('首选' if who=='个人' else ' 首选')].split('/') for r in pref]
            score=sum(1/len(v) for v in opts if arm in v)
            check(score==float(ref[who+('票' if who=='个人' else ' 票')]),arm+who)
            votes+=score
        check(votes==float(ref['合计票']),arm)
        user=total(pref,'个人 '+arm)/len(pref)
        check(abs(user-float(ref['个人 /6']))<.0051,arm+' user')
        for kind in ['回答','事实','热记忆']:
            rows=[x for x in allrows if x['轮次']=='主试' and x['组别']==arm and x['类型']==kind]
            for field in ('Astra /6','Neon /10'):
                avg=st.mean(float(x[field]) for x in rows) if kind=='回答' else st.mean(
                    st.mean(float(x[field]) for x in rows if x['场景']==scene) for scene in ['生活','工程','哲学'])
                check(abs(avg-float(ref[kind+' '+field.split()[0]]))<.0051,(arm,kind,field,avg))
        print(arm,total(pref,arm),'/52','personal',round(user,2),'/6','votes',votes,'/39')
    print('OK')
if __name__=='__main__':
    main()
