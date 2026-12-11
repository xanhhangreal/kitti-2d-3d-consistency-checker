import copy
import pytest
from integration.natural_review import adjudicate
from kitti_checker.threshold_tradeoff import analyze
from kitti_checker.reprojection_eval import evaluate
from kitti_checker.corruption_contract import validate_operations


def review(who,verdict):
    return dict(packet_id='p',reviewer_id=who,blind_attestation=True,
                decisions=[dict(case_id='a',verdict=verdict,reason='human evidence',confidence=.8)])


def test_natural_empty_means_pending_not_ground_truth():
    r=adjudicate(dict(packet_id='p',cases=[dict(case_id='a')]),[],[])
    assert r['pending']==['a'] and r['confirmed']=={} and r['natural_metrics'] is None


def test_two_reviewers_agree():
    r=adjudicate(dict(packet_id='p',cases=[dict(case_id='a')]),[review('r1','khớp'),review('r2','khớp')],[])
    assert r['pending']==[] and r['confirmed']['a']['provenance']=='two_blind_reviews_agree'


def test_conflict_requires_independent_adjudication():
    packet=dict(packet_id='p',cases=[dict(case_id='a')]);reviews=[review('r1','khớp'),review('r2','lệch rõ')]
    assert adjudicate(packet,reviews,[])['pending']==['a']
    verdict=dict(packet_id='p',case_id='a',adjudicator_id='r3',review_status='accepted',verdict='chưa đủ căn cứ',reason='ambiguous')
    r=adjudicate(packet,reviews,[verdict]);assert r['pending']==[] and r['disagreements']==['a']
    verdict['adjudicator_id']='r1'
    with pytest.raises(ValueError):adjudicate(packet,reviews,[verdict])


@pytest.mark.parametrize('change',['duplicate_reviewer','unblinded','wrong_packet','unknown_case'])
def test_natural_provenance_rejected(change):
    reviews=[review('r1','khớp'),review('r2','khớp')]
    if change=='duplicate_reviewer':reviews[1]['reviewer_id']='r1'
    if change=='unblinded':reviews[1]['blind_attestation']=False
    if change=='wrong_packet':reviews[1]['packet_id']='other'
    if change=='unknown_case':reviews[1]['decisions'][0]['case_id']='b'
    with pytest.raises(ValueError):adjudicate(dict(packet_id='p',cases=[dict(case_id='a')]),reviews,[])


def test_tradeoff_is_validation_only_and_not_deployment_selection():
    rows=[dict(split='validation',eligible=True,is_corrupted=p,iou=i,projection_valid=True,
               object_key='000001/K1',error_type='translation' if p else 'clean',severity='x' if p else 'clean')
          for p,i in [(False,.98),(True,.5)]]
    r=analyze(rows)
    assert r['deployment_threshold'] is None and len(r['tradeoff'])==100
    assert r['tradeoff'][98]['eligible_clean_anchor']['fpr']==1
    assert r['tradeoff'][84]['sample_level']['recall']==1
    rows[0]['split']='test'
    with pytest.raises(ValueError):analyze(rows)


def test_reprojection_review_status_and_visibility_counts():
    point=dict(frame_id='000001',point_id='a',xyz_velodyne=[0,0,10],u_reference=0,v_reference=0,
               visibility='occluded',confidence=.9,annotator_id='human',review_status='pending',
               reference_source='independent_manual',landmark_kind='lidar_physical_point')
    r=evaluate([point],{})
    assert r['mean'] is None and r['valid']==0 and r['rejected']==1
    assert r['visibility_statistics']=={'occluded':1}
    point['adjudication_status']='accepted'
    with pytest.raises(ValueError):evaluate([point],{})


@pytest.mark.parametrize('seed',[True,'42',None,42.0])
def test_seed_must_be_integer(seed):
    with pytest.raises(ValueError):
        validate_operations(dict(type='rotation',seed=seed,operations=[dict(kind='rotation',degrees=20)]),42)
