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


def main() -> None:
    parser = argparse.ArgumentParser(description="Offline KITTI Object consistency checker")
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
    args = parser.parse_args()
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
