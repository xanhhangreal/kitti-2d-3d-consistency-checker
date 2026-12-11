# SPDX-License-Identifier: MIT
"""Task-scoped immutable QC runs in the existing CVAT PostgreSQL database.

All annotation access is GET; source annotation and geometry are never updated.
"""
import json
from hashlib import sha256
from pathlib import PurePosixPath
import numpy as np
from django.db import transaction
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from cvat.apps.dataset_manager.task import get_task_data
from cvat.apps.engine.models import Task, Job, JobType, M44QCRun, M44QCReview
from cvat.apps.engine.media_io.frame_provider import TaskFrameProvider
from kitti_checker.labels import parse_cars,parse_p2
from kitti_checker.projection import camera_corners, EDGES
from kitti_checker.scoring import measure,classify
from kitti_checker.lidar_projection import measure_vertices,to_camera
from kitti_checker.cuboid_geometry import validate_cuboid
from kitti_checker.corruption_contract import validate_operations,replay_operations
from kitti_checker.synthetic_dataset import validate_source_path

CHECKER_VERSION='m44-ai2-remediation-v1'


def fingerprint(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def annotation_version(task):
    return fingerprint(get_task_data(task.pk))


def mapping(task):
    provider=TaskFrameProvider(task)
    jobs=list(Job.objects.filter(segment__task=task,type=JobType.ANNOTATION).select_related('segment'))
    result={}
    for image in task.require_data().images.all():
        fid=PurePosixPath(image.path).stem
        number=provider.get_rel_frame_number(image.frame)
        if number in task.data.deleted_frames:continue
        matches=[j for j in jobs if image.frame in j.segment.frame_set]
        if len(matches)!=1 or fid in result:raise ValueError('ambiguous frame/job mapping')
        result[fid]=dict(frame=number,job_id=matches[0].pk,width=image.width,height=image.height)
    return result


def compute(task,payload):
    if payload.get('schema_version')!=1 or payload.get('mode') not in ('velodyne_exact','kitti_camera'):
        raise ValueError('Unsupported QC schema/mode')
    threshold=payload.get('threshold')
    if type(threshold) not in (int,float) or not np.isfinite(threshold) or not 0<=threshold<=1:
        raise ValueError('Invalid threshold')
    sources=payload.get('frames')
    if not isinstance(sources,dict) or not 0<len(sources)<=1000:raise ValueError('Invalid frame sources')
    mapped=mapping(task);cars={};rows=[];seen=set();provider=TaskFrameProvider(task)
    for fid,source in sources.items():
        if fid not in mapped:raise ValueError(f'{fid}: not uniquely mapped to this task')
        cars[fid]={c.object_id:c for c in parse_cars(source['labels'])}
        parse_p2(source['calibration'])
        if payload['mode']=='velodyne_exact':
            if sha256(source['calibration'].encode()).hexdigest()!=source['hashes']['calibration_path']:
                raise ValueError('Calibration fingerprint mismatch')
            if sha256(source['labels'].encode()).hexdigest()!=source['hashes']['label_path']:
                raise ValueError('Label fingerprint mismatch')
            media=provider.get_frame(mapped[fid]['frame']).data
            raw=media.getvalue() if hasattr(media,'getvalue') else bytes(media)
            if sha256(raw).hexdigest()!=source['hashes']['image_path']:
                raise ValueError(f'{fid}: task image does not match dataset SHA-256')
    samples=payload.get('samples')
    if payload['mode']=='kitti_camera':
        samples=[dict(source=dict(frame_id=fid,object_id=oid),sample_id=f'{fid}-K{oid}-camera')
                 for fid,objects in cars.items() for oid in objects]
    elif payload.get('dataset_schema')!='m44.synthetic.kitti.v1' or not isinstance(samples,list) or not 0<len(samples)<=20000:
        raise ValueError('Invalid exact-vertex sample collection')
    anchors={}
    for sample in samples:
        fid=sample['source']['frame_id'];oid=sample['source']['object_id'];sid=sample['sample_id']
        if (type(oid) is not int or not isinstance(sid,str) or not sid.startswith(f'{fid}-K{oid}-')
                or fid not in sources or oid not in cars[fid] or sid in seen):raise ValueError('Invalid or duplicate sample identity')
        seen.add(sid);car=cars[fid][oid];mapping_row=mapped[fid];cal=sources[fid]['calibration']
        extra={}
        if payload['mode']=='velodyne_exact':
            if (sample['schema_version']!='m44.synthetic.kitti.v1' or sample['coordinate_frame']!='VELODYNE'
                    or sample['unit']!='meter' or type(sample['is_corrupted']) is not bool
                    or sample['source']['label_line_index']!=oid):raise ValueError('Invalid sample coordinate/identity contract')
            for key,mod,ext in [('image_path','image_2','png'),('lidar_path','velodyne','bin'),('calibration_path','calib','txt'),('label_path','label_2','txt')]:
                validate_source_path(sample['source'][key],key,mod,fid,ext)
            ref=sample['reference_2d']
            if ref['bbox_xyxy']!=list(car.bbox_2d) or (ref['width'],ref['height'])!=(mapping_row['width'],mapping_row['height']):
                raise ValueError('Reference bbox/image differs')
            if sample['quality']['occluded']!=car.occluded or sample['quality']['truncated']!=car.truncated:
                raise ValueError('Source quality differs')
            clean=validate_cuboid(sample['clean_cuboid']['vertices_xyz'])
            current=validate_cuboid(sample['corrupted_cuboid']['vertices_xyz'])
            validate_cuboid(sample['camera_cuboid']['vertices_xyz'])
            if not np.allclose(sample['camera_cuboid']['vertices_xyz'],camera_corners(car),atol=1e-8,rtol=0):
                raise ValueError('Camera anchor geometry differs')
            if not np.allclose(to_camera(clean,cal),camera_corners(car),rtol=0,atol=1e-8):raise ValueError('Clean geometry differs')
            if sample['is_corrupted']:
                ops=validate_operations(sample['corruption'],payload['seed'])
                if not np.allclose(replay_operations(clean,ops),current,rtol=0,atol=1e-8):raise ValueError('Error metadata/geometry mismatch')
            else:
                if sample['corruption'] is not None or not np.array_equal(clean,current):raise ValueError('Clean sample changed')
                if (fid,oid) in anchors:raise ValueError('Duplicate clean anchor')
                anchors[(fid,oid)]=sample
            m=measure_vertices(current,car.bbox_2d,mapping_row['width'],mapping_row['height'],cal)
            clean_m=measure_vertices(clean,car.bbox_2d,mapping_row['width'],mapping_row['height'],cal)
            extra=dict(sample=sample,vertices_xyz=current.tolist(),clean_vertices_xyz=clean.tolist(),
                       coordinate_frame='VELODYNE',unit='meter',clean_uv=clean_m.corners.tolist(),geometry_valid=m.geometry_valid)
        else:
            m=measure(car,parse_p2(cal),mapping_row['width'],mapping_row['height'])
        state,reason=classify(car,m,threshold)
        rows.append(dict(schema_version=1,task_id=task.pk,job_id=mapping_row['job_id'],frame=mapping_row['frame'],
                         frame_id=fid,object_id=oid,sample_id=sid,consistency_score=m.iou,status=state,
                         metrics=dict(iou=m.iou,mean_edge_error_px=m.mean_edge_error_px,edge_errors=m.edge_errors),
                         warning_reason=reason,calibration_reference=dict(frame_id=fid,sha256=sha256(cal.encode()).hexdigest()),
                         bbox=list(car.bbox_2d),projected_uv=m.corners.tolist() if m.corners is not None else None,
                         projection_valid=m.corners is not None,edges=EDGES,**extra))
    if payload['mode']=='velodyne_exact':
        for sample in samples:
            anchor=anchors.get((sample['source']['frame_id'],sample['source']['object_id']))
            if anchor is None:raise ValueError('Missing clean anchor')
            for key in ('source','reference_2d','quality','kitti_label','camera_cuboid','clean_cuboid','split'):
                if sample[key]!=anchor[key]:raise ValueError('Changed anchor reference: '+key)
    return rows


def response(run,task,request):
    if run is None:return None
    rows=run.rows
    for key in ('frame_id','object_id','sample_id'):
        if key in request.query_params:rows=[r for r in rows if str(r[key])==request.query_params[key]]
    return dict(schema_version=1,result_id=run.result_id,task_id=task.pk,mode=run.payload['mode'],
                source_annotation_version=run.source_annotation_version,stale=run.source_annotation_version!=annotation_version(task),
                created_at=run.created_date.isoformat(),checker_version=run.checker_version,
                threshold=run.payload['threshold'],rows=rows,payload=run.payload)


@transaction.atomic
def qc(task,request):
    if request.method=='GET':
        runs=M44QCRun.objects.filter(task=task)
        if request.query_params.get('result_id'):runs=runs.filter(result_id=request.query_params['result_id'])
        if request.query_params.get('qc_mode'):runs=runs.filter(payload__mode=request.query_params['qc_mode'])
        run=runs.order_by('-created_date','-id').first()
        return Response(dict(source_annotation_version=annotation_version(task),result=response(run,task,request)))
    Task.objects.select_for_update().get(pk=task.pk)
    expected=request.data.get('source_annotation_version')
    before=annotation_version(task)
    if expected!=before:return Response({'detail':'stale_source_annotation_version'},status=409)
    payload=request.data.get('payload',{})
    try:
        encoded=json.dumps(payload,allow_nan=False)
        if len(encoded)>64*1024*1024:raise ValueError('QC payload exceeds 64 MiB')
        rows=compute(task,payload)
        result_id=fingerprint(dict(task=task.pk,source=before,payload=payload,checker=CHECKER_VERSION))
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        raise ValidationError(str(exc)) from exc
    if annotation_version(task)!=before:return Response({'detail':'source_changed_during_qc'},status=409)
    run,created=M44QCRun.objects.get_or_create(task=task,result_id=result_id,defaults=dict(
        source_annotation_version=before,checker_version=CHECKER_VERSION,payload=payload,rows=rows,created_by=request.user))
    return Response(response(run,task,request),status=201 if created else 200)


@transaction.atomic
def review(task,request):
    """Separate reviewer-owned records, never annotation updates or natural truth."""
    run_id=request.query_params.get('result_id') if request.method=='GET' else request.data.get('result_id')
    runs=M44QCRun.objects.filter(task=task,payload__mode='velodyne_exact')
    if run_id:runs=runs.filter(result_id=run_id)
    run=runs.order_by('-created_date','-id').first()
    if run is None:return Response(None) if request.method=='GET' else Response({'detail':'Unknown exact run'},status=404)
    if request.method=='PUT':
        d=request.data
        if not any(r['sample_id']==d.get('sample_id') for r in run.rows):raise ValidationError('Sample not in frozen run')
        if (d.get('verdict') not in ('khớp','lệch rõ','chưa đủ căn cứ') or not isinstance(d.get('reason'),str)
                or not 1<=len(d['reason'].strip())<=2000 or type(d.get('confidence')) not in (int,float)
                or not np.isfinite(d['confidence']) or not 0<=d['confidence']<=1 or d.get('blind_attestation') is not True):
            raise ValidationError('Verdict, reason, finite confidence and blind attestation required')
        if run.source_annotation_version!=annotation_version(task):return Response({'detail':'stale_qc_run'},status=409)
        M44QCReview.objects.update_or_create(run=run,reviewer=request.user,sample_id=d['sample_id'],
            defaults=dict(verdict=d['verdict'],reason=d['reason'].strip(),confidence=d['confidence']))
    own=list(run.reviews.filter(reviewer=request.user).values('sample_id','verdict','reason','confidence','updated_date'))
    # Explicit allowlist: no score, alarm, clean reference, synthetic error or oracle metadata.
    fields=('task_id','job_id','frame','frame_id','object_id','sample_id','bbox','projected_uv','vertices_xyz','edges')
    return Response(dict(result_id=run.result_id,created_at=run.created_date.isoformat(),reviewer=request.user.get_username(),
        scope='synthetic QC review; not natural ground truth',stale=run.source_annotation_version!=annotation_version(task),
        rows=[{k:r[k] for k in fields} for r in run.rows],decisions=own))
