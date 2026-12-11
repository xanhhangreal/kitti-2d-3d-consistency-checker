"""Exercise non-empty annotation immutability and stale QC in isolated CVAT QA.

This creates a disposable task on the already running remediation project. It never
modifies the historical tasks or a production instance. Credentials stay in the
ignored outputs directory and are not copied into the report.
"""

import argparse
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import time

from integration.cvat_qc.smoke import BASE, Client, PROJECT


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def upload_image(client, task_id, image_zip):
    boundary = "M44" + secrets.token_hex(12)
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="image_quality"\r\n\r\n100\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="client_files[0]"; filename="images.zip"\r\n'
        'Content-Type: application/zip\r\n\r\n'
    ).encode() + image_zip.read_bytes() + f'\r\n--{boundary}--\r\n'.encode()
    _, result = client.request(f"/tasks/{task_id}/data", "POST", raw=body,
                               content_type="multipart/form-data; boundary=" + boundary)
    for _ in range(120):
        _, state = client.request("/requests/" + result["rq_id"])
        if state["status"] == "finished":
            return
        if state["status"] == "failed":
            raise RuntimeError("CVAT task preparation failed")
        time.sleep(1)
    raise TimeoutError("CVAT task preparation timed out")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--credentials", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume-task-id", type=int)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError("Use a fresh output directory")
    if BASE != "http://127.0.0.1:18081/api" or PROJECT != "m44-ai2-remediation-20261211":
        raise RuntimeError("Refusing non-QA CVAT target")
    server = json.loads(subprocess.check_output(
        ["docker", "inspect", PROJECT + "-cvat_server-1"]))[0]
    if server["Config"]["Labels"].get("com.docker.compose.project") != PROJECT:
        raise RuntimeError("CVAT server is not the isolated QA project")
    args.out.mkdir(parents=True)
    credentials = json.loads(args.credentials.read_text(encoding="utf-8"))
    first, second = Client(), Client()  # Separate authenticated sessions.
    for client in (first, second):
        _, auth = client.request("/auth/login", "POST", credentials)
        client.token = auth["key"]
    if args.resume_task_id:
        task_id = args.resume_task_id
    else:
        _, task = first.request("/tasks", "POST", dict(
            name="M44 nonempty source annotation acceptance QA", labels=[dict(name="Car")]))
        task_id = task["id"]
        (args.out / "task-id.txt").write_text(str(task_id), encoding="utf-8")
        upload_image(first, task_id, args.packet.parent / "task-images.zip")
    _, task = first.request(f"/tasks/{task_id}")
    if task["name"] != "M44 nonempty source annotation acceptance QA":
        raise RuntimeError("Refusing to replace annotations outside disposable QA task")
    _, labels = first.request(f"/labels?task_id={task_id}")
    label_id = next(label["id"] for label in labels["results"] if label["name"] == "Car")
    shape = dict(type="rectangle", frame=0, label_id=label_id, group=0,
                 source="manual", occluded=False, rotation=0,
                 points=[20.0, 20.0, 120.0, 120.0], attributes=[])
    annotations = dict(version=0, tags=[], shapes=[shape], tracks=[])
    first.request(f"/tasks/{task_id}/annotations", "PUT", annotations, expected=(200, 201, 202))
    _, before = first.request(f"/tasks/{task_id}/annotations")
    assert len(before["shapes"]) == 1, "Source annotations must be non-empty"
    before_sha = sha(before)
    _, initial = first.request(f"/tasks/{task_id}/m44-qc?qc_mode=velodyne_exact")
    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    body = dict(payload=packet, source_annotation_version=initial["source_annotation_version"])
    _, saved = first.request(f"/tasks/{task_id}/m44-qc", "POST", body, expected=(200, 201))
    _, after = first.request(f"/tasks/{task_id}/annotations")
    assert before_sha == sha(after), "QC changed source annotations"
    _, restored = second.request(f"/tasks/{task_id}/m44-qc?qc_mode=velodyne_exact")
    assert restored["result"]["result_id"] == saved["result_id"]
    assert not restored["result"]["stale"]
    _, duplicate = second.request(f"/tasks/{task_id}/m44-qc", "POST", body, expected=(200,))
    assert duplicate["result_id"] == saved["result_id"]
    # Session B edits only the disposable source rectangle while A retains old version.
    edited = dict(after)
    edited_shape = dict(after["shapes"][0], points=[25.0, 20.0, 125.0, 120.0])
    edited_shape.pop("id", None)  # CVAT PUT creates the replacement shape IDs.
    edited["shapes"] = [edited_shape]
    second.request(f"/tasks/{task_id}/annotations", "PUT", edited, expected=(200, 201, 202))
    _, changed = second.request(f"/tasks/{task_id}/annotations")
    assert sha(changed) != before_sha, "Concurrent edit did not change source version"
    first.request(f"/tasks/{task_id}/m44-qc", "POST", body, expected=(409,))
    _, old = first.request(f"/tasks/{task_id}/m44-qc?qc_mode=velodyne_exact")
    assert old["result"]["stale"], "Historical QC was not marked stale"
    report = dict(project=PROJECT, task_id=task_id, frame_ids=sorted(packet["frames"]),
                  source_shape_count=len(before["shapes"]),
                  source_sha256_before_qc=before_sha, source_sha256_after_qc=sha(after),
                  source_sha256_after_concurrent_edit=sha(changed),
                  saved_result_id=saved["result_id"], samples=len(saved["rows"]),
                  checks=dict(nonempty_source_immutable=True, separate_session_reload=True,
                              duplicate_idempotent=True, stale_post_409=True,
                              historical_result_marked_stale=True),
                  ui_reload="pending", db_clone_restore="pending")
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
