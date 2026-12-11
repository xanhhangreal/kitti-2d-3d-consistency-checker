"""Assemble the blocked release record from independently rerun evidence.

This does not rerun tests or approve a release. CVAT observations are recorded in
cvat-observations.json by the operator after browser/API verification.
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def main():
    out = Path('outputs/evaluation')
    def read(name):
        return json.loads((out/name).read_text(encoding='utf-8'))
    def git(*args):
        return subprocess.check_output(['git',*args],text=True).strip()
    audit = read('independent-audit-v2/audit.json')
    pilot = read('independent-audit-v2/pilot/synthetic_pilot.json')
    tests = {}
    for name in ('baseline','ai1','ai2-focused','merge-ai1','contract-v2','final-branch-real'):
        root = ET.parse(out/'logs'/f'{name}.xml').getroot()
        cases = list(root.iter('testcase'))
        failures = [dict(name=c.get('name'),classname=c.get('classname'),
                         message=c.find('failure').get('message')) for c in cases if c.find('failure') is not None]
        skipped = sum(c.find('skipped') is not None for c in cases)
        errors = sum(c.find('error') is not None for c in cases)
        tests[name] = dict(total=len(cases),passed=len(cases)-len(failures)-skipped-errors,
                           failed=len(failures),skipped=skipped,errors=errors,failures=failures,
                           junit=f'logs/{name}.xml',log=f'logs/{name}.txt')
    assert (tests['ai2-focused']['passed'], tests['contract-v2']['failed']) == (43,7)
    candidates = Path(audit['candidate'])
    code = read('independent-audit-v2/candidate_hashes_before.json')
    code_matches = all((candidates/name).is_file() and hashlib.sha256((candidates/name).read_bytes()).hexdigest()==value
                       for name,value in code.items())
    assert code_matches, 'Candidate changed since audit; rerun before recording results'
    gates = {
        'A':dict(status='FAIL',reason='AI 2 functionality is still uncommitted: branch tip contains AI 1 only. Source worktrees preserved.'),
        'B':dict(status='FAIL',reason='Reviewed dataset passes complete replay/hashes/mapping; adapter fails relative-path and corruption metadata rejection.'),
        'C':dict(status='FAIL',reason='Malformed cuboids are scored; exact-vertex dataset has no native CVAT adapter; Task QC results disappear after reload.'),
        'D':dict(status='FAIL',reason='43 existing candidate tests pass; 7 of 20 additional contract tests fail.'),
        'E':dict(status='PASS',reason='Metrics independently recounted; synthetic/natural separated; independent reprojection and natural metrics stay null. 0.99 is not approved for deployment.'),
        'F':dict(status='PASS',reason='Final report, machine-readable comparison, reproduction, failure evidence and limitations recorded; README/HANDOFF updated on integration branch only.')}
    test = pilot['splits']['test']
    report = dict(schema_version='m44.final_integration.v1',generated_utc=datetime.now(timezone.utc).isoformat(),
        decision='BLOCKED_DO_NOT_MERGE',
        branches=dict(base_main_commit=git('rev-parse','main'),remote_main_commit=git('rev-parse','xanhhangreal/main'),
                      ai1_commit=git('rev-parse','feature/m44-synthetic-kitti-data'),
                      ai2_branch_commit=git('rev-parse','feature/m44-checker-evaluation'),ai2_implementation_commit=None,
                      ai2_worktree_status=subprocess.check_output(['git','status','--short'],cwd=candidates,text=True).splitlines(),
                      ai2_candidate_hashes=code,ai2_unchanged_since_audit=code_matches,
                      integration_branch='integration/m44-final-validation',
                      integration_merge_commit='b1b14a32f337ddf850c6010056fb20c7a4ca5cb5',
                      merge_conflicts=[],ai1_merged=True,ai2_merged=False,main_merged=False,main_merge_commit=None,remote_push=False),
        dataset=audit,
        source_hashes_before=read('independent-audit-v2/source_hashes_before.json'),
        source_hashes_after=read('independent-audit-v2/source_hashes_after.json'),
        checker=dict(score='image-clipped envelope IoU',all_statuses=dict(PASS=1,FLAG=3885,REVIEW=5226),
                     test_statuses=dict(PASS=0,FLAG=1005,REVIEW=938),unscorable=20,projection_invalid=2,
                     valid_input_projection='PASS',malformed_cuboid_validation='FAIL',offline_viewer='PASS',
                     input_scope='AI 1 reviewed dataset + hash-pinned AI 2 uncommitted working copy, not a completed two-branch merge'),
        metrics=dict(sample_sha256=pilot['sample_sha256'],threshold=.99,threshold_source='validation',
                     objective='max F1, then fewer FP, then lower threshold; grid .01..1',threshold_deployment_approved=False,
                     baseline_threshold=.85,test_baseline=test['operational_085'],test_pilot=test['all'],
                     test_eligible_only=test['eligible_only'],splits=pilot['splits'],
                     independent_reprojection=dict(mean=None,median=None,p95=None,valid_correspondences=0),
                     natural=read('natural-abc.json'),
                     formulas=dict(precision='TP/(TP+FP)',recall='TP/(TP+FN)',f1='2TP/(2TP+FP+FN)',fpr='FP/(FP+TN)'),
                     review_policy='REVIEW positive=FN, negative=TN for binary alarm metric; TN is not proof of correctness'),
        tests=dict(runs=tests,unique_candidate_tests=dict(total=63,passed=56,failed=7,skipped=0,errors=0),
                   regression='PASS: all 31 baseline tests retained',integration='FAIL',
                   initial_collection_error='Unscoped pytest scanned old output folders and hit three Windows permission errors; tests-only invocation passes.'),
        historical=dict(real_fixture=dict(injected=6,detected=5,exact_report_equal=True),
                        drawn_fixture=dict(injected=5,detected=4,exact_report_equal=True),
                        oracle_restoration_is_automatic_correction=False),
        cvat=read('cvat-observations.json'),release_gates=gates,
        known_limitations=['Uncommitted AI 2 implementation not merged.',
            'Seven candidate contract failures: three malformed-cuboid, two nonrelative-path, two invalid-operation cases.',
            'Native full-vertex synthetic dataset integration and QC-result persistence absent.',
            'Pilot 0.99 has 15/15 eligible clean false alarms; no useful operational discrimination demonstrated.',
            '180-degree heading and other 3D ambiguity cannot generally be resolved by 2D envelope IoU.',
            '110 natural paired verdicts pending; zero accepted independent 2D/3D landmarks.',
            'No fresh native CVAT image build; existing isolated images tested, production untouched.'])
    with (out/'final_integration.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(report,stream,indent=2,ensure_ascii=False,allow_nan=False)
        stream.write('\n')
    base, current = test['operational_085'], test['all']
    with (out/'final_comparison.csv').open('x',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['metric','baseline','pilot','status','baseline_numerator','baseline_denominator',
                         'pilot_numerator','pilot_denominator','formula','cohort'])
        for name,formula,num,den in [('synthetic_mismatch_recall','TP/(TP+FN)',lambda m:m['tp'],lambda m:m['tp']+m['fn']),
                                   ('precision','TP/(TP+FP)',lambda m:m['tp'],lambda m:m['tp']+m['fp']),
                                   ('f1','2TP/(2TP+FP+FN)',lambda m:2*m['tp'],lambda m:2*m['tp']+m['fp']+m['fn']),
                                   ('fpr','FP/(FP+TN)',lambda m:m['fp'],lambda m:m['fp']+m['tn'])]:
            key='recall' if name=='synthetic_mismatch_recall' else name
            writer.writerow([name,base[key],current[key],'Measured',num(base),den(base),num(current),den(current),formula,
                             'same held-out test: 1914 corrupted + 29 clean; baseline=.85 pilot=.99'])
        writer.writerow(['natural_mismatch_recall','N/A','N/A','N/A',0,0,0,0,'TP/(TP+FN)','110 pending, zero confirmed paired verdicts'])
        for stat in ('mean','median','p95'):
            writer.writerow([f'independent_reprojection_{stat}_px','N/A','N/A','N/A',0,0,0,0,
                             f'{stat} Euclidean residual of independent correspondences','zero accepted correspondences'])
    print(json.dumps(dict(decision=report['decision'],tests=report['tests']['unique_candidate_tests'],gates=gates),indent=2))


if __name__=='__main__':
    main()
