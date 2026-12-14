"""Distribution contract: a real ZIP, exact member list, reports and checksums."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, is_zipfile

import pytest

BENCH = Path(__file__).resolve().parents[1] / 'bench'


@pytest.mark.parametrize('study', ['round13', 'round14'])
def test_publication(study):
    root = BENCH / study
    path = root / f'{study}-evidence.zip'
    assert is_zipfile(path)
    manifest = root / 'MANIFEST.sha256.json'
    files = json.loads(manifest.read_bytes())['files']
    assert 'REPORT.md' in files
    with ZipFile(path) as archive:
        expected = {f'{study}/{name}' for name in [*files, manifest.name]}
        assert len(archive.namelist()) == len(expected)
        assert set(archive.namelist()) == expected
        assert archive.read(f'{study}/{manifest.name}') == manifest.read_bytes()
        for name, digest in files.items():
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            payload = archive.read(f'{study}/{name}')
            assert sha256(payload).hexdigest() == digest, name
            if name in ('REPORT.md', 'CORRECTION.md'):
                assert payload == (root / name).read_bytes()
    assert (root / 'SHA256SUMS').read_text() == f'{sha256(path.read_bytes()).hexdigest()}  {path.name}\n'
