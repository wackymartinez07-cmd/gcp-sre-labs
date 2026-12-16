import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from urllib.parse import quote, urlencode

from sandbox import GCP, api, check, output, request

FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/manifests.json'


def content(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def object_url(name):
    return f"{GCP}/storage/v1/b/{quote(output('bucket'), safe='')}/o/{quote(name, safe='')}"


def put(name, body, generation):
    params = urlencode({'uploadType': 'media', 'name': name, 'ifGenerationMatch': str(generation)})
    url = f"{GCP}/upload/storage/v1/b/{quote(output('bucket'), safe='')}/o?{params}"
    return request('POST', url, body, headers={'Content-Type': 'application/json'})


def read_bytes(name):
    status, body, _ = request('GET', object_url(name) + '?alt=media')
    check(status == 200, f'object read returned {status}')
    return body


def healthy():
    fixture = json.loads(FIXTURE.read_text())
    body = content(fixture['baseline'])
    status, raw, _ = put('baseline.json', body, 0)
    check(status in (200, 201), f'baseline create returned {status}')
    check(json.loads(raw)['generation'] and read_bytes('baseline.json') == body, 'baseline read-back failed')
    print('healthy: create-only manifest read back')
    return body


def incident():
    fixture = json.loads(FIXTURE.read_text())
    candidates = [content(value) for value in fixture['candidates']]
    check(len(set(candidates)) == 2, 'fixture must contain two different manifests')
    barrier = Barrier(2)

    def race(body):
        barrier.wait(timeout=5)
        return put('manifest.json', body, 0)

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(race, candidates))
    codes = [response[0] for response in responses]
    check(sum(code in (200, 201) for code in codes) == 1 and codes.count(412) == 1,
          f'expected one create and one precondition failure, got {codes}')
    winner = next(i for i, code in enumerate(codes) if code in (200, 201))
    generation = json.loads(responses[winner][1])['generation']
    observed = api('GET', object_url('manifest.json'))
    check(observed['generation'] == generation and read_bytes('manifest.json') == candidates[winner],
          'winner did not match stored object')
    replacement = content(fixture['replacement'])
    status, raw, _ = put('manifest.json', replacement, generation)
    check(status in (200, 201), f'conditional replacement returned {status}')
    replacement_generation = json.loads(raw)['generation']
    check(replacement_generation != generation, 'replacement did not advance generation')
    stale_status, _, _ = put('manifest.json', candidates[1 - winner], generation)
    check(stale_status == 412, f'stale replacement returned {stale_status}, not 412')
    check(read_bytes('manifest.json') == replacement, 'stale retry changed the replacement')
    print('incident: one create won, stale retry returned 412, replacement survived')
    return {'race': codes, 'stale': stale_status, 'generation': replacement_generation, 'body': replacement}


def cleanup():
    for name in ('baseline.json', 'manifest.json'):
        status, _, _ = request('DELETE', object_url(name))
        check(status in (200, 204, 404), f'object cleanup returned {status}')


if __name__ == '__main__':
    {'healthy': healthy, 'incident': incident}[sys.argv[1]]()
