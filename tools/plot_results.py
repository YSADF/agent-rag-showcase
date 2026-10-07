"""Render measured results with ReportLab charts; values are read from scores."""
import json
from io import BytesIO
from pathlib import Path
from reportlab.graphics.shapes import Drawing,String
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics import renderPDF
from reportlab.lib.colors import HexColor
import pypdfium2

ROOT=Path(__file__).resolve().parents[1]
load=lambda name:json.loads((ROOT/'artifacts'/name/'scores.json').read_text(encoding='utf-8'))
current=load('gpu-20261007'); baseline=load('baseline-unconstrained')
d=Drawing(960,390)
d.add(String(30,355,'Real-model evaluation | RTX 5090 | 2026-10-07',fontName='Helvetica-Bold',fontSize=22,fillColor=HexColor('#173A5E')))
d.add(String(30,328,'18 synthetic documents / 24 questions / local Qwen models',fontSize=12,fillColor=HexColor('#526170')))

def chart(x,width,data,names,maximum,step,title,formatter):
    b=VerticalBarChart();b.x=x;b.y=88;b.width=width;b.height=178
    b.data=[data];b.categoryAxis.categoryNames=names
    b.valueAxis.valueMin=0;b.valueAxis.valueMax=maximum;b.valueAxis.valueStep=step
    b.valueAxis.labels.fontSize=10;b.categoryAxis.labels.fontSize=11
    b.valueAxis.visibleGrid=True;b.valueAxis.gridStrokeColor=HexColor('#DFE6EE')
    b.bars[0].fillColor=HexColor('#167D8D');b.bars[0].strokeColor=None
    b.barLabelFormat=formatter;b.barLabels.fontSize=12;b.barLabels.nudge=9
    d.add(b);d.add(String(x,293,title,fontName='Helvetica-Bold',fontSize=15,fillColor=HexColor('#173A5E')))

chart(55,300,[baseline['runs']['completed'],current['runs']['completed']],['Prompt only','JSON constrained'],24,6,'Completed tasks (out of 24)','%.0f')
chart(445,470,[v['mrr_at_10_chunks'] for v in current['retrieval'].values()],['Keyword','Vector','Hybrid','+ Rerank'],1,.25,'Retrieval MRR@10 (18 answerable queries)','%.3f')
d.add(String(30,35,'Completion and valid citation IDs do not guarantee correct factual attribution.',fontSize=12,fillColor=HexColor('#526170')))
pdf=renderPDF.drawToString(d);doc=pypdfium2.PdfDocument(pdf)
(ROOT/'assets').mkdir(exist_ok=True);doc[0].render(scale=2).to_pil().save(ROOT/'assets/evaluation.png');doc.close()
