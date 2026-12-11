"""Two independent reviewers + explicit adjudication; never synthesize truth."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZipFile
import cv2
import numpy as np
from .lidar_qc import REVIEW_ID_FIELDS

VERDICTS=('khớp','lệch rõ','chưa đủ căn cứ')


def digest(raw):return hashlib.sha256(raw).hexdigest()


def prepare(original,dataset,out):
    if out.exists():raise ValueError('Use a new package directory')
    paired=original/'lidar-qc-review-paired-abc/review.csv'
    cases=list(csv.DictReader(paired.open(encoding='utf-8-sig')))
    if len(cases)!=110 or any(not c['cuboid_id'] or not c['object_id'] for c in cases):raise ValueError('Expected original 110 paired cases')
    out.mkdir(parents=True);(out/'images').mkdir();(out/'lidar').mkdir()
    demo=original/'lidar-labeling-demo';packets={};annotations={};hashes={};scan_cache={};frame_cache={}
    for batch in ('A','B','C'):
        path=original/'lidar-qc-native-abc'/f'cvat-review-{batch}.json'
        packets[batch]={f['frameId']:f for f in json.loads(path.read_text())['frames']}
        ann_path=demo/f'M44-LiDAR-{batch}-annotations{ "-job19" if batch=="C" else ""}.zip'
        hashes[ann_path.name]=digest(ann_path.read_bytes())
        with ZipFile(ann_path) as archive:
            payload=json.loads(archive.read('annotations/default.json'))
            annotations[batch]={x['id']:x for x in payload['items']}
    data=[]
    with ZipFile(dataset/'data_object_velodyne.zip') as scans:
        for c in cases:
            identity={k:c[k] for k in REVIEW_ID_FIELDS};fid=c['frame_id'];batch=c['batch']
            if c.get('verdict','').strip():raise ValueError('Original paired package already has verdicts; preserve and inspect')
            f=packets[batch][fid]
            projection=next(x for x in f['projections'] if x['id']==c['cuboid_id'])
            bbox=next(x for x in f['bboxes'] if x['id']==c['object_id'])
            annotation=next(x for x in annotations[batch][fid]['annotations'] if 'D'+str(x['id'])==c['cuboid_id'])
            if fid not in frame_cache:
                source=original/'lidar-qc-review-paired-abc/images'/f'{fid}.png'
                shutil.copyfile(source,out/'images'/source.name);frame_cache[fid]=digest(source.read_bytes())
            if fid not in scan_cache:
                raw=scans.read(f'training/velodyne/{fid}.bin')
                scan_cache[fid]=(np.frombuffer(raw,dtype='<f4').reshape(-1,4),digest(raw))
            points,scan_hash=scan_cache[fid];center=np.asarray(annotation['position'])
            # True LiDAR XY/Z views; no checker flags, scores or predicted verdicts.
            view=np.zeros((400,800,3),np.uint8)
            nearby=points[np.max(abs(points[:,:3]-center),axis=1)<10,:3]
            for axes,offset in [((0,1),0),((0,2),400)]:
                xy=np.rint((nearby[:,axes]-center[list(axes)])*18+[200,200]).astype(int)
                valid=((xy>=0)&(xy<400)).all(axis=1);xy=xy[valid]
                view[399-xy[:,1],offset+xy[:,0]]=(190,190,190)
            lidar_file=f"lidar/{c['case_id']}.png";cv2.imwrite(str(out/lidar_file),view)
            data.append(dict(**identity,source_annotation=annotation,camera_image=f'images/{fid}.png',
                lidar_view=lidar_file,lidar_view_axes=['X/Y','X/Z'],projected_cuboid=projection['lines'],reference_bbox=bbox['box'],
                provenance=dict(image_sha256=frame_cache[fid],scan_sha256=scan_hash,source_annotation_archives=hashes),
                reviewer_input=dict(verdict='',reason='',confidence=None,reviewer_id='',blind_attestation=False,adjudication_status='pending')))
    raw=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
    packet=dict(schema_version='m44.natural.blind.v2',packet_id=digest(raw),cases=data,
                protocol='Two independent reviewers; no scores/alarms; retain submissions; third-party adjudication of conflicts')
    (out/'packet.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2),encoding='utf-8',newline='\n')
    html=HTML.replace('__PACKET__',json.dumps(packet,ensure_ascii=True).replace('<','\\u003c'))
    (out/'review.html').write_text(html,encoding='utf-8',newline='\n')
    for role in ('reviewer-1','reviewer-2'):
        template=dict(packet_id=packet['packet_id'],reviewer_id='',role=role,blind_attestation=False,
                      decisions=[dict(case_id=c['case_id'],verdict='',reason='',confidence=None) for c in data])
        (out/f'{role}-template.json').write_text(json.dumps(template,indent=2),encoding='utf-8')
    return packet


def adjudicate(packet,submissions,adjudications):
    expected={c['case_id'] for c in packet['cases']};by_reviewer={}
    for submission in submissions:
        reviewer=submission.get('reviewer_id','').strip()
        if not reviewer or reviewer in by_reviewer or submission.get('packet_id')!=packet['packet_id'] or submission.get('blind_attestation') is not True:
            raise ValueError('Unique real reviewer identity, matching packet and blind attestation required')
        decisions={}
        for d in submission['decisions']:
            if d['case_id'] not in expected or d['case_id'] in decisions:raise ValueError('Unexpected/duplicate case')
            if not d['verdict']:continue
            if d['verdict'] not in VERDICTS or not d['reason'].strip() or type(d['confidence']) not in (int,float) or not 0<=d['confidence']<=1:
                raise ValueError('Invalid verdict/reason/confidence')
            decisions[d['case_id']]=d
        by_reviewer[reviewer]=decisions
    if len(by_reviewer)>2:raise ValueError('Exactly two independent source reviews supported')
    accepted={};disagreements=[];pending=[]
    resolution={}
    for item in adjudications:
        if item['case_id'] in resolution or item['case_id'] not in expected:raise ValueError('Unexpected/duplicate adjudication')
        if item['packet_id']!=packet['packet_id'] or not item['adjudicator_id'] or item['adjudicator_id'] in by_reviewer:
            raise ValueError('Independent adjudicator and packet provenance required')
        if item['review_status']!='accepted' or item['verdict'] not in VERDICTS or not item['reason'].strip():
            raise ValueError('Invalid adjudication')
        resolution[item['case_id']]=item
    for case in sorted(expected):
        decisions=[v.get(case) for v in by_reviewer.values()]
        if len(decisions)!=2 or any(d is None for d in decisions):pending.append(case);continue
        if decisions[0]['verdict']==decisions[1]['verdict']:
            accepted[case]=dict(verdict=decisions[0]['verdict'],reason=' | '.join(d['reason'] for d in decisions),
                                reviewer=' + '.join(by_reviewer),review_status='accepted',provenance='two_blind_reviews_agree')
        else:
            disagreements.append(case)
            if case in resolution:
                d=resolution[case];accepted[case]=dict(verdict=d['verdict'],reason=d['reason'],reviewer=d['adjudicator_id'],review_status='accepted',provenance='adjudicated_conflict')
            else:pending.append(case)
    return dict(packet_id=packet['packet_id'],confirmed=accepted,pending=pending,disagreements=disagreements,
                natural_metrics=None,reason='Run existing natural evaluator only after independently reviewed complete cohort')


HTML='''<!doctype html><meta charset="utf-8"><title>M44 blind paired review</title>
<style>body{font:16px system-ui;max-width:1280px;margin:25px auto}canvas,img{max-width:100%}label{display:block;margin:10px}textarea{width:95%}</style>
<h1>M44 independent paired review</h1><p>No checker scores or alarms are provided. Work independently; do not consult another reviewer.</p>
<label>Your real reviewer ID <input id="reviewer"></label><label><input id="blind" type="checkbox">I have not consulted checker scores or another reviewer's decisions</label>
<select id="case"></select><canvas id="camera"></canvas><p>LiDAR: XY (left), XZ (right), 20 m crop about source cuboid center</p><img id="lidar">
<details><summary>Source annotation and provenance</summary><pre id="source"></pre></details>
<label>Verdict <select id="verdict"><option value="">Pending</option><option>khớp</option><option>lệch rõ</option><option>chưa đủ căn cứ</option></select></label>
<label>Reason <textarea id="reason"></textarea></label><label>Confidence 0–1 <input id="confidence" type="number" min="0" max="1" step="0.05"></label>
<button id="save">Keep this decision</button><button id="export">Export own review</button><p id="message"></p>
<script>const packet=__PACKET__,decisions={},sel=document.querySelector('#case');
for(const c of packet.cases)sel.add(new Option(c.case_id,c.case_id));
function show(){const c=packet.cases.find(x=>x.case_id===sel.value),d=decisions[c.case_id]||{};const im=new Image();im.onload=()=>{const cv=document.querySelector('#camera');cv.width=im.width;cv.height=im.height;const ctx=cv.getContext('2d');ctx.drawImage(im,0,0);ctx.lineWidth=2;const b=c.reference_bbox;ctx.strokeStyle='#00ee40';ctx.strokeRect(b[0],b[1],b[2]-b[0],b[3]-b[1]);ctx.strokeStyle='#409cff';for(const [a,b] of c.projected_cuboid){ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();}};im.src=c.camera_image;document.querySelector('#lidar').src=c.lidar_view;document.querySelector('#source').textContent=JSON.stringify({identity:c.case_id,frame:c.frame_id,object:c.object_id,annotation:c.source_annotation,provenance:c.provenance},null,2);for(const k of ['verdict','reason','confidence'])document.querySelector('#'+k).value=d[k]??'';}
sel.onchange=show;document.querySelector('#save').onclick=()=>{const v=document.querySelector('#verdict').value,r=document.querySelector('#reason').value,c=document.querySelector('#confidence').value;if(!v||!r.trim()||c===''||Number(c)<0||Number(c)>1){document.querySelector('#message').textContent='Complete verdict, reason and confidence.';return;}decisions[sel.value]={case_id:sel.value,verdict:v,reason:r,confidence:Number(c)};document.querySelector('#message').textContent='Decision kept in this tab; export before closing.';};
document.querySelector('#export').onclick=()=>{const reviewer_id=document.querySelector('#reviewer').value.trim(),blind_attestation=document.querySelector('#blind').checked;if(!reviewer_id||!blind_attestation){document.querySelector('#message').textContent='Reviewer ID and blind attestation required.';return;}const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({packet_id:packet.packet_id,reviewer_id,blind_attestation,decisions:Object.values(decisions)},null,2)],{type:'application/json'}));a.download='independent-review.json';a.click();URL.revokeObjectURL(a.href);};show();</script>'''


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    make=sub.add_parser('prepare');make.add_argument('--original-outputs',type=Path,required=True);make.add_argument('--dataset',type=Path,required=True);make.add_argument('--out',type=Path,required=True)
    check=sub.add_parser('adjudicate');check.add_argument('--packet',type=Path,required=True);check.add_argument('--review',type=Path,action='append',default=[]);check.add_argument('--adjudications',type=Path);check.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.command=='prepare':
        packet=prepare(a.original_outputs,a.dataset,a.out);print(json.dumps(dict(cases=len(packet['cases']),packet_id=packet['packet_id'],natural_metrics=None)))
    else:
        packet=json.loads(a.packet.read_text());result=adjudicate(packet,[json.loads(p.read_text()) for p in a.review],json.loads(a.adjudications.read_text()) if a.adjudications else [])
        with a.out.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
        # Export the same identity contract consumed by lidar_review_eval. Pending
        # cases remain blank; incomplete input therefore cannot publish metrics.
        with a.out.with_suffix('.csv').open('x',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=[*REVIEW_ID_FIELDS,'verdict','reason','reviewer']);writer.writeheader()
            for case in packet['cases']:
                decision=result['confirmed'].get(case['case_id'],{})
                writer.writerow({**{key:case[key] for key in REVIEW_ID_FIELDS},
                                 **{key:decision.get(key,'') for key in ('verdict','reason','reviewer')}})
