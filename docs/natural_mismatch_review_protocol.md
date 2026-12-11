# M44 independent natural-mismatch review handoff

**Prepared 11/12/2026.** The score-blind package contains **110 unique paired A/B/C cases from 48 frames**. Packet ID: `629203a262e0f7c17a57e9273e40b081de66f4af806425ef5bef601579b484ed`. Local packet SHA-256: `2AD30205249B6B4F4EEA1916FD50D77CF1379A77C53DA583966806046F328536`.

Open ignored local `outputs/natural-review-20261211/review.html`. Its `packet.json`, camera images, LiDAR XY/XZ views, source annotation provenance and two independent reviewer templates are stored beside it. The package was generated with [`natural_review.py`](../integration/natural_review.py) from the original local A/B/C outputs and KITTI Object Velodyne ZIP. It does not show checker scores or FLAG/PASS/REVIEW. The 64 unpaired-bbox verdicts are not included and cannot substitute for these 110 cases.

## Review procedure

1. Assign two real reviewers with distinct IDs. Give each a separate copy of the same packet; do not provide scores or the other reviewer's decisions.
2. For each case, inspect the camera image, LiDAR views, projected source cuboid, bbox and provenance. Record `khớp`, `lệch rõ`, or `chưa đủ căn cứ`, with reason and confidence. Keep uncertain cases uncertain; do not force binary labels.
3. Each reviewer exports their own JSON with ID and blind attestation. Preserve both originals and their hashes; do not edit one review into the other.
4. An independent adjudicator resolves only disagreements and records rationale. Use `integration.natural_review adjudicate` to validate the two files and produce a provenance-preserving verdict CSV.
5. Only after adjudication, join that CSV to the fixed 110-case QC scores with `integration.lidar_review_eval`. Report positive/negative/uncertain/pending counts and TP/FP/FN/TN, natural Precision/Recall/F1/FPR with denominators and threshold. Recount independently.

The package is **ready for human review**, not completed ground truth. Until the two real submissions and adjudications exist, Natural Mismatch Recall, Precision, F1 and FPR remain **N/A**. Never fill verdicts from the score, synthetic corruption labels, or the unpaired-bbox review.
