"""Loopback-only real-model adapter for the isolated public evaluation.

Qwen pooling/reranking follows the official Apache-2.0 model cards. This
deployment helper contains no application credentials or client documents.
"""
import os, time, threading
from pathlib import Path
import torch
from fastapi import FastAPI, HTTPException
from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer
from lmformatenforcer import JsonSchemaParser
from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn

torch.set_num_threads(4)
ROOT=Path(os.environ.get('SHOWCASE_MODEL_DIR','/root/autodl-tmp/showcase-runtime/models'))
NAMES={'chat':'Qwen2.5-7B-Instruct','embed':'Qwen3-Embedding-0.6B','rerank':'Qwen3-Reranker-0.6B'}
MODELS={}; TOKENS={}; LOCK=threading.RLock()
app=FastAPI()

def model(kind):
    if kind not in MODELS:
        p=ROOT/NAMES[kind]
        TOKENS[kind]=AutoTokenizer.from_pretrained(p,local_files_only=True,padding_side='left')
        cls=AutoModel if kind=='embed' else AutoModelForCausalLM
        MODELS[kind]=cls.from_pretrained(p,local_files_only=True,torch_dtype=torch.bfloat16,attn_implementation='sdpa').to('cuda:0').eval()
        print('LOADED',kind,torch.cuda.memory_allocated(),flush=True)
    return TOKENS[kind],MODELS[kind]

@app.get('/health')
def health():
    return {'real_models':True,'loaded':list(MODELS),'torch':torch.__version__,'cuda':torch.version.cuda,'device':torch.cuda.get_device_name(0),'dtype':'bfloat16','chat_max_input_tokens':12288,'chat_max_output_tokens':1536,'json_object_decoding':'lm-format-enforcer','embedding_query_instruction':False,'memory_allocated':torch.cuda.memory_allocated(),'peak_memory_allocated':torch.cuda.max_memory_allocated()}

@app.post('/v1/embeddings')
def embedding(body:dict):
    with LOCK,torch.inference_mode():
        tok,m=model('embed'); texts=body['input']; texts=[texts] if isinstance(texts,str) else texts
        vectors=[]; count=0
        for start in range(0,len(texts),4):
            batch=tok(texts[start:start+4],padding=True,truncation=True,max_length=4096,return_tensors='pt').to(m.device)
            count+=int(batch['attention_mask'].sum()); hidden=m(**batch).last_hidden_state[:,-1]
            vectors.extend(torch.nn.functional.normalize(hidden.float(),p=2,dim=1).cpu().tolist())
        return {'object':'list','model':NAMES['embed'],'data':[{'object':'embedding','index':i,'embedding':v} for i,v in enumerate(vectors)],'usage':{'prompt_tokens':count,'total_tokens':count}}

@app.post('/v1/rerank')
def rerank(body:dict):
    with LOCK,torch.inference_mode():
        tok,m=model('rerank'); query=body['query']; docs=body['documents']; scores=[]
        prefix='<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n'
        suffix='<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
        task='Retrieve document evidence needed to answer the question.'
        pre=tok.encode(prefix,add_special_tokens=False); post=tok.encode(suffix,add_special_tokens=False)
        for start in range(0,len(docs),4):
            rows=[]
            for d in docs[start:start+4]:
                mid=tok.encode(f'<Instruct>: {task}\n<Query>: {query}\n<Document>: {d}',add_special_tokens=False)[:4096-len(pre)-len(post)]
                rows.append({'input_ids':pre+mid+post})
            batch=tok.pad(rows,padding=True,return_tensors='pt').to(m.device)
            logits=m(**batch,logits_to_keep=1).logits[:,-1,:]
            pair=logits[:,[tok.convert_tokens_to_ids('no'),tok.convert_tokens_to_ids('yes')]].float()
            scores.extend(pair.softmax(-1)[:,1].cpu().tolist())
        ranked=sorted(range(len(scores)),key=lambda i:(-scores[i],i))[:body.get('top_n',len(scores))]
        return {'results':[{'index':i,'relevance_score':scores[i]} for i in ranked]}

@app.post('/v1/chat/completions')
def chat(body:dict):
    with LOCK,torch.inference_mode():
        tok,m=model('chat'); messages=body['messages']
        # The application already supplies the JSON contract; no canned answers.
        text=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        batch=tok(text,return_tensors='pt').to(m.device); n=batch.input_ids.shape[1]
        if n>12288: raise HTTPException(400,'context exceeds frozen 12288-token evaluation limit')
        limit=min(int(body.get('max_tokens',1536)),1536)
        options={}
        if body.get('response_format',{}).get('type')=='json_object':
            parser=JsonSchemaParser({'type':'object'})
            options['prefix_allowed_tokens_fn']=build_transformers_prefix_allowed_tokens_fn(tok,parser)
        out=m.generate(**batch,max_new_tokens=limit,do_sample=False,pad_token_id=tok.eos_token_id,**options)
        tail=out[0,n:]; content=tok.decode(tail,skip_special_tokens=True)
        return {'id':'local-'+str(time.time_ns()),'object':'chat.completion','model':NAMES['chat'],'choices':[{'index':0,'message':{'role':'assistant','content':content},'finish_reason':'length' if len(tail)==limit else 'stop'}],'usage':{'prompt_tokens':n,'completion_tokens':len(tail),'total_tokens':n+len(tail)}}

if __name__=='__main__':
    import uvicorn
    assert torch.cuda.is_available()
    x=torch.ones((32,32),device='cuda'); assert float((x@x)[0,0])==32
    uvicorn.run(app,host='127.0.0.1',port=8011)
