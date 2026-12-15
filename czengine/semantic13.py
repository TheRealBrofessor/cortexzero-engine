"""Semantic dispatch: bridge the typed intent to the reviewed execution bundle.

The reviewed bundle (`czengine.transfer.ReviewedBundle`) already knows how to
compute an approved plan against a ledger snapshot. This module only decides
**which plan** the request obliges, and then hands that plan to the existing
reviewed machinery. It does not compute anything itself and it does not widen
any approval.
"""
from .intent import interpret
from .contract import validate

PLAN_FOR={'gap':'gap','smaller':'smaller','values':'values'}


def plan_for(intent):
    """Return the bundle plan string for an understood intent, or 'ask'."""
    if intent.status!='understood': return 'ask'
    kinds=frozenset(o.kind for o in intent.obligations)
    if not kinds: return 'ask'
    return '+'.join(k for k in ('gap','smaller','values') if k in kinds)


def interpret_and_plan(q):
    """Interpret a request and return (intent, plan)."""
    intent=interpret(q)
    return intent,plan_for(intent)


def dispatch(q,policy):
    """Interpret, execute the approved plan, then validate the answer.

    The validator runs on the produced answer, so a plan that lost an
    obligation is caught rather than returned as a complete answer.
    """
    intent,plan=interpret_and_plan(q)
    if plan=='ask':
        return dict(status='ask',reason=intent.reason or intent.status,intent=intent.explain())
    answer=policy.execute(plan)
    verdict=validate(intent,answer)
    if not verdict.ok:
        return dict(status='ask',reason=verdict.status,validation=verdict.__dict__,
                    intent=intent.explain())
    return answer
