import { getCore } from 'cvat-core-wrapper';

export async function loadQC(taskId: number, mode: string): Promise<any> {
    return (await getCore().server.request(`/api/tasks/${taskId}/m44-qc`, {
        method: 'GET', params: { qc_mode: mode },
    })).data;
}

export async function saveQC(taskId: number, payload: object, sourceVersion: string): Promise<any> {
    return (await getCore().server.request(`/api/tasks/${taskId}/m44-qc`, {
        method: 'POST', data: { payload, source_annotation_version: sourceVersion },
    })).data;
}

export function cameraResult(saved: any): any {
    return { total: Object.keys(saved.payload.frames).length, issues: [], rows: saved.rows.map((r: any) => ({
        frame: r.frame, kittiId: r.frame_id, jobId: r.job_id,
        pair: { objectId: r.object_id, status: r.status, reason: r.warning_reason,
            iou: r.consistency_score, meanEdgeErrorPx: r.metrics.mean_edge_error_px,
            bbox: r.bbox, corners: r.projected_uv || [] },
    })) };
}
