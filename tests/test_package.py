from pathlib import Path
import hashlib,json,zipfile
import pytest
from sputnik.package import validate_package,PackageError,parse_json
from sputnik.paths import BASE
from jsonschema import Draft202012Validator
EXAMPLES=Path(__file__).resolve().parents[1]/'examples'

def test_schemas():
    for f in (BASE/'schemas').glob('*.json'): Draft202012Validator.check_schema(json.loads(f.read_text(encoding='utf-8')))

def test_valid():
    m,c=validate_package(EXAMPLES/'valid-demo.most')
    assert m['editorial_status']=='technical_fixture'
    assert c['theory'][0]['blocks'][2]['rows'][1][0]=='Москва́'
    assert c['practice'][1]['accepted']==['ё']

@pytest.mark.parametrize('name',['invalid-hash.most','invalid-path.most','invalid-reference.most'])
def test_invalid(name):
    with pytest.raises(PackageError):validate_package(EXAMPLES/name)

def mutate(tmp_path,fn):
    with zipfile.ZipFile(EXAMPLES/'valid-demo.most') as z:m=json.loads(z.read('manifest.json')); c=json.loads(z.read('content.json'))
    fn(m,c); raw=json.dumps(c,ensure_ascii=False).encode(); m['content_sha256']=hashlib.sha256(raw).hexdigest()
    p=tmp_path/'prueba ё.most'
    with zipfile.ZipFile(p,'w') as z:z.writestr('manifest.json',json.dumps(m)); z.writestr('content.json',raw)
    return p

@pytest.mark.parametrize('fn',[
    lambda m,c:m.update(schema_version='2.0'),
    lambda m,c:c['lesson'].update(module_id='unknown'),
    lambda m,c:c['practice'][0].update(correct_option_id='unknown'),
    lambda m,c:c['practice'][0].update(objective_id='unknown'),
    lambda m,c:c['practice'][0].update(theory_ids=['unknown']),
    lambda m,c:c['theory'][0]['blocks'][2]['rows'].append(['extra']),
    lambda m,c:c['practice'].append(c['practice'][0]),
    lambda m,c:m.update(required_capabilities=[]),
    lambda m,c:m.update(resources=[{'path':'malware.exe'}]),
    lambda m,c:c['practice'][0]['options'][1].update(text=c['practice'][0]['options'][0]['text']),
    lambda m,c:c['tests'][0]['questions'][0].update(revision=2),
    lambda m,c:c['lesson'].update(prerequisites=['unknown']),
    lambda m,c:c['lesson'].update(extra='unknown'),
])
def test_semantic_and_schema_rejections(tmp_path,fn):
    with pytest.raises(PackageError):validate_package(mutate(tmp_path,fn))

@pytest.mark.parametrize('raw',[b'{"a":1,"a":2}',b'{"x":NaN}',b'"\\ud800"',b'\xff'])
def test_json_rejections(raw):
    with pytest.raises(PackageError):parse_json(raw)

def test_unicode_filename(tmp_path):
    p=tmp_path/'тест archivo.most'; p.write_bytes((EXAMPLES/'valid-demo.most').read_bytes()); assert validate_package(p)[0]['revision']==1

def test_corrupt_zip(tmp_path):
    p=tmp_path/'broken.most'; p.write_bytes(b'not a zip')
    with pytest.raises(PackageError):validate_package(p)
