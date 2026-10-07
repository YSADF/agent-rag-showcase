"""Warm real local models before measuring; no benchmark answers are supplied."""
import json,httpx
with httpx.Client(base_url='http://127.0.0.1:8011',timeout=240) as c:
    requests=[('/v1/embeddings',{'input':['Warmup document.']}),
              ('/v1/rerank',{'query':'warmup','documents':['Warmup document.'],'top_n':1}),
              ('/v1/chat/completions',{'messages':[{'role':'user','content':'Return a JSON object with ready equal to true.'}],'response_format':{'type':'json_object'},'max_tokens':50})]
    for path,body in requests:
        r=c.post(path,json=body);r.raise_for_status()
        if 'choices' in r.json(): json.loads(r.json()['choices'][0]['message']['content'])
        print(path,'ready')
