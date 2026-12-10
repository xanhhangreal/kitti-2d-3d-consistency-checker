"""Load training sequences in the KITTI Tracking devkit layout."""

from collections.abc import Iterable, Iterator
from contextlib import nullcontext
from pathlib import Path
import re
from zipfile import ZipFile

from .labels import Car


def parse_tracks(labels: str) -> dict[int, dict[int, Car]]:
    tracks: dict[int, dict[int, Car]] = {}
    for line_no, line in enumerate(labels.splitlines(), 1):
        fields = line.split()
        if not fields:
            continue
        if len(fields) < 3:
            raise ValueError(f"Tracking label line {line_no}: missing frame, track ID or class")
        if fields[2] != "Car":
            continue
        if len(fields) != 17:
            raise ValueError(f"Tracking label line {line_no}: expected 17 ground-truth fields")
        try:
            frame, track_id = map(int, fields[:2])
            truncated, occluded = map(int, fields[3:5])
            float(fields[5])  # alpha is not used by the projection
            geometry = tuple(map(float, fields[6:]))
        except ValueError as exc:
            raise ValueError(f"Tracking label line {line_no}: invalid numeric field") from exc
        if not 0 <= frame <= 999999 or track_id < 0 or not 0 <= truncated <= 2 or not 0 <= occluded <= 3:
            raise ValueError(f"Tracking label line {line_no}: invalid ID, truncation or occlusion")
        observations = tracks.setdefault(track_id, {})
        if frame in observations:
            raise ValueError(f"Tracking label line {line_no}: repeated Car track {track_id} at frame {frame}")
        observations[frame] = Car(line_no, truncated, occluded, geometry[:4], geometry[4:7],
                                  geometry[7:10], geometry[10])
    return tracks


def read_sequence_text(root: Path, sequence: str, folder: str, archive_name: str) -> tuple[str, str]:
    member = f"training/{folder}/{sequence}.txt"
    extracted = root / member
    if extracted.is_file():
        return extracted.read_bytes().decode("utf-8"), str(extracted)
    archive_path = root / archive_name
    if archive_path.is_file():
        with ZipFile(archive_path) as archive:
            try:
                return archive.read(member).decode("utf-8"), f"{archive_path}!/{member}"
            except KeyError as exc:
                raise FileNotFoundError(f"Missing {member} in {archive_path}") from exc
    raise FileNotFoundError(f"Missing {extracted} and archive {archive_path}")


def tracking_images(root: Path, sequence: str, frames: Iterable[int]) -> Iterator[tuple[int, bytes | None]]:
    directory = f"training/image_02/{sequence}"
    archive_path = root / "data_tracking_image_2.zip"
    if not (root / directory).is_dir() and not archive_path.is_file():
        raise FileNotFoundError(f"Missing {root / directory} and archive {archive_path}")
    with ZipFile(archive_path) if archive_path.is_file() else nullcontext() as archive:
        for frame in frames:
            member = f"{directory}/{frame:06d}.png"
            extracted = root / member
            if extracted.is_file():
                yield frame, extracted.read_bytes()
                continue
            if archive is not None:
                try:
                    image = archive.read(member)
                except KeyError:
                    pass
                else:
                    yield frame, image
                    continue
            yield frame, None


def validate_sequence(sequence: str) -> None:
    if not re.fullmatch(r"[0-9]{4}", sequence):
        raise ValueError("Tracking sequence ID must have four digits (e.g. 0000)")
