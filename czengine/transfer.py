"""Opt-in review of closed measurement operations, not arbitrary instructions."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from .procedures import Memory, _compute

VERSION = sha256(Path(__file__).read_bytes()+Path(__file__).with_name('procedures.py').read_bytes()).hexdigest()
UNITS = {'stock': {'units'}, 'disk': {'GiB', 'MiB'}, 'ram': {'GiB', 'MiB'}}
ROW = re.compile(r'([A-Za-z]+) ([A-Z][0-9]+) (verified|draft) (stock|disk|ram) (units|GiB|MiB) ([0-9]{1,12})')
WORD = r'([a-z]+|[a-z][0-9]+)'
RULES = {
    'gap': [f'absolute difference between {WORD} and {WORD}',
            f'what is the gap between {WORD} and {WORD}',
            f'how far apart are {WORD} and {WORD}'],
    'smaller': [f'which is smaller, {WORD} or {WORD}',
                f'which has less, {WORD} or {WORD}',
                f'which has the lower value, {WORD} or {WORD}']}


def parse(question):
    if not question.isascii() or len(question)>256:
        raise ValueError('unsupported wording')
    text = ' '.join(question.lower().split()).removesuffix('?')
    for method, patterns in RULES.items():
        for index, pattern in enumerate(patterns):
            match = re.fullmatch(pattern,text)
            if match:
                return method,index,match.groups()
    raise ValueError('unsupported wording')


def evaluate(note, method, names, result):
    if not note.is_file(): raise ValueError('missing source')
    with note.open('rb') as f: raw = f.read(1048577)
    if len(raw)>1048576: raise ValueError('oversize')
    result['digest']=sha256(raw).hexdigest()
    aliases={}
    for line,text in enumerate(raw.decode('ascii').splitlines(),1):
        if not text.strip(): continue
        match=ROW.fullmatch(text)
        if not match: raise ValueError('invalid record')
        name,key,state,metric,unit,n=match.groups()
        if state=='draft': continue
        if unit not in UNITS[metric]: raise ValueError('incompatible unit')
        for alias in (name.lower(),key.lower()):
            if alias in aliases: raise ValueError('conflict')
            aliases[alias]=(name,int(n),line,key,metric,unit)
    if not all(x in aliases for x in names): raise ValueError('missing operand')
    a,b=[aliases[x] for x in names]
    if a[3]==b[3] or a[4:]!=b[4:]: raise ValueError('scope mismatch')
    value=_compute('topup' if method=='gap' else method,[a,b])
    result.update(status='answer',value=value,unit=a[5] if method=='gap' else 'name',
                  ids=[a[3],b[3]],lines=[a[2],b[2]],metric=a[4])


class Policy:
    """A trusted reviewer authorizes the whole rule family for one ledger path."""
    def __init__(self,db,note):
        self.note=Path(note).resolve()
        if Path(db).resolve()==self.note: raise ValueError('separate DB required')
        self.db=Memory(db).db

    def _scope(self,method):
        return json.dumps(['typed-v1',str(self.note),method])

    def approve(self,method,question,expected):
        found,_,names=parse(question)
        if found!=method: raise ValueError('wrong operation')
        probe={}
        evaluate(self.note,method,names,probe)
        if type(expected)!=type(probe['value']) or expected!=probe['value']:
            raise ValueError('failed demonstration')
        self._record(method,'allow',dict(version=VERSION,question=question,digest=probe['digest']))

    def revoke(self,method):
        self._record(method,'withdraw',{})

    def _record(self,method,status,data):
        with closing(sqlite3.connect(self.db,timeout=3)) as c,c:
            c.execute('INSERT INTO events(scope,status,detail) VALUES(?,?,?)',
                      (self._scope(method),status,json.dumps(data)))

    def ask(self,question,*,first_only=False):
        result={'status':'ask'}
        try:
            method,index,names=parse(question)
            if first_only and index: raise ValueError('template not reviewed')
            with closing(sqlite3.connect(self.db,timeout=3)) as c,c:
                c.execute('BEGIN IMMEDIATE')
                review=c.execute('SELECT id,status,detail FROM events WHERE scope=? ORDER BY id DESC LIMIT 1',
                                 (self._scope(method),)).fetchone()
                if not review or review[1]!='allow' or json.loads(review[2])['version']!=VERSION:
                    raise ValueError('review required')
                result.update(approval=review[0],method=method,source=self.note.name)
                evaluate(self.note,method,names,result)
        except UnicodeError:
            return {'status':'ask','reason':'invalid encoding'}
        except ValueError as exc:
            result['reason']=str(exc)
        return result
