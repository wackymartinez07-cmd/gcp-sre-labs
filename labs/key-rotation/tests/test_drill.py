import base64
import json
import os

from sandbox import GCP, api, output
from src import drill


def test_phase():
    phase = os.environ['LAB_PHASE']
    assert phase in ('healthy', 'incident')
    if phase == 'healthy':
        assert drill.healthy().endswith('/cryptoKeyVersions/1')
    else:
        result = drill.incident()
        assert result['old_error'] == 'FAILED_PRECONDITION'
        assert result['primary'].endswith('/cryptoKeyVersions/2')
    url = f"{GCP}/v1/{output('key')}"
    key = api('GET', url)
    assert key['primary']['name'].endswith('/' + ('1' if phase == 'healthy' else '2'))
    first = api('GET', url + '/cryptoKeyVersions/1')
    assert first['state'] == 'ENABLED'
    ciphertexts = json.loads(drill.CIPHERS.read_text())
    assert set(ciphertexts) == ({'old'} if phase == 'healthy' else {'old', 'new'})
    for ciphertext in ciphertexts.values():
        response = api('POST', url + ':decrypt', {'ciphertext': ciphertext})
        assert base64.b64decode(response['plaintext']) == drill.FIXTURE.read_bytes()
