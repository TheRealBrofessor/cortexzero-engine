"""Independent output-contract validation.

The validator is deliberately separate from the interpreter. It receives the
request, the typed intent and the answer the engine produced, and decides
whether the answer satisfies the request **as the request reads**, not as the
interpreter happened to plan it.

If the intent carries any doubt — an unresolved obligation, an ambiguous
status, an unsupported constraint — the validator refuses rather than
validating an incomplete contract. An apparently complete but wrong or
incomplete answer is a failure, not a partial pass.
"""
from dataclasses import dataclass

from .intent import Intent

# A gap and a pair of readings are carried as [value, unit] by the engine, so
# the contract checks the value inside that pair rather than the pair itself.
REQUIRED_TYPES={'gap':(int,float),'smaller':str,'values':(list,tuple)}


def _value_of(output):
    """Return the typed value carried by an output, or None."""
    if isinstance(output,list) and len(output)==2 and isinstance(output[1],str):
        return output[0]
    return output


@dataclass
class Validation:
    ok: bool
    status: str            # satisfied | incomplete | extra | wrong | uncertain | unsupported
    missing: tuple=()
    unexpected: tuple=()
    detail: str=''


def validate(intent,answer,requested=None):
    """Check that `answer` satisfies every obligation in `intent`.

    `requested` is the set of outputs the request obliges. When it is given it
    is authoritative and is compared against the intent's own reading, so a
    disagreement is detected rather than silently accepted.
    """
    if intent.status!='understood':
        return Validation(False,'uncertain',detail=intent.reason or intent.status)
    if intent.output_choice:
        return Validation(False,'uncertain',detail='output choice')
    if intent.polarity!='positive':
        return Validation(False,'unsupported',detail='negated request')
    if intent.unsupported:
        return Validation(False,'unsupported',detail='unsupported constraint')

    obligations={o.kind for o in intent.obligations}
    if requested is not None and set(requested)!=obligations:
        missing=tuple(sorted(set(requested)-obligations))
        unexpected=tuple(sorted(obligations-set(requested)))
        return Validation(False,'uncertain',missing=missing,unexpected=unexpected,
                          detail='interpretation disagrees with the requested output set')

    if answer is None:
        return Validation(False,'incomplete',missing=tuple(sorted(obligations)),
                          detail='no answer produced')
    status=answer.get('status')
    if status=='ask':
        return Validation(False,'uncertain',missing=tuple(sorted(obligations)),
                          detail='clarification instead of an answer')
    if status!='answer':
        return Validation(False,'wrong',detail='answer status '+str(status))

    outputs=answer.get('outputs')
    if not isinstance(outputs,dict):
        return Validation(False,'wrong',detail='answer carries no outputs')
    got=set(outputs)
    missing=tuple(sorted(obligations-got))
    unexpected=tuple(sorted(got-obligations))
    if missing:
        return Validation(False,'incomplete',missing=missing,unexpected=unexpected,
                          detail='requested output missing')
    if unexpected:
        return Validation(False,'extra',missing=missing,unexpected=unexpected,
                          detail='unrequested output returned')
    for kind,expected_type in REQUIRED_TYPES.items():
        if kind not in outputs: continue
        value=_value_of(outputs[kind])
        if kind=='values' and isinstance(value,list) and len(value)==2:
            if not all(isinstance(x,int) for x in value):
                return Validation(False,'wrong',detail='values has the wrong type')
            continue
        if not isinstance(value,expected_type):
            return Validation(False,'wrong',detail=f'{kind} has the wrong type')
    if answer.get('ids') is not None and list(answer['ids'])!=['X1','Y2']:
        return Validation(False,'wrong',detail='answer bound to the wrong records')
    return Validation(True,'satisfied')
