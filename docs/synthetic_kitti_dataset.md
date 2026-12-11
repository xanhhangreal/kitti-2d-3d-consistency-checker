# Synthetic KITTI Object cuboid error dataset

This module reads the real KITTI Object training image, label, calibration and Velodyne scan for each selected frame. It never edits those sources. Only the copy of the 3D cuboid vertices changes. No checker score, threshold or CVAT integration is modified.

## Commands

From the repository root, after installing `requirements.txt`:

```powershell
python -m integration.synthetic_kitti generate --dataset "C:/path/to/KITTI/object" --out outputs/synthetic_kitti_v1_reviewed --frames 40 --seed 42 --previews 20
python -m integration.synthetic_kitti validate --out outputs/synthetic_kitti_v1_reviewed
python -m integration.synthetic_kitti reproduce --out outputs/synthetic_kitti_v1_reviewed --sample-id 005238-K1-rotation-10
python -m integration.synthetic_kitti preview --out outputs/synthetic_kitti_v1_reviewed --sample-id 005238-K1-rotation-10
```

`reproduce` rebuilds the sample from original KITTI inputs, the manifest seed and the sample ID; it does not need the saved sample file. Re-run `generate` with identical input, seed and frame count in a **new** output folder for the same dataset. Existing output folders are refused to avoid overwriting reviews. Source file paths in samples are relative to the KITTI root stored in `manifest.json`. ZIP references use `archive.zip!/member`.

The `clean/` and `corrupted/` JSON files are also streamed in `samples.jsonl`; each record is self-contained metadata plus vertex arrays, not a copy of source media. `previews/` shows genuine camera pixels and a bird's-eye crop of genuine Velodyne points. Blue denotes the clean cuboid, red the corrupted one, green the KITTI 2D box. Generate any individual sample preview on demand with `preview`; it refuses to overwrite an existing image. All records in a frame share one train/validation/test split. The test split is reserved for final evaluation, not threshold selection.

The current pilot's source is the user's local KITTI Object training ZIPs. Frame selection is seeded random sampling from the intersection of all four modalities. Some selected frames may have no Car; the validation report distinguishes selected frames from frames with Car records. The actual frame/object/sample counts and quality strata are in `dataset_statistics.json`; integrity and replay checks are in `validation_report.json`. KITTI labels are used as anchors, not independent human-verified geometric truth. Point-cloud agreement is visual audit evidence, not an asserted per-object metric.

## Handoff to AI 2

Read `manifest.json`, then `samples.jsonl`; join only on `(frame_id, object_id)`. Consume `reference_2d.bbox_xyxy` and authoritative `corrupted_cuboid.vertices_xyz` with `coordinate_frame=VELODYNE`; transform using the same frame's calibration when projection is needed. `projection.valid=false` is retained with a reason, not silently dropped. Never tune thresholds on `split=test`. The dataset does not claim any checker detection rate.

## Reviewed pilot (seed 42)

Use the reviewed output only. The earlier pilot accidentally repeated positive translations
instead of applying negative ones. Sample IDs overlap between runs; do not combine them.
Reviewed samples.jsonl SHA-256: `b399f9d78ea4d1267065a70c1accc9f41188b5b391a7c5a56dbf47c12a932539`.

40 selected frames (24 train, 8 validation, 8 test); 36 contain Cars. The 136 distinct
source lines produce 136 clean and 8,976 corrupted records: 3,264 translation, 2,584
dimension, 1,632 rotation, 816 vertical and 680 compound. Each signed single-axis
severity occurs once per anchor. Quality groups: 58 easy, 15 truncated, 62 occluded,
1 unknown occlusion. Truncation takes priority; both raw fields remain available.
Maximum round-trip coordinate differences: 2.132e-14 m and 9.095e-13 pixels.
Two records (000244-K2-translation-03 and 007121-K2-translation-03) retain
corner_depth_le_0.01_m after a -1 m X shift. All 9,112 records and their JSON shards
matched regeneration from source. See dataset_statistics.json for each signed severity.
