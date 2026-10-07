"""Recompute retrieval and task field checks from saved responses and SSE.

This is deterministic field/provenance checking, not an independent semantic
judge. A valid source ID alone does not establish factual support.
"""
import argparse,json,re,statistics,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def quantile(xs,p):
    xs=sorted(xs); k=(len(xs)-1)*p; i=int(k)
    return xs[i]+(xs[min(i+1,len(xs)-1)]-xs[i])*(k-i)
def sse(path):
    events=[]
    for block in path.read_text(encoding='utf-8').split('\n\n'):
        fields=dict(line.split(': ',1) for line in block.splitlines() if ': ' in line)
        if 'data' in fields: events.append({'type':fields.get('event'),'data':json.loads(fields['data'])})
    return events

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run-dir',default='gpu-20261007');args=parser.parse_args()
    out=ROOT/'artifacts'/args.run_dir
    data=json.loads((out/'benchmark.json').read_text(encoding='utf-8'))
    cases={c['case_id']:c for c in map(json.loads,(ROOT/'cases.jsonl').read_text(encoding='utf-8').splitlines())}
    docs={d['document_id']:d['sample_id'] for d in data['documents']}
    retrieval={}
    for mode in ['keyword','vector','hybrid','hybrid+rerank']:
        rows=[]
        for r in data['retrieval']:
            case=cases[r['case_id']]
            if r['mode']!=mode or not case['relevant_documents']: continue
            relevant=set(case['relevant_documents']); hits=r['response']['hits']
            top5={h['sample_id'] for h in hits[:5]}; ranks=[i for i,h in enumerate(hits[:10],1) if h['sample_id'] in relevant]
            rows.append({'case_id':r['case_id'],'recall_at_5':len(top5&relevant)/len(relevant),'mrr_at_10':1/min(ranks) if ranks else 0,'seconds':r['seconds'],'degraded':r['response'].get('degraded',False)})
        retrieval[mode]={'queries':len(rows),'document_recall_at_5_chunks':statistics.mean(r['recall_at_5'] for r in rows),
            'mrr_at_10_chunks':statistics.mean(r['mrr_at_10'] for r in rows),'p50_seconds':statistics.median(r['seconds'] for r in rows),
            'degraded_queries':sum(r['degraded'] for r in rows),'per_query':rows}
    rows=[]; valid_ids=total_ids=0
    for item in data['runs']:
        case=cases[item['case_id']]; run=item['run']; events=sse(out/(item['case_id']+'.sse'))
        sources={s['source_id']:s for e in events if e['type']=='citation' for s in e['data'].get('sources',[])}
        citations=run['citation_ids']; valid=sum(c in sources for c in citations); valid_ids+=valid; total_ids+=len(citations)
        cited_docs={docs.get(s.get('document_id')) for s in sources.values()}; required=set(case['relevant_documents'])
        fact_ok=all(re.search(r'(?<!\d)'+re.escape(v)+r'(?!\d)',run['final_text']) for v in case['required_facts'])
        # Audits additionally receive a transparent semantic review in review.json.
        row={'case_id':item['case_id'],'category':case['category'],'status':run['status'],'answer_type_matches':run.get('answer_type')==case['expected_answer_type'],
             'required_numbers_present':bool(fact_ok),'required_documents_cited':required<=cited_docs,
             'citation_ids':len(citations),'resolved_citation_ids':valid,'cited_documents':sorted(x for x in cited_docs if x),
             'seconds':item['seconds'],'latency_excluded':item['case_id'] in data.get('latency_excluded_cases',[])}
        row['field_checks_pass']=run['status']=='completed' and row['answer_type_matches'] and bool(fact_ok) and row['required_documents_cited'] and valid==len(citations)
        rows.append(row)
    times=[r['seconds'] for r in rows if not r['latency_excluded']]
    suite=ET.parse(out/'reliability.xml').getroot().find('testsuite')
    report={'scope':'18 generated documents / 24 Chinese questions. No independent human-labelled benchmark or external judge.',
            'indexed_documents':len(data['documents']),'indexed_chunks':sum(x['chunk_count'] for x in data['documents']),
            'retrieval':retrieval,'runs':{'total':len(rows),'completed':sum(r['status']=='completed' for r in rows),'failed':sum(r['status']=='failed' for r in rows),
            'field_checks_pass':sum(r['field_checks_pass'] for r in rows),'resolved_citation_ids':valid_ids,'total_citation_ids':total_ids,
            'latency':{'count':len(times),'population':'all measured cases including failures, except explicitly documented exclusions','p50_seconds':statistics.median(times),'p95_seconds':quantile(times,.95)},'by_category':{}},
            'regression':{'tests':int(suite.get('tests')),'failures':int(suite.get('failures')),'errors':int(suite.get('errors')),'model_provider':'controlled test doubles, not real-model accuracy'},'per_case':rows}
    for category in ['qa','audit','insufficient']:
        selected=[r for r in rows if r['category']==category]
        report['runs']['by_category'][category]={'total':len(selected),'field_checks_pass':sum(r['field_checks_pass'] for r in selected),'completed':sum(r['status']=='completed' for r in selected)}
    (out/'scores.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in {'per_case','retrieval'}},ensure_ascii=False,indent=2))
    for k,v in retrieval.items():print(k,{a:b for a,b in v.items() if a!='per_query'})

if __name__=='__main__':main()
