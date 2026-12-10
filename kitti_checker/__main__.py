import argparse
from pathlib import Path
from zipfile import BadZipFile

from .batch_scan import scan_batch
from .dataset import load_frame
from .evaluation import prepare_sample, read_splits, run_evaluation, run_stress
from .labels import parse_cars, parse_p2
from .pilot import write_pilot
from .reference import verify_projection
from .render import write_blind_review
from .tracking import export_sequence
from .tracking_eval import Settings, evaluate_tracking
from .tracking_review import prepare_tracking_review


def dataset_root(root: Path, tracking: bool) -> Path:
    image_folder, archive, child = (("image_02", "data_tracking_image_2.zip", "Tracking") if tracking else
                                    ("image_2", "data_object_image_2.zip", "object"))
    if (root / child).is_dir() and not (root / archive).is_file() and not (root / "training" / image_folder).is_dir():
        return root / child
    return root


def main() -> None:
    parser = argparse.ArgumentParser(description="Offline KITTI Object and Tracking consistency checker")
    parser.add_argument("--dataset", type=Path, default=Path("../6. Dataset/KITTI"))
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("inspect", "Validate and inspect a training frame"),
        ("verify", "Compare all Car corners against the KITTI devkit equations"),
        ("review", "Export a blind review with individually toggleable overlays"),
        ("check", "Export the 2D/3D overlay and scores for one frame"),
        ("stress", "Inject one change at a time into independently reviewed clean pairs"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--frame", default="000008")
        if name != "inspect":
            command.add_argument("--out", type=Path)
        if name in ("check", "stress"):
            command.add_argument("--threshold", type=float, help="Calibrated IoU threshold in [0, 1]")
    sample = commands.add_parser("sample", help="Sample frames and prepare blind reviews before scoring")
    sample.add_argument("--calibration", type=int, required=True)
    sample.add_argument("--evaluation", type=int, required=True)
    sample.add_argument("--seed", type=int, required=True)
    sample.add_argument("--out", type=Path, default=Path("outputs/batch"))
    sample.add_argument("--exclude-batch", type=Path, action="append", default=[],
                        help="Exclude frames in a prior batch's splits.csv (repeatable)")
    evaluate = commands.add_parser("evaluate", help="Fit a threshold on the calibration split and evaluate")
    evaluate.add_argument("--batch", type=Path, default=Path("outputs/batch"))
    scan = commands.add_parser("scan", help="Scan a batch and export flagged images for CVAT QC")
    selection = scan.add_mutually_exclusive_group(required=True)
    selection.add_argument("--frames", nargs="+", metavar="ID", help="Six-digit KITTI frame IDs")
    selection.add_argument("--manifest", type=Path, help="Split manifest containing the frames to scan")
    scan.add_argument("--threshold", type=float, required=True, help="Operational IoU threshold in [0, 1]")
    scan.add_argument("--out", type=Path, required=True, help="New directory for CSV and CVAT output")
    track = commands.add_parser("track", help="Inspect a KITTI Tracking sequence and find temporal QC events")
    track.add_argument("--sequence", required=True, help="Four-digit KITTI Tracking sequence ID")
    track.add_argument("--track-id", type=int, help="Only export this Car track (default: all Car tracks)")
    track.add_argument("--jump", type=float, default=0.20, help="Operating jump threshold as a bbox fraction")
    track.add_argument("--drift", type=float, default=0.15, help="Operating sustained threshold as a bbox fraction")
    track.add_argument("--sustained-frames", type=int, default=3, help="Minimum length of a sustained event")
    track.add_argument("--out", type=Path, required=True, help="New directory for the tracking report and viewer")
    track_review = commands.add_parser("track-review", help="Sample and export blind KITTI Tracking clips")
    track_review.add_argument("--sequence", action="append", required=True, help="Four-digit sequence ID (repeatable)")
    track_review.add_argument("--per-sequence", type=int, default=3, help="Number of clips per sequence")
    track_review.add_argument("--clip-frames", type=int, default=12, help="Maximum clip length in frames")
    track_review.add_argument("--seed", type=int, required=True)
    track_review.add_argument("--out", type=Path, required=True, help="New directory for the blind review")
    track_eval = commands.add_parser("track-evaluate", help="Compare frame and temporal QC on independently reviewed clips")
    track_eval.add_argument("--manifest", type=Path, required=True, help="Manifest of the blind review")
    track_eval.add_argument("--review", type=Path, action="append", required=True, help="Verdict CSV (repeatable)")
    track_eval.add_argument("--out", type=Path, required=True, help="New JSON report")
    track_eval.add_argument("--budget", type=float, default=.10, help="Fraction of clips to open for each method")
    track_eval.add_argument("--iou-threshold", type=float, default=.85, help="Fixed per-frame IoU operating threshold")
    track_eval.add_argument("--jump", type=float, default=.20, help="Fixed temporal jump threshold as a bbox fraction")
    track_eval.add_argument("--drift", type=float, default=.15, help="Fixed temporal sustained threshold as a bbox fraction")
    track_eval.add_argument("--sustained-frames", type=int, default=3, help="Minimum length of a sustained event")
    track_eval.add_argument("--split", type=Path, help="Predeclared calibration and evaluation sequence lists (JSON)")
    track_eval.add_argument("--partition", choices=("calibration", "evaluation"),
                            help="Run only one partition of --split")
    track_eval.add_argument("--shift-x", type=float, help="Optional camera-X shift in meters, only for reviewed clean clips")
    args = parser.parse_args()
    args.dataset = dataset_root(args.dataset, args.command in ("track", "track-review", "track-evaluate"))
    try:
        if args.command == "sample":
            prepare_sample(args.dataset, args.out, args.calibration, args.evaluation, args.seed,
                           args.exclude_batch)
            print(f"Blind reviews and split manifest: {args.out}")
            return
        if args.command == "evaluate":
            run_evaluation(args.dataset, args.batch)
            print(args.batch / "report.json")
            return
        if args.command == "scan":
            frame_ids = list(read_splits(args.manifest)) if args.manifest else args.frames
            counts = scan_batch(args.dataset, args.out, frame_ids, args.threshold)
            print(f"{len(frame_ids)} frames: {counts['flag']} FLAG, {counts['review']} REVIEW, "
                  f"{counts['pass']} PASS, {counts['no_car']} NO_CAR: {args.out}")
            return
        if args.command == "track":
            report = export_sequence(args.dataset, args.out, args.sequence, args.track_id,
                                     args.jump, args.drift, args.sustained_frames)
            print(f"{report['tracks']} tracks, {report['observations']} observations, "
                  f"{sum(report['events'].values())} QC events: {args.out / 'index.html'}")
            return
        if args.command == "track-review":
            count = prepare_tracking_review(args.dataset, args.out, args.sequence, args.per_sequence,
                                            args.clip_frames, args.seed)
            print(f"{count} blind clips: {args.out / 'index.html'}")
            return
        if args.command == "track-evaluate":
            settings = Settings(args.iou_threshold, args.jump, args.drift, args.sustained_frames, args.budget)
            report = evaluate_tracking(args.dataset, args.manifest, args.review, args.out, settings,
                                       args.split, args.shift_x, args.partition)
            pending = sum(len(part["pending_case_ids"]) for part in report["partitions"].values())
            print(f"{pending} clips awaiting review: {args.out}")
            return
        if args.command in ("check", "stress"):
            if args.threshold is not None and not 0 <= args.threshold <= 1:
                raise ValueError("IoU threshold must be in [0, 1]")
        if args.command == "stress":
            output = args.out or Path("outputs") / args.frame
            run_stress(args.dataset, output, args.frame, args.threshold)
            print(output / "variants.csv")
            return
        frame = load_frame(args.dataset, args.frame)
        cars = parse_cars(frame.labels)
        p2 = parse_p2(frame.calibration)
        if args.command == "verify":
            output = args.out or Path("outputs") / frame.frame_id
            destination = output / "projection_verification.csv"
            error = verify_projection(cars, p2, destination)
            print(f"{len(cars) * 8} corners; max devkit-port difference {error:.3g} px: {destination}")
            return
        if args.command == "review":
            output = args.out or Path("outputs") / frame.frame_id
            write_blind_review(frame, cars, p2, output / "review")
            print(output / "review" / "index.html")
            return
        if args.command == "check":
            output = args.out or Path("outputs") / frame.frame_id
            write_pilot(frame, cars, p2, args.threshold, output)
            print(f"{len(cars)} cars: {output / 'overlay.png'}, {output / 'scores.csv'}")
            return
        height, width = frame.image.shape[:2]
        print(f"Frame {frame.frame_id}: {width} x {height} px")
        for kind, source in frame.sources.items():
            print(f"{kind}: {source}")
        print(f"P2: {p2.shape[0]} x {p2.shape[1]}; Car labels: {len(cars)}")
        for car in cars:
            print(f"K{car.object_id}: occluded={car.occluded}, truncated={car.truncated:g}")
    except (OSError, ValueError, BadZipFile) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
