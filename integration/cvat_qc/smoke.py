"""Seed and verify ONLY the unique isolated remediation project (never 8080)."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import time
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode

PROJECT='m44-ai2-remediation-20261211'
BASE='http://127.0.0.1:18081/api'


class Client:
    def __init__(self):self.token=None
    def request(self,path,method='GET',data=None,raw=None,content_type='application/json',expected=(200,201,202)):
        headers={'Content-Type':content_type}
        if self.token:headers['Authorization']='Token '+self.token
        body=json.dumps(data,allow_nan=False).encode() if data is not None else raw
        try:
            with urlopen(Request(BASE+path,data=body,headers=headers,method=method),timeout=180) as r:
                status=r.status;body=r.read()
        except HTTPError as r:status=r.code;body=r.read()
        if status not in expected:raise AssertionError(f'{method} {path}: HTTP {status}: {body[:1200]!r}')
        try:return status,json.loads(body)
        except ValueError:return status,body.decode()


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--packet',type=Path,required=True);p.add_argument('--resume-from',type=Path);a=p.parse_args()
    a.out.mkdir(exist_ok=False,parents=True)
    state=json.loads(subprocess.check_output(['docker','inspect',PROJECT+'-cvat_server-1']))[0]
    assert state['Config']['Labels']['com.docker.compose.project']==PROJECT
    assert all(m.get('Name','').startswith(PROJECT+'_') for m in state['Mounts'] if m['Type']=='volume')
    credentials=(json.loads((a.resume_from/'qa-credentials.json').read_text()) if a.resume_from else
                 dict(username='m44_remediation_qa',password=secrets.token_urlsafe(24)))
    (a.out/'qa-credentials.json').write_text(json.dumps(credentials),encoding='utf-8')
    script="from django.contrib.auth import get_user_model\nu=get_user_model().objects.create_superuser("+repr(credentials['username'])+",'qa@example.invalid',"+repr(credentials['password'])+")\n"
    if not a.resume_from:
        completed=subprocess.run(['docker','exec','-i',PROJECT+'-cvat_server-1','python','manage.py','shell'],input=script.encode(),capture_output=True)
        if completed.returncode:raise RuntimeError(completed.stderr.decode()[-1500:])
    client=Client();_,auth=client.request('/auth/login',method='POST',data=credentials);client.token=auth['key']
    tasks=json.loads((a.resume_from/'tasks.json').read_text()) if a.resume_from else []
    for number in (() if a.resume_from else (1,2)):
        _,task=client.request('/tasks',method='POST',data=dict(name=f'M44 exact-vertex QA {number}',labels=[dict(name='Car')]))
        task_id=task['id'];tasks.append(task_id)
        boundary='M44'+secrets.token_hex(12);zip_data=(a.packet.parent/'task-images.zip').read_bytes()
        raw=(f'--{boundary}\r\nContent-Disposition: form-data; name="image_quality"\r\n\r\n100\r\n'
             f'--{boundary}\r\nContent-Disposition: form-data; name="client_files[0]"; filename="images.zip"\r\nContent-Type: application/zip\r\n\r\n').encode()+zip_data+f'\r\n--{boundary}--\r\n'.encode()
        _,response=client.request(f'/tasks/{task_id}/data',method='POST',raw=raw,content_type='multipart/form-data; boundary='+boundary)
        rq=response['rq_id']
        for _ in range(60):
            _,status=client.request('/requests/'+rq)
            if status['status']=='finished':break
            if status['status']=='failed':raise RuntimeError(status)
            time.sleep(1)
        else:raise TimeoutError('Task preparation did not complete')
    (a.out/'tasks.json').write_text(json.dumps(tasks))
    task=tasks[0];path=f'/tasks/{task}/m44-qc';_,annotation=client.request(f'/tasks/{task}/annotations');before=digest(annotation)
    _,initial=client.request(path)
    payload=json.loads(a.packet.read_text());body=dict(payload=payload,source_annotation_version=initial['source_annotation_version'])
    status,saved=client.request(path,'POST',body,expected=(200,201) if a.resume_from else (201,));assert len(saved['rows'])==len(payload['samples'])
    assert all(r['task_id']==task and len(r['vertices_xyz'])==8 and len(r['edges'])==12 for r in saved['rows'])
    inputs={s['sample_id']:s for s in payload['samples']}
    assert all(r['vertices_xyz']==inputs[r['sample_id']]['corrupted_cuboid']['vertices_xyz'] for r in saved['rows'])
    invalid=[r for r in saved['rows'] if not r['projection_valid']];assert len(invalid)==1 and invalid[0]['status']=='REVIEW'
    _,duplicate=client.request(path,'POST',body,expected=(200,));assert duplicate['result_id']==saved['result_id']
    _,restored=client.request(path+'?'+urlencode(dict(qc_mode='velodyne_exact')));assert restored['result']['rows']==saved['rows']
    _,filtered=client.request(path+'?'+urlencode(dict(qc_mode='velodyne_exact',frame_id='007121',object_id=2)))
    assert len(filtered['result']['rows'])==67 and all(r['frame_id']=='007121' and r['object_id']==2 for r in filtered['result']['rows'])
    client.request(path,'POST',dict(body,source_annotation_version='0'*64),expected=(409,))
    for mutation in ('schema','duplicate','mapping','vertices','operations','calibration','image'):
        bad=copy.deepcopy(payload)
        if mutation=='schema':bad['schema_version']=999
        if mutation=='duplicate':bad['samples'].append(bad['samples'][0])
        if mutation=='mapping':bad['samples'][0]['source']['frame_id']='999999'
        if mutation=='vertices':bad['samples'][0]['corrupted_cuboid']['vertices_xyz'][0][0]+=.2
        if mutation=='operations':bad['samples'][1]['corruption']['operations']=[{}]
        if mutation=='calibration':bad['frames']['005238']['calibration']+='\n# changed'
        if mutation=='image':bad['frames']['005238']['hashes']['image_path']='0'*64
        client.request(path,'POST',dict(payload=bad,source_annotation_version=initial['source_annotation_version']),expected=(400,))
    anonymous=Client();anonymous.request(path,expected=(401,403))
    camera=dict(schema_version=1,mode='kitti_camera',threshold=.85,
                frames={fid:dict(labels=x['labels'],calibration=x['calibration']) for fid,x in payload['frames'].items()})
    _,camera_saved=client.request(path,'POST',dict(payload=camera,source_annotation_version=initial['source_annotation_version']),expected=(200,201) if a.resume_from else (201,))
    _,camera_read=client.request(path+'?qc_mode=kitti_camera');assert camera_read['result']['rows']==camera_saved['rows']
    # Export/reload exact payload is idempotent, not another lossy geometry conversion.
    client.request(path,'POST',dict(payload=restored['result']['payload'],source_annotation_version=initial['source_annotation_version']),expected=(200,))
    _,after=client.request(f'/tasks/{task}/annotations');assert before==digest(after)
    report=dict(task_ids=tasks,exact_samples=len(saved['rows']),exact_vertex_max_error_m=0,invalid_retained=len(invalid),
                checks=dict(save_read=True,duplicate_idempotence=True,frame_object_filter=True,invalid_schema_rejected=True,
                            invalid_mapping_rejected=True,invalid_geometry_rejected=True,invalid_metadata_rejected=True,
                            stale_version_rejected=True,calibration_hash_verified=True,image_hash_verified=True,
                            anonymous_denied=True,camera_results_persisted=True,export_reload=True),
                annotation_sha256_before=before,annotation_sha256_after=digest(after),result_id=saved['result_id'],
                source_annotation_version=initial['source_annotation_version'],
                browser_reload='pending',browser_navigation='pending')
    (a.out/'api-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8',newline='\n')
    (a.out/'saved-exact.json').write_text(json.dumps(saved),encoding='utf-8',newline='\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
