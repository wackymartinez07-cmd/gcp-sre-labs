import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from sandbox import GCP, WORK, api, check, output, poll, request

FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/messages.json'
RECEIPTS = WORK / 'routing-receipts.json'


def endpoint(resource, action):
    return f'{GCP}/v1/{resource}:{action}'


def publish(messages):
    wire = [{'data': base64.b64encode(m['data'].encode()).decode(), 'attributes': m['attributes']}
            for m in messages]
    ids = api('POST', endpoint(output('topic'), 'publish'), {'messages': wire})['messageIds']
    check(len(ids) == len(messages) and len(set(ids)) == len(ids), 'publish did not return distinct message IDs')
    return ids


def pull(subscription):
    return api('POST', endpoint(output(subscription), 'pull'),
               {'maxMessages': 10, 'returnImmediately': True}).get('receivedMessages', [])


def record(subscription, row):
    message = row['message']
    key = subscription + ':' + message['messageId']
    value = {'data': message['data'], 'attributes': message.get('attributes', {})}
    rows = json.loads(RECEIPTS.read_text()) if RECEIPTS.exists() else {}
    if key in rows:
        check(rows[key] == value, 'redelivery changed message contents')
        return False
    rows[key] = value
    tmp = RECEIPTS.with_suffix('.tmp')
    tmp.write_text(json.dumps(rows, sort_keys=True))
    tmp.replace(RECEIPTS)
    return True


def acknowledge(subscription, rows):
    if rows:
        api('POST', endpoint(output(subscription), 'acknowledge'),
            {'ackIds': [row['ackId'] for row in rows]})


def collect(subscription, expected):
    found = {}

    def observe():
        rows = pull(subscription)
        for row in rows:
            message_id = row['message']['messageId']
            check(message_id in expected and message_id not in found, f'unexpected {subscription} message')
            check(record(subscription, row), 'unexpected duplicate before acknowledgment')
            found[message_id] = row['message']
        acknowledge(subscription, rows)
        return len(found) == len(expected)

    poll(observe)
    return found


def healthy():
    message = {'data': 'healthy page', 'attributes': {'severity': 'page'}}
    message_id, = publish([message])
    for subscription in ('audit', 'pager'):
        found = collect(subscription, {message_id})
        check(found[message_id].get('attributes') == message['attributes'], 'healthy route lost severity')
    print('healthy: audit and pager both received the page')
    return message_id


def incident():
    messages = json.loads(FIXTURE.read_text())
    ids = publish(messages)
    audit = collect('audit', set(ids))
    for message_id, original in zip(ids, messages):
        received = audit[message_id]
        check(base64.b64decode(received['data']).decode() == original['data']
              and received.get('attributes', {}) == original['attributes'], 'audit payload mismatch')

    first = poll(lambda: pull('pager'))
    check(len(first) == 1 and first[0]['message']['messageId'] == ids[0], 'pager filter leaked or lost a message')
    check(first[0]['message'].get('attributes', {}).get('severity') == 'page', 'pager received wrong severity')
    check(record('pager', first[0]), 'initial page was not recorded')
    api('POST', endpoint(output('pager'), 'modifyAckDeadline'),
        {'ackIds': [first[0]['ackId']], 'ackDeadlineSeconds': 0})
    second = poll(lambda: pull('pager'))
    check(len(second) == 1 and second[0]['message']['messageId'] == ids[0], 'released page was not redelivered')
    check(not record('pager', second[0]), 'redelivery was not deduplicated')
    acknowledge('pager', second)
    check(not pull('pager'), 'pager received a ticket or an unclassified event')

    final = {'data': 'recovery page', 'attributes': {'severity': 'page', 'stage': 'recovery'}}
    final_id, = publish([final])
    for subscription in ('audit', 'pager'):
        received = collect(subscription, {final_id})[final_id]
        check(received['attributes'] == final['attributes'], 'final page did not preserve attributes')
    print('incident: audit received three, pager deduplicated a redelivery and received the recovery page')
    return {'ids': ids, 'redelivered': second[0]['message']['messageId'], 'final': final_id}


def cleanup():
    now = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    for subscription in ('audit', 'pager'):
        status, _, _ = request('GET', f"{GCP}/v1/{output(subscription)}")
        if status == 404:
            continue
        check(status == 200, f'subscription cleanup read returned {status}')
        api('POST', endpoint(output(subscription), 'seek'), {'time': now})
        check(not pull(subscription), f'{subscription} still has available messages')
    RECEIPTS.unlink(missing_ok=True)


if __name__ == '__main__':
    {'healthy': healthy, 'incident': incident}[sys.argv[1]]()
