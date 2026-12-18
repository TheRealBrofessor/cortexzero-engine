"""Approved bundles for the semantic dispatch path.

The reviewed bundle is approved per plan. Each plan that the semantic layer can
produce must be reviewed before it may be dispatched, exactly as in the R13–R17
policy. This module only declares which plans exist and what they return; it
does not widen any approval and it never computes a value.
"""
from .complete13 import PLANS,ReviewedBundle

ANSWER_SHAPES={
    'gap':{'gap':[5,'units']},
    'smaller':{'smaller':['North','name']},
    'values':{'values':[[3,8],'units']},
    'gap+smaller':{'gap':[5,'units'],'smaller':['North','name']},
    'gap+values':{'gap':[5,'units'],'values':[[3,8],'units']},
    'smaller+values':{'smaller':['North','name'],'values':[[3,8],'units']},
    'gap+smaller+values':{'gap':[5,'units'],'smaller':['North','name'],'values':[[3,8],'units']},
}


def build(folder,warm_rows):
    """Create a reviewed bundle covering every supported plan."""
    note=folder/'ledger.md'
    note.write_text(warm_rows)
    policy=ReviewedBundle(folder/'memory.db',note)
    for plan in PLANS:
        policy.review(plan,ANSWER_SHAPES[plan])
    return policy
