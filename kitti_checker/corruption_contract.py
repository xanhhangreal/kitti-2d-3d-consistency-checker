"""Validate/replay the existing AI 1 operation contract (not a generator)."""
import math
import numpy as np

FAMILIES = {'translation','dimension','rotation','vertical','compound'}
COMPOUNDS = {('translation','rotation'),('translation','dimension'),('rotation','dimension'),
             ('translation','rotation','dimension'),('translation','dimension','vertical')}


def finite_number(value):
    return type(value) in (int,float) and math.isfinite(value)


def validate_operations(corruption, seed):
    if type(seed) is not int or not isinstance(corruption,dict) or type(corruption.get('seed')) is not int or corruption['seed'] != seed:
        raise ValueError('corruption.seed: expected integer manifest seed')
    family,ops = corruption.get('type'),corruption.get('operations')
    if family not in FAMILIES or not isinstance(ops,list) or not ops:
        raise ValueError('corruption: invalid family or operations')
    kinds=[]
    for index,op in enumerate(ops):
        prefix=f'corruption.operations[{index}]'
        if not isinstance(op,dict):
            raise ValueError(prefix+': expected object')
        kind=op.get('kind')
        required={'translation':{'kind','axis','axis_index','meters'},
                  'vertical':{'kind','axis','axis_index','meters'},
                  'dimension':{'kind','axis','local_axis','factor'},
                  'rotation':{'kind','degrees'},'swap_width_length':{'kind'}}.get(kind)
        if required is None or set(op)!=required:
            raise ValueError(prefix+': unknown operation or missing/unrecognized parameters')
        if kind in ('translation','vertical'):
            axis=op['axis_index']
            if type(axis) is not int or axis not in range(3) or op['axis']!='xyz'[axis] or not finite_number(op['meters']):
                raise ValueError(prefix+': invalid meter offset or LiDAR axis')
            if kind=='vertical' and axis!=2:
                raise ValueError(prefix+': vertical must use LiDAR Z')
        elif kind=='dimension':
            axis=op['local_axis']
            if type(axis) is not int or axis not in range(3) or op['axis']!=('length','width','height')[axis] or not finite_number(op['factor']) or op['factor']<=0:
                raise ValueError(prefix+': invalid positive dimension scale or local axis')
        elif kind=='rotation' and not finite_number(op['degrees']):
            raise ValueError(prefix+': invalid angle in degrees')
        kinds.append('dimension' if kind=='swap_width_length' else kind)
    if (family=='compound' and tuple(kinds) not in COMPOUNDS) or (family!='compound' and kinds!=[family]):
        raise ValueError('corruption.type: inconsistent ordered operation family')
    return ops


def replay_operations(vertices, ops):
    result=np.asarray(vertices,dtype=float).copy()
    for op in ops:
        kind=op['kind']
        if kind in ('translation','vertical'):
            result[:,op['axis_index']]+=op['meters']
        elif kind=='rotation':
            angle=math.radians(op['degrees']);c,s=math.cos(angle),math.sin(angle)
            center=result.mean(axis=0)
            result=(result-center)@np.array(((c,-s,0),(s,c,0),(0,0,1))).T+center
        else:
            length=np.linalg.norm(result[3]-result[0]);width=np.linalg.norm(result[0]-result[1])
            scales=[(op['local_axis'],op['factor'])] if kind=='dimension' else [(0,width/length),(1,length/width)]
            center=result.mean(axis=0)
            for axis,factor in scales:
                basis=(result[3]-result[0],result[0]-result[1],result[0]-result[4])
                norm=np.linalg.norm(basis[axis])
                if norm<=1e-12:
                    raise ValueError('corruption: degenerate local axis')
                direction=basis[axis]/norm
                result+=np.outer((result-center)@direction*(factor-1),direction)
    if not np.isfinite(result).all():
        raise ValueError('corruption: nonfinite replay')
    return result
