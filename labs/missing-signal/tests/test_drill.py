import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from sandbox import GCP, PROJECT, api, output
from src import drill


def test_phase():
    phase = os.environ['LAB_PHASE']
    assert phase in ('healthy', 'incident')
    if phase == 'healthy':
        assert drill.healthy() == 'NO_DATA'
    else:
        result = drill.incident()
        assert result == {'initial': 2, 'empty': 'NO_DATA', 'total': 3}
    now = datetime.now(timezone.utc)
    query = urlencode({
        'filter': f'metric.type="logging.googleapis.com/user/{output("metric")}"',
        'interval.startTime': (now - timedelta(hours=1)).isoformat(),
        'interval.endTime': (now + timedelta(minutes=1)).isoformat(),
        'view': 'FULL',
    })
    series = api('GET', f'{GCP}/v3/projects/{PROJECT}/timeSeries?{query}').get('timeSeries', [])
    points = [point for row in series for point in row.get('points', [])]
    if phase == 'healthy':
        assert not points
    else:
        assert points and sum(int(point['value']['int64Value']) for point in points) == 3
    logs = api('POST', GCP + '/v2/entries:list', {
        'resourceNames': ['projects/' + PROJECT], 'filter': f'logName="{output("log")}"',
    }).get('entries', [])
    assert any(entry.get('textPayload') == 'request accepted' for entry in logs)
    if phase == 'incident':
        assert {entry['severity'] for entry in logs} >= {'INFO', 'ERROR', 'CRITICAL'}
        assert any(entry.get('textPayload') == 'another dependency failure' for entry in logs)
