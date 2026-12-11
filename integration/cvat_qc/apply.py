"""Apply additive remediation after the two existing pinned CVAT patches.

Only use a disposable dedicated checkout. Existing handoff source is not edited.
"""
import argparse
from pathlib import Path
import shutil


def apply(root):
    here=Path(__file__).parent
    def replace(name,old,new,count=1):
        p=root/name;text=p.read_text(encoding='utf-8')
        if text.count(old)!=count:raise ValueError(f'Unexpected pinned source: {name} ({old[:45]})')
        p.write_text(text.replace(old,new,count),encoding='utf-8',newline='\n')
    for source,target in [('m44_qc.py','cvat/apps/engine/m44_qc.py'),
                          ('0109_m44_qc.py','cvat/apps/engine/migrations/0109_m44_qc.py'),
                          ('0110_m44_qc_review.py','cvat/apps/engine/migrations/0110_m44_qc_review.py'),
                          ('m44-exact-qc.tsx','cvat-ui/src/components/task-page/m44-exact-qc.tsx'),
                          ('m44-exact-review.tsx','cvat-ui/src/components/task-page/m44-exact-review.tsx'),
                          ('m44-qc-api.ts','cvat-ui/src/utils/m44-qc-api.ts')]:
        if (root/target).exists():raise ValueError(f'Refusing overwrite: {target}')
        shutil.copyfile(here/source,root/target)
    models=root/'cvat/apps/engine/models.py'
    with models.open('a',encoding='utf-8',newline='\n') as f:
        f.write('''\n\nclass M44QCRun(TimestampedModel):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="m44_qc_runs")
    result_id = models.CharField(max_length=64)
    source_annotation_version = models.CharField(max_length=64)
    checker_version = models.CharField(max_length=80)
    payload = models.JSONField()
    rows = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=("task", "result_id"), name="m44_qc_run_unique")]


class M44QCReview(TimestampedModel):
    run = models.ForeignKey(M44QCRun, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    sample_id = models.CharField(max_length=120)
    verdict = models.CharField(max_length=24)
    reason = models.TextField()
    confidence = models.FloatField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=("run", "reviewer", "sample_id"), name="m44_qc_review_unique")]
''')
    replace('cvat/apps/engine/views.py','from cvat.apps.engine import backup, m44_review',
            'from cvat.apps.engine import backup, m44_review, m44_qc')
    # Place the action inside TaskViewSet, before its annotations action decorator.
    views=root/'cvat/apps/engine/views.py';text=views.read_text(encoding='utf-8')
    start=text.index('class TaskViewSet(')
    # Insert directly after class docstring-independent first method location.
    at=text.index('    def ',start)
    # A decorator may precede that method; insert before the first decorator or method.
    previous=text.rfind('\n    @',start,at)
    if previous!=-1:at=previous+1
    text=text[:at]+'''    @action(detail=True, methods=["GET", "POST"], url_path="m44-qc")
    def m44_qc(self, request: ExtendedRequest, pk: int):
        return m44_qc.qc(self.get_object(), request)

    @action(detail=True, methods=["GET", "PUT"], url_path="m44-qc-review")
    def m44_qc_review(self, request: ExtendedRequest, pk: int):
        return m44_qc.review(self.get_object(), request)

'''+text[at:]
    views.write_text(text,encoding='utf-8',newline='\n')
    permissions=root/'cvat/apps/engine/permissions.py';text=permissions.read_text(encoding='utf-8')
    start=text.index('class TaskPermission(');at=text.index('            ("annotations", "GET"): Scopes.VIEW_ANNOTATIONS,',start)
    text=text[:at]+'''            ("m44_qc", "GET"): Scopes.VIEW_ANNOTATIONS,
            ("m44_qc", "POST"): Scopes.UPDATE_ANNOTATIONS,
            ("m44_qc_review", "GET"): Scopes.VIEW_ANNOTATIONS,
            ("m44_qc_review", "PUT"): Scopes.VIEW_ANNOTATIONS,
'''+text[at:];permissions.write_text(text,encoding='utf-8',newline='\n')
    replace('cvat-ui/src/components/task-page/task-page.tsx',"import M44KittiTaskQC from './m44-kitti-task-qc';",
            "import M44KittiTaskQC from './m44-kitti-task-qc';\nimport M44ExactQC from './m44-exact-qc';\nimport M44ExactReview from './m44-exact-review';")
    replace('cvat-ui/src/components/task-page/task-page.tsx','<M44KittiTaskQC key={taskInstance.id} task={taskInstance} meta={taskMeta} />',
            '<><M44KittiTaskQC key={taskInstance.id} task={taskInstance} meta={taskMeta} /><M44ExactQC task={taskInstance} /><M44ExactReview task={taskInstance} /></>')
    name='cvat-ui/src/components/task-page/m44-kitti-task-qc.tsx'
    replace(name,"import type { Candidate, Sources } from 'utils/m44-kitti-task-qc';",
            "import type { Candidate, Sources } from 'utils/m44-kitti-task-qc';\nimport { loadQC, saveQC, cameraResult } from 'utils/m44-qc-api';")
    replace(name,'    const stop = useRef(false);','''    const [savedInfo, setSavedInfo] = useState('');
    const stop = useRef(false);
    useEffect(() => {
        let active = true;
        loadQC(task.id, 'kitti_camera').then(({ result: saved }) => {
            if (!active || !saved) return;
            setResult(cameraResult(saved));
            setSources(new Map(Object.entries(saved.payload.frames) as [string, Sources][]));
            setThreshold(String(saved.threshold));
            setSavedInfo(`Saved: ${saved.created_at}${saved.stale ? ' · STALE source annotations' : ''}`);
        }).catch((e) => { if (active) setError(`Persistence unavailable: ${String(e)}`); });
        return () => { active = false; };
    }, [task.id]);''')
    replace(name,'            if (!stop.current) setResult({ rows, issues, total: frames.length });','''            if (!stop.current) {
                if (issues.length) {
                    setResult({ rows, issues, total: frames.length });
                    setSavedInfo('Not saved: resolve frame/source errors first');
                } else {
                    const state = await loadQC(task.id, 'kitti_camera');
                    const payload = { schema_version: 1, mode: 'kitti_camera', threshold: value,
                        frames: Object.fromEntries(frames.map(({ id }) => [id, sources.get(id || '')])) };
                    const saved = await saveQC(task.id, payload, state.source_annotation_version);
                    setResult(cameraResult(saved)); setSavedInfo(`Saved: ${saved.created_at}`);
                }
            }
        } catch (e) {
            setError(`QC was not persisted: ${String(e)}`);''')
    replace(name,"                    </Typography.Text>\n                    <Space wrap>",
            "                    </Typography.Text>\n                    <Typography.Text>{savedInfo}</Typography.Text>\n                    <Space wrap>")


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path)
    apply(p.parse_args().checkout)
