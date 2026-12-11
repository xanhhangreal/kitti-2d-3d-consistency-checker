// SPDX-License-Identifier: MIT
import React, { useEffect, useRef, useState } from 'react';
import { Alert, Button, Modal, Select, Space, Typography } from 'antd';
import { Task } from 'cvat-core-wrapper';
import { loadQC, saveQC } from 'utils/m44-qc-api';

export function Projection({ task, row }: { task: Task; row: any }): JSX.Element {
    const ref = useRef<HTMLCanvasElement>(null);
    const [error, setError] = useState('');
    useEffect(() => {
        let active = true; setError('');
        (async () => {
            const job = task.jobs.find((j) => j.id === row.job_id);
            if (!job) throw new Error('Saved job no longer exists');
            const frame = await job.frames.get(row.frame);
            const { imageData } = await frame.data();
            if (!active || !ref.current) return;
            if (imageData instanceof Blob) throw new Error('Exact QC requires a camera-image task');
            const canvas = ref.current; canvas.width = frame.width; canvas.height = frame.height;
            const ctx = canvas.getContext('2d'); if (!ctx) return;
            ctx.drawImage(imageData, 0, 0); ctx.lineWidth = 2;
            ctx.strokeStyle = '#00ff40'; const b = row.bbox; ctx.strokeRect(b[0], b[1], b[2] - b[0], b[3] - b[1]);
            for (const [points, color] of [[row.clean_uv, '#409cff'], [row.projected_uv, '#ff4050']]) {
                if (!points) continue; ctx.strokeStyle = color;
                for (const [a, z] of row.edges) {
                    ctx.beginPath(); ctx.moveTo(points[a][0], points[a][1]);
                    ctx.lineTo(points[z][0], points[z][1]); ctx.stroke();
                }
            }
        })().catch((e) => { if (active) setError(String(e)); });
        return () => { active = false; };
    }, [task.id, row.sample_id]);
    return <>{error && <Alert type='error' message={error} />}<canvas aria-label='Exact LiDAR projection' ref={ref} style={{ width: '100%' }} /></>;
}

export default function M44ExactQC({ task }: { task: Task }): JSX.Element {
    const [open, setOpen] = useState(false); const [saved, setSaved] = useState<any>(null);
    const [selected, setSelected] = useState(''); const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    function accept(result: any): void { setSaved(result); setSelected(result?.rows[0]?.sample_id || ''); }
    async function restore(): Promise<void> {
        setError('');
        try { const response = await loadQC(task.id, 'velodyne_exact'); accept(response.result); }
        catch (e) { setError(`Could not load persisted QC: ${String(e)}`); }
    }
    useEffect(() => { void restore(); }, [task.id]);
    async function upload(file: File): Promise<void> {
        setBusy(true); setError('');
        try {
            const payload = JSON.parse(await file.text());
            if (payload.mode !== 'velodyne_exact') throw new Error('Choose an exact-vertex packet, not annotation JSON');
            const state = await loadQC(task.id, 'velodyne_exact');
            accept(await saveQC(task.id, payload, state.source_annotation_version));
        } catch (e) { setError(`QC was not saved: ${String(e)}`); }
        finally { setBusy(false); }
    }
    const row = saved?.rows.find((r: any) => r.sample_id === selected);
    function exportRun(): void {
        const blob = new Blob([JSON.stringify(saved.payload)], { type: 'application/json' });
        const url = URL.createObjectURL(blob); const a = document.createElement('a');
        a.href = url; a.download = `M44-${saved.result_id}.json`; a.click(); URL.revokeObjectURL(url);
    }
    return <><Button onClick={() => { setOpen(true); void restore(); }}>M44 · Exact LiDAR QC</Button>
        <Modal title='M44 · Exact LiDAR QC' open={open} onCancel={() => setOpen(false)} width={1180} footer={null}>
            <Space direction='vertical' style={{ width: '100%' }}>
                <Typography.Text>Read-only exact vertices · green: 2D reference · blue: clean · red: current. QC is not a natural verdict.</Typography.Text>
                <label>Verified exact-vertex packet <input aria-label='Exact vertex packet' type='file' accept='.json' disabled={busy}
                    onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) void upload(f); }} /></label>
                <Button disabled={busy} onClick={() => void restore()}>Reload saved QC</Button>
                {error && <Alert type='error' message={error} />}
                {saved && <>
                    <Typography.Text>Saved: {saved.created_at} · {saved.rows.length} samples · threshold {saved.threshold} (not production-approved)</Typography.Text>
                    {saved.stale && <Alert type='warning' message='STALE: source annotations changed; this is a historical result. Re-run QC.' />}
                    <Button onClick={exportRun}>Export exact packet</Button>
                    <Select aria-label='Exact sample' showSearch style={{ width: '100%' }} value={selected} onChange={setSelected}
                        options={saved.rows.map((r: any) => ({ value: r.sample_id, label: `${r.frame_id}/K${r.object_id} · ${r.sample_id} · ${r.status}` }))} />
                    {row && <><Typography.Text strong>Score: {row.consistency_score ?? 'N/A'} · {row.status} · {row.warning_reason}</Typography.Text>
                        <Typography.Text>Task {row.task_id} / job {row.job_id} / frame {row.frame_id} / object {row.object_id} / sample {row.sample_id}</Typography.Text>
                        <Projection task={task} row={row} />
                        <a href={`/tasks/${task.id}/jobs/${row.job_id}?frame=${row.frame}`}>Open mapped frame in job</a>
                        <details><summary>Exact geometry and provenance</summary><pre>{JSON.stringify({ vertices_xyz: row.vertices_xyz,
                            coordinate_frame: row.coordinate_frame, unit: row.unit, geometry_valid: row.geometry_valid,
                            projection_valid: row.projection_valid, calibration: row.calibration_reference }, null, 2)}</pre></details>
                    </>}
                </>}
            </Space>
        </Modal></>;
}
