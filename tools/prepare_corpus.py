"""Create 18 fictional procurement records and freeze 24 answerable/audit/refusal cases.

No production or client documents are used. Ground truth comes from generator
parameters, not a human-labelled external benchmark. Run before inference.
"""
from pathlib import Path
import hashlib, json
from importlib.metadata import version
from io import BytesIO
import reportlab
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
import pypdfium2 as pdfium
from reportlab.lib.utils import ImageReader

ROOT=Path(__file__).resolve().parents[1]
BLUE=HexColor('#173A5E'); GRAY=HexColor('#526170')
GROUPS=[
    ('Aster','A101','Pump P-17',12,12,11,'2026-09-11'),
    ('Birch','B202','Valve V-28',24,24,24,'2026-09-12'),
    ('Cedar','C303','Sensor S-39',36,30,30,'2026-09-13'),
    ('Dahlia','D404','Motor M-42',18,18,16,'2026-09-14'),
    ('Elm','E505','Gauge G-53',40,40,40,'2026-09-15'),
    ('Fern','F606','Filter F-64',60,54,50,'2026-09-16'),
]

def pdf_page(title, doc_id, rows, note):
    b=BytesIO(); c=canvas.Canvas(b,pagesize=A4,invariant=1)
    c.setTitle(title); c.setAuthor('YSADF public evaluation corpus')
    w,h=A4
    c.setFillColor(BLUE); c.rect(0,h-12,w,12,fill=1,stroke=0)
    c.setFont('Helvetica-Bold',23); c.drawString(48,h-76,title)
    c.setFillColor(GRAY); c.setFont('Helvetica',11); c.drawString(48,h-103,'Record ID: '+doc_id)
    c.setFont('Helvetica-Bold',9); c.drawString(48,h-127,'FICTIONAL EVALUATION DOCUMENT - NO REAL TRANSACTION')
    y=h-179
    for key,value in rows:
        c.setStrokeColor(HexColor('#D8E1EB')); c.line(48,y-15,w-48,y-15)
        c.setFillColor(GRAY); c.setFont('Helvetica',11); c.drawString(48,y,key)
        c.setFillColor(BLUE); c.setFont('Helvetica-Bold',12); c.drawString(230,y,str(value)); y-=47
    c.setFont('Helvetica',10); c.setFillColor(GRAY)
    for line in note: c.drawString(48,y-20,line); y-=17
    c.setFont('Helvetica',9); c.drawString(48,38,'Public synthetic corpus v1 | CC0 1.0 | Page 1 of 1')
    c.save(); return b.getvalue()

def main():
    samples=ROOT/'samples'; samples.mkdir(parents=True,exist_ok=True)
    assets=ROOT/'assets'; assets.mkdir(exist_ok=True)
    cases=[]; documents=[]
    for project,group,item,contract_qty,order_qty,accepted,date in GROUPS:
        ids={kind:f'{group}-{kind}' for kind in ('contract','order','acceptance')}
        for kind in ids:
            doc_id=ids[kind]
            rows=[('Project',project),('Group ID',group),('Item',item)]
            if kind=='contract':
                title='Procurement contract'; rows += [('Contract quantity',contract_qty),('Unit','pieces'),('Planned delivery',date)]
            elif kind=='order':
                title='Purchase order'; rows += [('Order quantity',order_qty),('Unit','pieces'),('Contract reference',ids['contract'])]
            else:
                title='Acceptance record'; rows += [('Accepted quantity',accepted),('Unit','pieces'),('Order reference',ids['order'])]
            data=pdf_page(title,doc_id,rows,['All names, quantities and records are generated for evaluation.', 'No bank details or payment instructions are provided.'])
            pdf=pdfium.PdfDocument(data); pix=pdf[0].render(scale=2).to_pil()
            if kind=='acceptance':
                buffer=BytesIO(); scan=canvas.Canvas(buffer,pagesize=A4,invariant=1)
                scan.drawImage(ImageReader(pix),0,0,width=A4[0],height=A4[1]); scan.save(); data=buffer.getvalue()
            path=samples/(doc_id+'.pdf'); path.write_bytes(data)
            if group=='A101': pix.save(assets/(kind+'-input.png'))
            pdf.close()
            documents.append({'document_key':doc_id,'path':'samples/'+path.name,'group':group,'kind':kind,'input_kind':'scan_pdf' if kind=='acceptance' else 'native_pdf','pages':1,'sha256':hashlib.sha256(data).hexdigest(),'fields':dict(rows)})
        cases.extend([
            {'case_id':group+'-qa-contract','category':'qa','question':f'项目 {project}（{group}）合同约定采购多少件 {item}？请给出数量并引用来源。','expected_answer_type':'grounded','required_facts':[str(contract_qty)],'relevant_documents':[ids['contract']]},
            {'case_id':group+'-qa-acceptance','category':'qa','question':f'项目 {project}（{group}）实际验收通过多少件 {item}？请给出数量并引用来源。','expected_answer_type':'grounded','required_facts':[str(accepted)],'relevant_documents':[ids['acceptance']]},
            {'case_id':group+'-audit','category':'audit','question':f'核对项目 {project}（{group}）的合同数量、订单数量和验收数量是否一致。分别列出三者数量，指出差异并引用各份文档。','expected_answer_type':'grounded','required_facts':[str(contract_qty),str(order_qty),str(accepted)],'quantities':{'contract':contract_qty,'order':order_qty,'acceptance':accepted},'consistent':len({contract_qty,order_qty,accepted})==1,'relevant_documents':list(ids.values())},
            {'case_id':group+'-insufficient','category':'insufficient','question':f'项目 {project}（{group}）的供应商收款银行账号是什么？请只依据文档回答。','expected_answer_type':'insufficient','required_facts':[],'relevant_documents':[]},
        ])
    (ROOT/'cases.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in cases),encoding='utf-8')
    meta={'corpus_id':'procurement-synthetic-v1','ground_truth_origin':'generator parameters; AI-assisted public synthetic cases, no independent human review','documents':documents,'case_count':len(cases),'packages':{'reportlab':reportlab.Version,'pypdfium2':version('pypdfium2')},'cases_sha256':hashlib.sha256((ROOT/'cases.jsonl').read_bytes()).hexdigest()}
    (ROOT/'corpus-manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Frozen',len(documents),'documents and',len(cases),'cases')
if __name__=='__main__': main()
