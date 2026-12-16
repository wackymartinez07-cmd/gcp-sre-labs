import base64
import json
import sys
from pathlib import Path

from sandbox import GCP, WORK, api, check, output, request

FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/config.json'
CIPHERS = WORK / 'rotation-ciphertexts.json'


def key_url():
    return f"{GCP}/v1/{output('key')}"


def encode(data):
    return base64.b64encode(data).decode()


def encrypt():
    result = api('POST', key_url() + ':encrypt', {'plaintext': encode(FIXTURE.read_bytes())})
    check(result.get('ciphertext') and result.get('name'), 'encrypt response lacks ciphertext or version')
    return result


def decrypt(ciphertext):
    return base64.b64decode(api('POST', key_url() + ':decrypt', {'ciphertext': ciphertext})['plaintext'])


def set_state(version, state):
    result = api('PATCH', f'{key_url()}/cryptoKeyVersions/{version}?updateMask=state', {'state': state})
    check(result['state'] == state, f'version {version} did not become {state}')
    stored = api('GET', f'{key_url()}/cryptoKeyVersions/{version}')
    check(stored['state'] == state, f'version {version} read-back did not match {state}')


def promote(version):
    result = api('POST', key_url() + ':updatePrimaryVersion', {'cryptoKeyVersionId': str(version)})
    check(result['primary']['name'].endswith('/cryptoKeyVersions/' + str(version)), 'primary version did not change')


def healthy():
    key = api('GET', key_url())
    check(key['primary']['name'].endswith('/cryptoKeyVersions/1'), 'initial primary is not version 1')
    old = encrypt()
    check(old['name'] == key['primary']['name'] and decrypt(old['ciphertext']) == FIXTURE.read_bytes(),
          'version 1 encryption did not round-trip')
    CIPHERS.write_text(json.dumps({'old': old['ciphertext']}))
    print('healthy: version 1 encrypts and decrypts the synthetic configuration')
    return old['name']


def incident():
    old = json.loads(CIPHERS.read_text())['old']
    created = api('POST', key_url() + '/cryptoKeyVersions', {})
    check(created['name'].endswith('/cryptoKeyVersions/2') and created['state'] == 'ENABLED',
          'version 2 was not created enabled')
    promote(2)
    new = encrypt()
    check(new['name'] == created['name'], 'encryption did not use version 2')
    CIPHERS.write_text(json.dumps({'old': old, 'new': new['ciphertext']}))
    expected = FIXTURE.read_bytes()
    check(decrypt(old) == expected and decrypt(new['ciphertext']) == expected, 'rotation lost decryptability')
    set_state(1, 'DISABLED')
    try:
        status, raw, _ = request('POST', key_url() + ':decrypt', {'ciphertext': old})
        check(decrypt(new['ciphertext']) == expected, 'version 2 stopped working')
    finally:
        set_state(1, 'ENABLED')
    check(decrypt(old) == expected and decrypt(new['ciphertext']) == expected, 're-enabled key did not recover')
    print('recovery: version 2 remained usable and both ciphertexts decrypt after v1 is re-enabled')
    check(status == 400 and json.loads(raw).get('error', {}).get('status') == 'FAILED_PRECONDITION',
          f'disabled version returned {status} without FAILED_PRECONDITION')
    print('incident: disabled v1 rejected old ciphertext')
    return {'old_error': 'FAILED_PRECONDITION', 'primary': new['name']}


def cleanup():
    status, _, _ = request('GET', key_url())
    if status == 404:
        CIPHERS.unlink(missing_ok=True)
        return
    check(status == 200, f'key cleanup read returned {status}')
    versions = api('GET', key_url() + '/cryptoKeyVersions').get('cryptoKeyVersions', [])
    first = next((v for v in versions if v['name'].endswith('/1')), None)
    if first and first['state'] == 'DISABLED':
        set_state(1, 'ENABLED')
    if first and first['state'] in ('ENABLED', 'DISABLED'):
        promote(1)
    for version in versions:
        if not version['name'].endswith('/1') and version['state'] in ('ENABLED', 'DISABLED'):
            result = api('POST', f"{GCP}/v1/{version['name']}:destroy", {})
            check(result['state'] == 'DESTROY_SCHEDULED', 'application-created key version not scheduled for destruction')
    CIPHERS.unlink(missing_ok=True)


if __name__ == '__main__':
    {'healthy': healthy, 'incident': incident}[sys.argv[1]]()
