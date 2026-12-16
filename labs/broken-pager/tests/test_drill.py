import json
import os

from sandbox import GCP, api, output
from src import drill


def test_phase():
    phase = os.environ['LAB_PHASE']
    assert phase in ('healthy', 'incident')
    if phase == 'healthy':
        assert drill.healthy() == 'ROUTABLE'
    else:
        result = drill.incident()
        assert result == {'delete': 'FAILED_PRECONDITION', 'incident': 'UNROUTABLE', 'recovery': 'ROUTABLE'}
    channel = api('GET', f"{GCP}/v3/{output('channel')}")
    policy = api('GET', f"{GCP}/v3/{output('policy')}")
    expected = json.loads(drill.FIXTURE.read_text())
    assert channel['enabled'] is True and channel['type'] == expected['type']
    assert channel['labels']['email_address'] == expected['recipient']
    assert policy['enabled'] is True and channel['name'] in policy['notificationChannels']
    assert any(expected['threshold_metric'] in row['conditionThreshold']['filter']
               for row in policy['conditions'])
