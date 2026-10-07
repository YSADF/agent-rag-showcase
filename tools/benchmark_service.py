"""Frozen public corpus -> existing PP-V5 Agent API; this is a client, not a server.

Run serially, keep failed cases, and never send expected answers to the model.
Dependencies: httpx. Set PPOCR_API_KEY only when the target requires it.
"""
import argparse, json, os, time
from datetime import datetime, timezone
from pathlib import Path
import httpx

def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    p=argparse.ArgumentParser(); p.add_argument('--base-url',default='http://127.0.0.1:8091')
    p.add_argument('--reuse-index',type=Path,help='Previous report from the SAME server; reuse frozen document IDs')
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]); a=p.parse_args()
    root=a.root; out=root/'artifacts'/'gpu-20261007'; out.mkdir(parents=True,exist_ok=True)
    cases=[json.loads(x) for x in (root/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
    headers={'X-API-Key':os.environ['PPOCR_API_KEY']} if os.environ.get('PPOCR_API_KEY') else {}
    report={'started_at':datetime.now(timezone.utc).isoformat(),'concurrency':1,'warmup':'one retrieval per mode; chat model and JSON constraint warmed before run','poll_interval_seconds':0.25,'documents':[],'retrieval':[],'runs':[]}
    with httpx.Client(base_url=a.base_url+'/api/v1',headers=headers,timeout=600) as c:
        def req(method,path,**kw):
            r=c.request(method,path,**kw); r.raise_for_status(); return r.json()
        report['runtime']=req('GET','/agent/skills')['runtime']
        if a.reuse_index:
            previous=json.loads(a.reuse_index.read_text(encoding='utf-8'))
            report['documents']=previous['documents']; report['index_reused']=True
            collection=report['documents'][0]['collection_id']
            for doc in report['documents']:
                current=req('GET',f"/knowledge/documents/{doc['document_id']}")
                assert current['status']=='ready' and current['sha256']==doc['sha256']
        else:
            collection=req('POST','/knowledge/collections',json={'name':'Public synthetic evaluation 2026-10-07'})['collection_id']
            for src in sorted((root/'samples').glob('*.pdf')):
                start=time.perf_counter()
                with src.open('rb') as f: doc=req('POST',f'/knowledge/collections/{collection}/documents',files={'file':(src.name,f,'application/pdf')})
                while doc['status'] in {'queued','processing','parsing','embedding','indexing'}:
                    if time.perf_counter()-start>600: raise TimeoutError(src.name)
                    time.sleep(.5); doc=req('GET',f"/knowledge/documents/{doc['document_id']}")
                doc['sample_id']=src.stem; doc['ingest_seconds']=time.perf_counter()-start
                report['documents'].append(doc)
                save(out/'benchmark.json',report); print('INGEST',src.stem,doc['status'],flush=True)
                if doc['status']!='ready' or not doc.get('embedding_model'): raise RuntimeError('Ingestion did not complete with real embeddings: '+src.name)
        mapping={d['sample_id']:d['document_id'] for d in report['documents']}
        reverse={v:k for k,v in mapping.items()}
        modes=[('keyword',False),('vector',False),('hybrid',False),('hybrid',True)]
        for mode,rerank in modes:
            options={'mode':mode,'rerank':rerank,'query_variants':1,'neighbor_radius':0}
            req('POST','/knowledge/search',json={'query':cases[0]['question'],'collection_ids':[collection],'top_k':10,'retrieval_options':options})
            for case in cases:
                start=time.perf_counter()
                value=req('POST','/knowledge/search',json={'query':case['question'],'collection_ids':[collection],'top_k':10,'retrieval_options':options})
                row={'case_id':case['case_id'],'mode':mode+('+rerank' if rerank else ''),'seconds':time.perf_counter()-start,'response':value}
                for hit in value.get('hits',[]): hit['sample_id']=reverse.get(hit.get('document_id'))
                report['retrieval'].append(row); save(out/'benchmark.json',report)
            print('RETRIEVAL',mode,rerank,'complete',flush=True)
        for case in cases:
            conversation=req('POST','/agent/conversations',json={'title':case['case_id']})['conversation_id']
            payload={'conversation_id':conversation,'message':case['question'],'collection_ids':[collection],
                     'skill_id':'cross_document_audit' if case['category']=='audit' else 'document_qa',
                     'retrieval_options':{'mode':'hybrid','rerank':True,'query_variants':1,'neighbor_radius':0},
                     'budget':{'max_steps':8,'timeout_seconds':300,'max_input_tokens':120000,'max_output_tokens':16000,'max_cost_usd':5}}
            # The audit skill requires explicit selected documents; QA searches all 18.
            if case['category']=='audit': payload['document_ids']=[mapping[x] for x in case['relevant_documents']]
            start=time.perf_counter(); run=req('POST','/agent/runs',json=payload)
            approvals=[]
            while run['status'] not in {'completed','failed','cancelled'}:
                if run['status']=='waiting_approval':
                    call=run['pending_tool_call']; approvals.append({'name':call['name'],'approved':False})
                    # This evaluation asks for answers only; report writes are declined.
                    req('POST',f"/agent/runs/{run['run_id']}/approval",json={'call_id':call['call_id'],'approved':False})
                if time.perf_counter()-start>360:
                    req('POST',f"/agent/runs/{run['run_id']}/cancel")
                time.sleep(.25); run=req('GET',f"/agent/runs/{run['run_id']}")
            elapsed=time.perf_counter()-start
            response=c.get(f"/agent/runs/{run['run_id']}/events"); response.raise_for_status()
            (out/(case['case_id']+'.sse')).write_text(response.text,encoding='utf-8')
            report['runs'].append({'case_id':case['case_id'],'seconds':elapsed,'approvals':approvals,'run':run})
            save(out/'benchmark.json',report); print('AGENT',case['case_id'],run['status'],round(elapsed,2),flush=True)
        report['finished_at']=datetime.now(timezone.utc).isoformat(); save(out/'benchmark.json',report)
    print('BENCHMARK_COMPLETE',flush=True)

if __name__=='__main__': main()
