import base64
import os

from sandbox import GCP, api, output, poll
from src import drill


def test_phase():
    phase = os.environ['LAB_PHASE']
    assert phase in ('healthy', 'incident')
    if phase == 'healthy':
        assert drill.healthy()
    else:
        result = drill.incident()
        assert len(set(result['ids'])) == 3
        assert result['redelivered'] == result['ids'][0]
        assert result['final'] not in result['ids']

    topic = output('topic')
    pager = api('GET', f"{GCP}/v1/{output('pager')}")
    audit = api('GET', f"{GCP}/v1/{output('audit')}")
    assert pager['topic'] == topic and audit['topic'] == topic
    assert pager['filter'] == 'attributes.severity = "page"'
    body = {'messages': [{'data': base64.b64encode(b'independent probe').decode(),
                          'attributes': {'severity': 'page', 'probe': phase}}]}
    published = api('POST', f'{GCP}/v1/{topic}:publish', body)
    message_id, = published['messageIds']
    for subscription in ('audit', 'pager'):
        endpoint = f"{GCP}/v1/{output(subscription)}"
        rows = poll(lambda: api('POST', endpoint + ':pull', {'maxMessages': 10}).get('receivedMessages', []))
        assert len(rows) == 1 and rows[0]['message']['messageId'] == message_id
        assert base64.b64decode(rows[0]['message']['data']) == b'independent probe'
        assert rows[0]['message']['attributes']['probe'] == phase
        assert drill.record(subscription, rows[0])
        api('POST', endpoint + ':acknowledge', {'ackIds': [rows[0]['ackId']]})
