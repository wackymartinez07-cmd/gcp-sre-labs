import json
import os
from urllib.parse import quote

from sandbox import GCP, api, output, request
from src import drill


def test_phase():
    phase = os.environ['LAB_PHASE']
    assert phase in ('healthy', 'incident')
    if phase == 'healthy':
        expected = drill.healthy()
        name = 'baseline.json'
    else:
        result = drill.incident()
        assert sorted(result['race']) in ([200, 412], [201, 412])
        assert result['stale'] == 412
        expected = result['body']
        name = 'manifest.json'
    url = f"{GCP}/storage/v1/b/{quote(output('bucket'), safe='')}/o/{quote(name, safe='')}"
    metadata = api('GET', url)
    status, actual, _ = request('GET', url + '?alt=media')
    assert status == 200 and actual == expected
    assert json.loads(actual)['release'] == ('stable' if phase == 'healthy' else 'reconciled')
    if phase == 'incident':
        assert metadata['generation'] == result['generation']
