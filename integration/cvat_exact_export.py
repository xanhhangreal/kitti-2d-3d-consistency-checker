"""Export verified exact-vertex samples for a native CVAT read-only QC panel."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
from kitti_checker.verified_dataset import load_verified_dataset,read_reference


def export(folder,out,frames=None):
    if out.exists():raise ValueError('Use a new output directory')
    manifest,samples,digest,source_frames,hashes=load_verified_dataset(folder)
    selected=set(frames or source_frames)
    if not selected or not selected<=set(source_frames):raise ValueError('Unknown or empty selected frames')
    out.mkdir(parents=True)
    rows=[s for s in samples if s['source']['frame_id'] in selected]
    packet=dict(schema_version=1,mode='velodyne_exact',dataset_schema=manifest['schema_version'],
                dataset_sha256=digest,seed=manifest['seed'],threshold=.85,
                threshold_policy='historical sensitivity comparator, not production approval',
                frames={fid:dict(calibration=source_frames[fid].calibration,labels=source_frames[fid].labels,
                                hashes=hashes[fid]) for fid in sorted(selected)},samples=rows)
    (out/'exact-vertices.json').write_text(json.dumps(packet,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    with ZipFile(out/'task-images.zip','x') as archive:
        for fid in sorted(selected):
            sample=next(s for s in rows if s['source']['frame_id']==fid)
            archive.writestr(fid+'.png',read_reference(Path(manifest['dataset_root']),sample['source']['image_path']))
    print(json.dumps(dict(frames=len(selected),samples=len(rows),exact_vertex_error_m=0,coordinate_frame='VELODYNE')))
    return packet


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frames',nargs='+')
    a=p.parse_args();export(a.input,a.out,a.frames)
