"""Reviewed, local procedures. Evidence is data, never instructions."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3

KINDS = {'topup': 'quantity', 'smaller': 'site'}
VERSION = sha256(Path(__file__).read_bytes()).hexdigest()
ROW = re.compile(r'([A-Za-z][\w-]*) ([A-Z][0-9]+) (verified|draft) ([0-9]{1,12})', re.ASCII)


def _read(path, pair):
    if len(pair) != 2 or len(set(pair)) != 2:
        raise ValueError('scope')
    if not path.is_file():
        raise ValueError('missing')
    with path.open('rb') as f:
        raw = f.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('oversize')
    rows, names = {}, {}
    for line, text in enumerate(raw.decode('utf8').splitlines(), 1):
        if not text.strip():
            continue
        match = ROW.fullmatch(text)
        if not match:
            raise ValueError('invalid row')
        name, key, state, value = match.groups()
        if state == 'draft':
            continue
        if key in rows or name.casefold() in names:
            raise ValueError('conflict')
        rows[key] = (name, int(value), line)
        names[name.casefold()] = key
    if not all(key in rows for key in pair):
        raise ValueError('missing')
    return sha256(raw).hexdigest(), [rows[key] for key in pair]


def _compute(method, rows):
    a, b = rows
    if method == 'topup':
        return abs(a[1] - b[1])
    if method == 'smaller' and a[1] != b[1]:
        return min(rows, key=lambda row: row[1])[0]
    raise ValueError('ambiguous')


class Memory:
    """Use a trusted, private SQLite file outside the evidence directory."""
    def __init__(self, db):
        self.db = Path(db)
        self.db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not self.db.exists():
            self.db.touch(mode=0o600, exist_ok=True)
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute("""CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP,
                scope TEXT, status TEXT, detail TEXT)""")
            c.execute('CREATE INDEX IF NOT EXISTS by_scope ON events(scope, id)')

    def history(self):
        with closing(sqlite3.connect(self.db)) as c:
            return [dict(id=i, at=t, scope=json.loads(s), status=k, detail=json.loads(d))
                    for i, t, s, k, d in c.execute('SELECT * FROM events ORDER BY id')]

    def approve(self, question, note, pair, method, expected):
        result = self._event('approve', question, note, pair, KINDS[method], method, expected)
        if not result['validated']:
            raise ValueError(result['status'])
        return result

    def ask(self, question, note, pair, kind):
        return self._event('ask', question, note, pair, kind)

    def revoke(self, question, note, pair):
        return self._event('revoke', question, note, pair, None)

    def _event(self, action, question, note, pair, kind, method=None, expected=None):
        path = Path(note).resolve()
        text = ' '.join(question.split()).casefold()
        if not text or path == self.db.resolve():
            raise ValueError('invalid scope')
        scope = json.dumps([text, str(path), list(pair)])
        detail = dict(version=VERSION, kind=kind, action=action)
        with closing(sqlite3.connect(self.db, timeout=3)) as c, c:
            c.execute('BEGIN IMMEDIATE')
            try:
                if action == 'revoke':
                    status = 'revoked'
                else:
                    if action == 'ask':
                        row = c.execute("SELECT id,status,detail FROM events WHERE scope=? "
                                        "AND status IN ('approved','revoked') ORDER BY id DESC LIMIT 1",
                                        (scope,)).fetchone()
                        if not row or row[1] != 'approved':
                            raise ValueError('unreviewed')
                        previous = json.loads(row[2])
                        detail['approval'] = row[0]
                        method = previous['method']
                        if previous['version'] != VERSION or KINDS.get(method) != kind:
                            raise ValueError('review required')
                    detail['method'] = method
                    digest, rows = _read(path, pair)
                    detail.update(sha256=digest, lines=[r[2] for r in rows], names=[r[0] for r in rows])
                    if action == 'ask' and previous['names'] != detail['names']:
                        raise ValueError('identity changed')
                    result = _compute(method, rows)
                    if action == 'approve' and (type(expected) is not type(result) or result != expected):
                        raise ValueError('example failed')
                    status = 'approved' if action == 'approve' else 'answered'
            except (UnicodeError, OSError):
                status = 'unreadable'
            except ValueError as error:
                status = str(error)
            event = c.execute('INSERT INTO events(scope,status,detail) VALUES(?,?,?)',
                              (scope, status, json.dumps(detail))).lastrowid
        out = dict(event=event, status=status, validated=status in ('approved', 'answered'), **detail)
        if status == 'answered':
            out.update(result=result, sources=[str(path)], tier=0)
        return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=Path.home()/'.local/share/cortexzero/procedures/history.db')
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('history')
    for name in ('approve', 'ask', 'revoke'):
        sub = commands.add_parser(name)
        sub.add_argument('note')
        sub.add_argument('pair', nargs=2)
        sub.add_argument('question')
        if name == 'approve':
            sub.add_argument('method', choices=KINDS)
            sub.add_argument('expected')
        if name == 'ask':
            sub.add_argument('kind', choices=KINDS.values())
    args = vars(parser.parse_args())
    action = args.pop('action')
    try:
        if args.get('method') == 'topup':
            args['expected'] = int(args['expected'])
        out = getattr(Memory(args.pop('db')), action)(**args)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(out, indent=2))
    return int(action == 'ask' and not out['validated'])


if __name__ == '__main__':
    raise SystemExit(main())
