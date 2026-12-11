"""Offline original-image viewer, all samples, independently toggled layers."""
import json
from .render import write_png
from .lidar_projection import measure_vertices


def write_view(output, frames, visuals, rows):
    (output/'images').mkdir()
    for fid, frame in frames.items():
        write_png(output/'images'/f'{fid}.png',frame.image)
    data=[]
    for (sample,result),row in zip(visuals,rows):
        ref=sample['reference_2d'];frame=frames[row['frame_id']]
        clean=measure_vertices(sample['clean_cuboid']['vertices_xyz'],ref['bbox_xyxy'],ref['width'],ref['height'],frame.calibration)
        data.append(dict(**row,gt=ref['bbox_xyxy'],clean=clean.corners.tolist() if clean.corners is not None else None,
                         current=result.corners.tolist() if result.corners is not None else None,box=result.projected_box))
    payload=json.dumps(data,ensure_ascii=True,allow_nan=False).replace('<','\\u003c')
    (output/'report.html').write_text(HTML.replace('__DATA__',payload),encoding='utf-8')


HTML='''<!doctype html><meta charset="utf-8"><title>M44 — synthetic pilot</title>
<style>body{background:#111827;color:#eee;font:16px system-ui;margin:24px}select{max-width:95%;padding:8px}canvas{max-width:100%;background:#000}label{margin-right:18px}pre{white-space:pre-wrap}a{color:#93c5fd}</style>
<h1>M44 · KITTI clean / corrupted</h1>
<p>Consistency score = IoU. FLAG is a review cue, not confirmed natural error. Independent reprojection and natural recall: N/A.</p>
<p><a href="scores.csv">Export scores CSV</a> · <a href="synthetic_pilot.json">Evaluation</a> · <a href="threshold.json">Validation threshold</a></p>
<select id="object" aria-label="Frame and object"></select> <select id="sample" aria-label="Error and severity"></select>
<p><label><input id="gt" type="checkbox" checked>2D GT (green)</label><label><input id="clean" type="checkbox" checked>Clean (blue)</label><label><input id="current" type="checkbox" checked>Current (red)</label><label><input id="box" type="checkbox" checked>Envelope</label><button id="original">Original / overlay</button></p>
<canvas id="canvas"></canvas><pre id="details"></pre>
<script>
const rows=__DATA__,obj=document.querySelector('#object'),sel=document.querySelector('#sample'),canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d');
const edges=[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
let image=new Image(),original=false,serial=0;
for(const key of [...new Set(rows.map(r=>r.object_key))])obj.add(new Option(key,key));
function choose(){sel.replaceChildren();rows.forEach((r,i)=>{if(r.object_key===obj.value)sel.add(new Option(r.sample_id+' | '+r.status,i));});draw();}
function draw(){const r=rows[Number(sel.value)],ticket=++serial;image=new Image();image.onload=()=>{if(ticket!==serial)return;canvas.width=image.width;canvas.height=image.height;ctx.drawImage(image,0,0);ctx.lineWidth=2;
function box(b,color){if(!b)return;ctx.strokeStyle=color;ctx.strokeRect(b[0],b[1],b[2]-b[0],b[3]-b[1]);}
function wire(p,color){if(!p)return;ctx.strokeStyle=color;for(const [a,b] of edges){ctx.beginPath();ctx.moveTo(...p[a]);ctx.lineTo(...p[b]);ctx.stroke();}}
if(!original){if(document.querySelector('#gt').checked)box(r.gt,'#39ed70');if(document.querySelector('#clean').checked)wire(r.clean,'#409cff');if(document.querySelector('#current').checked)wire(r.current,'#ff4d60');if(document.querySelector('#box').checked)box(r.box,'#ffb347');}
};image.src='images/'+r.frame_id+'.png';document.querySelector('#details').textContent=JSON.stringify({frame:r.frame_id,object:r.object_id,sample:r.sample_id,split:r.split,status:r.status,reason:r.reason,consistency_score:r.iou,IoU:r.iou,boundary_deviation_px:r.mean_edge_error_px,center_distance_px:r.center_distance_px,threshold:r.threshold,severity:r.severity},null,2);}
obj.onchange=choose;sel.onchange=draw;document.querySelectorAll('input').forEach(e=>e.onchange=draw);document.querySelector('#original').onclick=()=>{original=!original;draw();};choose();
</script>'''
