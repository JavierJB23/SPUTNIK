"""FIX01: academic byte identity is independent from text parsing and Git EOL."""
import hashlib
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest
from tools import create_curriculum as curriculum
from sputnik.exchange import load

ROOT = Path(__file__).resolve().parents[1]
OFF = ROOT / 'examples' / 'block02' / curriculum.NAME


def test_approved_lf_exact_sha():
    raw = curriculum.verify_source()
    assert b'\r' not in raw
    assert hashlib.sha256(raw).hexdigest() == curriculum.APPROVED_SOURCE_SHA256
    assert curriculum.extract() == load(OFF)[1]['entities']


def test_crlf_normalization_is_parse_only():
    raw = curriculum.verify_source()
    crlf = raw.replace(b'\n', b'\r\n')
    assert crlf != raw
    assert curriculum.normalize_text(crlf) == curriculum.normalize_text(raw)
    assert hashlib.sha256(crlf).hexdigest() != curriculum.APPROVED_SOURCE_SHA256


def test_crlf_explicit_integrity_rejection(tmp_path, monkeypatch):
    path = tmp_path / curriculum.SRC.name
    path.write_bytes(curriculum.verify_source().replace(b'\n', b'\r\n'))
    monkeypatch.setattr(curriculum, 'SRC', path)
    with pytest.raises(curriculum.CurriculumIntegrityError, match='Solo difieren saltos CRLF'):
        curriculum.extract()
    assert b'\r\n' in path.read_bytes()  # no silent rewrite


@pytest.mark.parametrize('before,after', [
    ('El alfabeto cirílico', 'El alfabeto modificado'),
    ('Русский алфавит', 'Русский алфавит изменён'),
    ('е\u0301хать', 'ехать'),
])
def test_real_academic_changes_rejected(tmp_path, monkeypatch, before, after):
    raw = curriculum.verify_source()
    assert before.encode() in raw
    path = tmp_path / curriculum.SRC.name
    path.write_bytes(raw.replace(before.encode(), after.encode(), 1))
    monkeypatch.setattr(curriculum, 'SRC', path)
    with pytest.raises(curriculum.CurriculumIntegrityError, match='contenido o la codificación'):
        curriculum.extract()


def test_all_fields_and_provenance_match_package():
    entities = curriculum.extract()
    assert len(entities) == 155
    assert Counter(e['kind'] for e in entities)['lesson'] == 32
    assert entities == load(OFF)[1]['entities']
    assert entities[0]['data']['source_sha256'] == curriculum.APPROVED_SOURCE_SHA256
    reference = curriculum.SRC.name + ' · SHA-256 ' + curriculum.APPROVED_SOURCE_SHA256
    assert all(reference in e['references'] for e in entities)
    for lesson in (e for e in entities if e['kind'] == 'lesson'):
        fields = lesson['data']['curriculum_fields']
        assert set(fields) == {f'{i:02d}' for i in range(1, 19)}
        assert fields['01']['value'].split(' — ', 1)[1] == lesson['title']
        assert fields['02']['value'] == lesson['title_ru']
    assert next(e for e in entities if e['id'] == 'a1-official-l01')['title_ru'] == 'Русский алфавит'
    assert 'е\u0301хать' in next(e for e in entities if e['id'] == 'a1-official-l15')['data']['curriculum_fields']['11']['value']
    assert curriculum.normalize_text('Ё/ё — Москва\u0301\r\nПривет'.encode()) == 'Ё/ё — Москва\u0301\nПривет'


@pytest.mark.parametrize('autocrlf', ['true', 'false', 'input'])
def test_git_checkout_preserves_official_bytes(tmp_path, autocrlf):
    # Real Git index and checkout, not a string mock. Git is mandatory in CI.
    repo = tmp_path / 'репозиторий con espacios'
    repo.mkdir()
    def git(*args):
        return subprocess.run(['git', *args], cwd=repo, check=True, capture_output=True).stdout
    git('init', '-q')
    git('config', 'core.autocrlf', autocrlf)
    git('config', 'core.safecrlf', 'false')
    git('config', 'core.attributesfile', str(repo / 'empty-global-attributes'))
    shutil.copyfile(ROOT / '.gitattributes', repo / '.gitattributes')
    paths = [p.relative_to(ROOT) for p in (ROOT / 'sources').iterdir() if p.is_file()]
    paths.append(OFF.relative_to(ROOT))
    for rel in paths:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, repo / rel)
    control = repo / 'unprotected.txt'
    control.write_bytes(b'first\nsecond\n')
    git('add', '--', '.gitattributes', 'sources', OFF.relative_to(ROOT).as_posix(), control.name)
    for rel in paths:
        assert git('check-attr', 'text', '--', rel.as_posix()).rstrip().endswith(b': unset')
        (repo / rel).unlink()
    control.unlink()
    git('checkout-index', '--force', '--all')
    for rel in paths:
        assert (repo / rel).read_bytes() == (ROOT / rel).read_bytes(), rel
    assert control.read_bytes() == (b'first\r\nsecond\r\n' if autocrlf == 'true' else b'first\nsecond\n')
    assert curriculum.verify_source(repo / curriculum.SRC.relative_to(ROOT)) == curriculum.verify_source()
