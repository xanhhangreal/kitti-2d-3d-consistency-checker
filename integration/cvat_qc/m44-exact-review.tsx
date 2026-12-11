import React, { useEffect, useState } from 'react';
import { Alert, Button, Checkbox, Input, InputNumber, Modal, Select, Space } from 'antd';
import { getCore, Task } from 'cvat-core-wrapper';
import { Projection } from './m44-exact-qc';

export default function M44ExactReview({ task }: { task: Task }): JSX.Element {
    const [open, setOpen] = useState(false); const [packet, setPacket] = useState<any>(null);
    const [selected, setSelected] = useState(''); const [verdict, setVerdict] = useState('');
    const [reason, setReason] = useState(''); const [confidence, setConfidence] = useState<number | null>(null);
    const [blind, setBlind] = useState(false); const [error, setError] = useState('');
    async function load(data?: object): Promise<void> {
        setError('');
        try {
            const r = await getCore().server.request(`/api/tasks/${task.id}/m44-qc-review`, { method: data ? 'PUT' : 'GET', data });
            setPacket(r.data); if (!selected && r.data) setSelected(r.data.rows[0].sample_id);
        } catch (e) { setError(String(e)); }
    }
    useEffect(() => {
        const own = packet?.decisions.find((d: any) => d.sample_id === selected);
        setVerdict(own?.verdict || ''); setReason(own?.reason || ''); setConfidence(own?.confidence ?? null);
    }, [selected, packet]);
    const row = packet?.rows.find((r: any) => r.sample_id === selected);
    function exportOwn(): void {
        const a = document.createElement('a'); const url = URL.createObjectURL(new Blob([JSON.stringify({
            result_id: packet.result_id, reviewer: packet.reviewer, scope: packet.scope, decisions: packet.decisions,
        }, null, 2)], { type: 'application/json' })); a.href = url; a.download = 'M44-own-QC-review.json'; a.click(); URL.revokeObjectURL(url);
    }
    return <><Button onClick={() => { setOpen(true); void load(); }}>M44 · Separate review</Button>
        <Modal title='M44 · Separate review' open={open} onCancel={() => setOpen(false)} width={1180} footer={null}>
            <Space direction='vertical' style={{ width: '100%' }}>
                <Alert type='info' message='No checker scores or alarms here. This synthetic review is separate from natural evaluation. Do not review after viewing QC scores.' />
                {error && <Alert type='error' message={error} />}
                {packet && <><span>Reviewer: {packet.reviewer} · {packet.decisions.length} own saved decisions</span>
                    {packet.stale && <Alert type='warning' message='Stale source: saving is disabled' />}
                    <Button onClick={() => void load()}>Reload own decisions</Button><Button onClick={exportOwn}>Export own decisions</Button>
                    <Select aria-label='Review sample' showSearch style={{ width: '100%' }} value={selected} onChange={setSelected}
                        options={packet.rows.map((r: any) => ({ value: r.sample_id, label: `${r.frame_id}/K${r.object_id} · ${r.sample_id}` }))} />
                    {row && <Projection task={task} row={row} />}
                    <Select aria-label='Independent verdict' placeholder='Choose verdict' value={verdict || undefined} onChange={setVerdict}
                        options={['khớp', 'lệch rõ', 'chưa đủ căn cứ'].map((v) => ({ value: v, label: v }))} style={{ width: 300 }} />
                    <Input.TextArea aria-label='Review reason' value={reason} onChange={(e) => setReason(e.target.value)} />
                    <InputNumber aria-label='Review confidence' min={0} max={1} step={0.05} value={confidence} onChange={(v) => setConfidence(v as number | null)} />
                    <Checkbox checked={blind} onChange={(e) => setBlind(e.target.checked)}>I did not consult scores or another reviewer's decisions</Checkbox>
                    <Button disabled={!blind || !verdict || !reason.trim() || confidence === null || packet.stale}
                        onClick={() => void load({ result_id: packet.result_id, sample_id: selected, verdict, reason, confidence, blind_attestation: blind })}>Save separate review</Button>
                </>}
            </Space>
        </Modal></>;
}
