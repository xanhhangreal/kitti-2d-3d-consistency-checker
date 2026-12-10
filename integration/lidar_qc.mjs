import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [checkout, inputPath, outputPath] = process.argv.slice(2);
const core = pathToFileURL(resolve(checkout, 'cvat-ui/src/utils/m44-cuboid-qc.ts'));
const { area, assess, buildProjectedCuboidsFromCVAT, metric, realScene } = await import(core);
const frames = JSON.parse(readFileSync(inputPath, 'utf8'));
const unpairedReasons = new Map([
    ['Ngoài ảnh', 'Hình chiếu không có diện tích trong ảnh camera trái'],
    ['Chưa xác định xe', 'Không tìm được xe KITTI trong điều kiện ghép'],
    ['Mơ hồ · cần duyệt', 'Có ứng viên cạnh tranh; cần người xem xác nhận cặp'],
    ['Chưa có cặp xác nhận', 'Chưa có cuboid CVAT được công cụ ghép với bbox KITTI này'],
]);

function matchEvidence(refs, projected, rows, names) {
    const visible = projected.filter((cuboid) => area(cuboid.box) > 0);
    const rowsByCuboid = new Map(rows.filter((row) => row.cuboid_id).map((row) => [row.cuboid_id, row]));
    return refs.map((ref) => {
        const candidates = visible.flatMap((cuboid) => {
            const { iou, m, valid, rank } = metric(cuboid, ref);
            if (!valid && iou <= 0) return [];
            const row = rowsByCuboid.get(names.get(cuboid.id));
            return [{
                cuboid_id: row.cuboid_id,
                iou_2d: iou,
                center_distance_m: m,
                within_3d_gate: valid,
                match_rank: rank,
                replay_case_id: row.case_id,
                replay_status: row.status,
                paired_object_id: row.object_id,
                suggested_object_id: row.suggested_object_id,
            }];
        }).sort((a, b) => Number(b.within_3d_gate) - Number(a.within_3d_gate) ||
            b.match_rank - a.match_rank || a.center_distance_m - b.center_distance_m);
        return { objectId: ref.id, visibleCuboids: visible.length, candidates };
    });
}

const results = frames.map(({ batch, frameId, width, height, labels, cal, cuboids, auditObjectIds = [] }) => {
    const scene = realScene({ name: frameId, cal, labels }, { width, height });
    const names = new Map();
    const states = cuboids.map(({ id, points }, index) => {
        names.set(`#${index + 1}`, id);
        return { clientID: index + 1, shapeType: 'cuboid', points, label: { name: 'Car' } };
    });
    const projected = buildProjectedCuboidsFromCVAT(states, scene);
    const rows = assess(scene, projected).map((row, i) => {
        const { o, r, candidate, status } = row;
        const paired = Number.isFinite(row.iou);
        const edge = paired ? r.box.map((value, k) => Math.abs(value - o.box[k])) : null;
        const checks = paired ? [
            row.iou < 0.6 ? 'IoU dưới 0,60' : null,
            row.norm > 0.2 ? 'Lệch tâm trên 20% đường chéo bbox' : null,
        ].filter(Boolean) : [];
        const reason = paired ? checks.join('; ') || 'Đạt cả hai tiêu chí vận hành' : unpairedReasons.get(status);
        return {
            case_id: `${batch}-${frameId}-${i + 1}`,
            batch,
            frame_id: frameId,
            cuboid_id: o ? names.get(o.id) : null,
            object_id: r?.id ?? null,
            suggested_object_id: candidate?.id ?? null,
            iou: paired ? row.iou : null,
            mean_edge_error_px: edge ? edge.reduce((sum, value) => sum + value, 0) / 4 : null,
            normalized_center_deviation: paired ? row.norm : null,
            truncated: r?.truncated ?? null,
            occluded: r?.occluded ?? null,
            status,
            reason,
        };
    });
    const pairIds = rows.filter((row) => row.iou !== null).map((row) => row.object_id);
    if (new Set(pairIds).size !== pairIds.length) throw new Error(`Duplicate pair in ${frameId}`);
    return {
        batch, frameId, width, height, rows,
        bboxes: scene.refs.map(({ id, box }) => ({ id, box })),
        projections: projected.map(({ id, lines, box }) => ({ id: names.get(id), lines, box })),
        ...(auditObjectIds.length ? {
            matchEvidence: matchEvidence(scene.refs.filter(({ id }) => auditObjectIds.includes(id)), projected, rows, names),
        } : {}),
    };
});

writeFileSync(outputPath, JSON.stringify(results));
