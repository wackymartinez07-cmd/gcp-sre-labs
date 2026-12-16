import json
import sys
from pathlib import Path

from sandbox import GCP, api, check, output, repair, request

FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/channel.json'


def url(name):
    return GCP + '/v3/' + output(name)


def audit():
    expected = json.loads(FIXTURE.read_text())
    policy = api('GET', url('policy'))
    channel = api('GET', url('channel'))
    check(policy['name'] == output('policy') and channel['name'] == output('channel'), 'wrong monitoring resources')
    check(policy.get('enabled') is True, 'alert policy is disabled')
    check(channel['name'] in policy.get('notificationChannels', []), 'alert policy lost its channel reference')
    check(channel['type'] == expected['type'] and channel['labels']['email_address'] == expected['recipient'],
          'unexpected notification destination')
    conditions = policy.get('conditions', [])
    check(any(expected['threshold_metric'] in condition.get('conditionThreshold', {}).get('filter', '')
              for condition in conditions), 'threshold does not watch the expected metric')
    return 'ROUTABLE' if channel.get('enabled') is True else 'UNROUTABLE'


def healthy():
    state = audit()
    check(state == 'ROUTABLE', 'healthy policy has no enabled route')
    print('healthy: policy references the enabled synthetic email channel')
    return state


def incident():
    status, raw, _ = request('DELETE', url('channel') + '?force=false')
    check(status == 400 and json.loads(raw)['error']['status'] == 'FAILED_PRECONDITION',
          f'referenced channel deletion returned {status} without FAILED_PRECONDITION')
    check(audit() == 'ROUTABLE', 'failed deletion changed the policy or channel')
    changed = api('PATCH', url('channel') + '?updateMask=enabled', {'enabled': False})
    check(changed.get('enabled') is False, 'channel disable did not take effect')
    check(audit() == 'UNROUTABLE', 'disabled route was not detected')
    repair('google_monitoring_notification_channel.lab')
    check(audit() == 'ROUTABLE', 'reviewed repair did not restore the route')
    print('incident: referenced deletion rejected; disabled channel detected and repaired')
    return {'delete': 'FAILED_PRECONDITION', 'incident': 'UNROUTABLE', 'recovery': 'ROUTABLE'}


def cleanup():
    status, raw, _ = request('GET', url('channel'))
    if status == 404:
        return
    check(status == 200, f'channel cleanup read returned {status}')
    if json.loads(raw).get('enabled') is False:
        channel = api('PATCH', url('channel') + '?updateMask=enabled', {'enabled': True})
        check(channel.get('enabled') is True, 'channel cleanup failed to restore enabled state')


if __name__ == '__main__':
    {'healthy': healthy, 'incident': incident}[sys.argv[1]]()
