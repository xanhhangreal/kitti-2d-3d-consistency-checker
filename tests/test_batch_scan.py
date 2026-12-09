import csv
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np

from kitti_checker.batch_scan import scan_batch
from kitti_checker.dataset import Frame


class BatchScanTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.output = self.root / "scan"
        self.frames = {
            frame_id: Frame(frame_id, np.zeros((100, 100, 3), dtype=np.uint8),
                            f"Car 0 0 0 25 25 75 50 2 2 4 {x} 0 9 0\n",
                            "P2: 100 0 50 0 0 100 50 0 0 0 1 0\n", {})
            for frame_id, x in (("000001", 0), ("000002", 4))
        }

    def test_cvat_bundle_contains_only_flagged_frame_and_grouped_wireframe(self):
        reference = self.root / "normal-directory"
        reference.mkdir()
        with patch("kitti_checker.batch_scan.load_frame", side_effect=lambda _, fid: self.frames[fid]):
            counts = scan_batch(self.root, self.output, list(self.frames), 0.5)
        self.assertEqual((counts["pass"], counts["flag"]), (1, 1))
        self.assertEqual(self.output.stat().st_mode, reference.stat().st_mode)
        with ZipFile(self.output / "cvat-images.zip") as archive:
            self.assertEqual(archive.namelist(), ["000001_000002.png"])
        xml = ET.parse(self.output / "cvat-annotations.xml")
        image, = xml.findall("image")
        self.assertEqual(image.get("name"), "000001_000002.png")
        self.assertEqual([tag.get("label") for tag in image.findall("tag")], ["QC_2D3D_FLAG"])
        original, projected = image.findall("box")
        self.assertEqual((original.get("label"), projected.get("label")),
                         ("QC_BBOX_2D", "QC_PROJECTED_3D"))
        with (self.output / "objects.csv").open(encoding="utf-8-sig", newline="") as file:
            clean, flagged = csv.DictReader(file)
        self.assertEqual(clean["status"], "PASS")
        self.assertEqual(flagged["status"], "FLAG")
        self.assertEqual(original.get("group_id"), flagged["cvat_group_id"])
        self.assertEqual(projected.get("group_id"), flagged["cvat_group_id"])
        edges = image.findall("polyline")
        self.assertEqual(len(edges), 12)
        self.assertEqual({edge.get("label") for edge in edges}, {"QC_CUBOID_WIREFRAME"})
        self.assertEqual({edge.get("group_id") for edge in edges}, {flagged["cvat_group_id"]})
        self.assertEqual(edges[0].get("points"), "110.0,50.0;125.0,50.0")
        self.assertEqual(original.findtext("attribute[@name='priority_rank']"), "1")
        labels = json.loads((self.output / "cvat-labels.json").read_text(encoding="utf-8"))
        for label in labels:
            for attribute in label["attributes"]:
                self.assertEqual(attribute["input_type"], "text")
                self.assertEqual(attribute["values"], [""])
        self.assertFalse(list(self.root.glob(".scan-*")))

    def test_priority_is_global_per_pair_and_drives_image_order(self):
        base = self.frames["000001"]
        weaker = base.labels.replace("4 0 0 9", "4 2 0 9")
        middle = base.labels.replace("4 0 0 9", "4 3 0 9")
        stronger = self.frames["000002"].labels
        self.frames["000001"] = replace(base, labels=middle)
        self.frames["000002"] = replace(self.frames["000002"], labels=weaker + stronger)
        self.frames["000003"] = replace(base, frame_id="000003", labels=stronger.replace("Car 0 0", "Car 0 2"))
        with patch("kitti_checker.batch_scan.load_frame", side_effect=lambda _, fid: self.frames[fid]):
            scan_batch(self.root, self.output, list(self.frames), 0.5)
        with (self.output / "alerts.csv").open(encoding="utf-8-sig", newline="") as file:
            alerts = list(csv.DictReader(file))
        self.assertEqual([(row["priority_rank"], row["frame_id"], row["object_id"]) for row in alerts],
                         [("1", "000002", "2"), ("2", "000001", "1"), ("3", "000002", "1")])
        self.assertEqual(alerts[0]["cvat_image"], alerts[2]["cvat_image"])
        with ZipFile(self.output / "cvat-images.zip") as archive:
            self.assertEqual(archive.namelist(), ["000001_000002.png", "000002_000001.png"])
        with (self.output / "objects.csv").open(encoding="utf-8-sig", newline="") as file:
            self.assertEqual(list(csv.DictReader(file))[-1]["status"], "REVIEW")

    def test_scan_failure_keeps_destination_free_for_retry(self):
        with patch("kitti_checker.batch_scan.load_frame",
                   side_effect=[self.frames["000002"], OSError("image missing")]):
            with self.assertRaisesRegex(ValueError, "image missing"):
                scan_batch(self.root, self.output, ["000002", "000003"], 0.5)
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob(".scan-*")))
        with patch("kitti_checker.batch_scan.load_frame", return_value=self.frames["000001"]):
            counts = scan_batch(self.root, self.output, ["000001"], 0.5)
        self.assertEqual(counts["pass"], 1)
        self.assertTrue((self.output / "scan.json").is_file())
        self.assertFalse((self.output / "cvat-images.zip").exists())
        with (self.output / "alerts.csv").open(encoding="utf-8-sig", newline="") as file:
            self.assertEqual(list(csv.DictReader(file)), [])
