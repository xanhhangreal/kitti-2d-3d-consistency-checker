"""Prepare score-free KITTI media for independent LiDAR/image point annotation.

This exports original media only. It neither proposes points nor projects LiDAR
points onto pixels; reviewers must establish physical correspondences themselves.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from kitti_checker.dataset import _read_member


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_velodyne(root: Path, frame_id: str) -> bytes:
    member = f"training/velodyne/{frame_id}.bin"
    extracted = root / member
    if extracted.is_file():
        return extracted.read_bytes()
    with ZipFile(root / "data_object_velodyne.zip") as archive:
        return archive.read(member)


def prepare(manifest_path: Path, dataset: Path, out: Path, count: int) -> dict:
    if out.exists():
        raise ValueError("Use a new output directory; do not overwrite annotation evidence")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    frame_ids = manifest["frames"]
    if len(frame_ids) != len(set(frame_ids)) or not 1 <= count <= len(frame_ids):
        raise ValueError("Invalid frame cohort or selection size")
    # Fixed rank depends only on frame ID, never checker score or error label.
    selection = sorted(frame_ids, key=lambda fid: (sha256(f"M44-reprojection-v1:{fid}".encode()), fid))[:count]
    out.mkdir(parents=True)
    media = out / "media"
    media.mkdir()
    rows = []
    for frame_id in selection:
        image, _ = _read_member(dataset, "image_2", f"{frame_id}.png")
        calibration, _ = _read_member(dataset, "calib", f"{frame_id}.txt")
        points = read_velodyne(dataset, frame_id)
        if len(points) % 16:
            raise ValueError(f"{frame_id}: Velodyne .bin is not float32 XYZI records")
        for name, data in ((f"{frame_id}.png", image),
                           (f"{frame_id}.calib.txt", calibration),
                           (f"{frame_id}.bin", points)):
            (media / name).write_bytes(data)
        rows.append(dict(frame_id=frame_id, split=manifest["splits"][frame_id],
                         image_file=f"media/{frame_id}.png", image_sha256=sha256(image),
                         calib_file=f"media/{frame_id}.calib.txt", calib_sha256=sha256(calibration),
                         velodyne_file=f"media/{frame_id}.bin", velodyne_sha256=sha256(points),
                         lidar_point_count=len(points) // 16))
    with (out / "frame_manifest.csv").open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    template_fields = ["frame_id", "point_id", "raw_point_index", "xyz_velodyne",
                       "u_reference", "v_reference", "visibility", "confidence",
                       "annotator_id", "annotation_session", "reason"]
    for role in ("reviewer_a", "reviewer_b"):
        with (out / f"{role}_blank.csv").open("x", encoding="utf-8", newline="") as handle:
            csv.DictWriter(handle, fieldnames=template_fields).writeheader()
    result = dict(protocol="M44-independent-physical-points-v1", selected_frames=selection,
                  selection_rule="SHA-256(M44-reprojection-v1:<frame_id>) ascending; first N",
                  source_manifest_sha256=sha256(manifest_path.read_bytes()),
                  points_proposed=0, pixel_references_proposed=0,
                  accepted_correspondences=0, metrics=None)
    (out / "package_manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--count", type=int, default=8)
    args = parser.parse_args()
    print(json.dumps(prepare(args.manifest, args.dataset, args.out, args.count), indent=2))
