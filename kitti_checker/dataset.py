from dataclasses import dataclass
from pathlib import Path
import re
from zipfile import ZipFile

import cv2
import numpy as np


ARCHIVES = {
    "image_2": "data_object_image_2.zip",
    "label_2": "data_object_label_2.zip",
    "calib": "data_object_calib.zip",
}


@dataclass(frozen=True)
class Frame:
    frame_id: str
    image: np.ndarray
    labels: str
    calibration: str
    sources: dict[str, str]


def _read_member(root: Path, folder: str, filename: str) -> tuple[bytes, str]:
    member = f"training/{folder}/{filename}"
    extracted = root / member
    if extracted.is_file():
        return extracted.read_bytes(), str(extracted)

    archive = root / ARCHIVES[folder]
    if archive.is_file():
        with ZipFile(archive) as source:
            try:
                return source.read(member), f"{archive}!/{member}"
            except KeyError as exc:
                raise FileNotFoundError(f"Missing {member} in {archive}") from exc
    raise FileNotFoundError(f"Missing {extracted} and archive {archive}")


def decode_png(image_bytes: bytes, image_path: str) -> np.ndarray:
    image = None
    if image_bytes:
        image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Cannot decode PNG: {image_path}")
    return image


def load_frame(root: Path, frame_id: str) -> Frame:
    if not re.fullmatch(r"[0-9]{6}", frame_id):
        raise ValueError("Frame ID must have exactly six digits (e.g. 000008)")
    image_bytes, image_path = _read_member(root, "image_2", f"{frame_id}.png")
    label_bytes, label_path = _read_member(root, "label_2", f"{frame_id}.txt")
    calib_bytes, calib_path = _read_member(root, "calib", f"{frame_id}.txt")
    image = decode_png(image_bytes, image_path)
    return Frame(frame_id, image, label_bytes.decode("utf-8"), calib_bytes.decode("utf-8"), {
        "image": image_path, "labels": label_path, "calibration": calib_path,
    })


def training_ids(root: Path) -> list[str]:
    matches = []
    for folder, archive_name in ARCHIVES.items():
        suffix = "png" if folder == "image_2" else "txt"
        pattern = re.compile(rf"training/{folder}/([0-9]{{6}})\.{suffix}")
        folder_path = root / "training" / folder
        members = [f"training/{folder}/{p.name}" for p in folder_path.glob(f"*.{suffix}") if p.is_file()]
        archive_path = root / archive_name
        if archive_path.is_file():
            with ZipFile(archive_path) as archive:
                members.extend(archive.namelist())
        matches.append({match[1] for member in members if (match := pattern.fullmatch(member))})
    return sorted(set.intersection(*matches))
