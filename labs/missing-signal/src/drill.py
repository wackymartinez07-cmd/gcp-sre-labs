import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

from sandbox import GCP, PROJECT, api, check, output, poll, request

FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/entries.json'


def timestamp(value):
    return value.isoformat(timespec='microseconds').replace('+00:00', 'Z')


def write_entries(entries):
    response = api('POST', GCP + '/v2/entries:write', {
        'logName': output('log'),
        'resource': {'type': 'global', 'labels': {'project_id': PROJECT}},
        'entries': entries,
    })
    check(response == {}, 'unexpected log write response')


def read_logs():
    result = api('POST', GCP + '/v2/entries:list', {
        'resourceNames': ['projects/' + PROJECT],
        'filter': f'logName="{output("log")}"',
    })
    return result.get('entries', [])


def query(start, end):
    params = {
        'filter': f'metric.type="logging.googleapis.com/user/{output("metric")}"',
        'interval.startTime': start,
        'interval.endTime': end,
        'view': 'FULL',
    }
    points = []
    seen = set()
    while True:
        result = api('GET', f'{GCP}/v3/projects/{PROJECT}/timeSeries?' + urlencode(params))
        points.extend(point for series in result.get('timeSeries', []) for point in series.get('points', []))
        token = result.get('nextPageToken')
        if not token:
            break
        check(token not in seen, 'monitoring repeated a page token')
        seen.add(token)
        params['pageToken'] = token
    return sum(int(point['value']['int64Value']) for point in points) if points else None


def current():
    now = datetime.now(timezone.utc)
    return query(timestamp(now - timedelta(hours=1)), timestamp(now + timedelta(minutes=1)))


def healthy():
    check(current() is None, 'fresh metric should have no data, not a zero point')
    info = json.loads(FIXTURE.read_text())[0]
    write_entries([info])
    check(any(entry.get('textPayload') == info['textPayload'] for entry in read_logs()), 'INFO entry not stored')
    check(current() is None, 'INFO unexpectedly created an error point')
    print('healthy: INFO traffic is visible while the error metric is NO_DATA')
    return 'NO_DATA'


def incident():
    entries = json.loads(FIXTURE.read_text())
    write_entries(entries)
    texts = {entry.get('textPayload') for entry in read_logs()}
    check(all(entry['textPayload'] in texts for entry in entries), 'one of the three log entries is missing')
    poll(current, lambda value: value == 2)
    empty = query('2000-01-01T00:00:00Z', '2000-01-02T00:00:00Z')
    check(empty is None, 'empty interval must be NO_DATA, not zero')
    write_entries([{'severity': 'ERROR', 'textPayload': 'another dependency failure'}])
    poll(current, lambda value: value == 3)
    check(any(entry.get('textPayload') == 'another dependency failure' for entry in read_logs()),
          'later error was not stored')
    print('incident: error count 2, empty interval NO_DATA, then error count 3')
    return {'initial': 2, 'empty': 'NO_DATA', 'total': 3}


def cleanup():
    status, _, _ = request('DELETE', GCP + '/v2/' + output('log'))
    check(status in (200, 204, 404), f'log cleanup returned {status}')
    print('log metric points remain until the disposable emulator stops')


if __name__ == '__main__':
    {'healthy': healthy, 'incident': incident}[sys.argv[1]]()
