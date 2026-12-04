"""Run personal tiny-AES-c E13 five-stage pipeline for 241250075.

Single genuine teacher-pack run (H3-tiny-aes); no forged reports, no shared-input writes.
Verification logic mirrors the archived 241250017 orchestration: per-artifact SHA-256/bytes
checks against result.json, envelope job/trace/commit checks via pipeline.check_envelope.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
import pipeline

ROOT = Path('/course')
OUT = ROOT / 'work/e13-241250075'
DATA = ROOT / 'data/e13-personal/tiny-aes'

# Values from the leader's to-a03/SHA256SUMS for the H3 pack; asserted on the local copies.
PACK_SHA256 = {
    'H3-tiny-aes.bundle': '8bb0f1261ab9a2bbbe0c2e5bdcff32e0bb2cd22c26471ecae974222fdfd1d25e',
    'UPSTREAM.md': '775a3bacabd697eff104c95c45833f3dcebc9c5a77daf5fb9a329cc20217dc66',
    'candidate.Dockerfile': '08305c26b934d66ed96bd0ea149a597fcbe0be23d363511ab75037c51476eee9',
    'request-e12.json': '362ee5cea5ffd78e1e0e75afe16fce547b92311a8692c2b8dc9dbdb80ec93396',
}
TARGET = '5640bb69a01e64559207e9f74d15a9ae71a4d0f3'
BASE = 'dc8099306d7023b7337328d718149973e7b17978'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def git(*args):
    return subprocess.check_output(['git', '-C', str(DATA / 'repo'), *args], text=True).strip()


def check_pack():
    hashes = {name: sha(DATA / name) for name in PACK_SHA256}
    mismatched = {n: (PACK_SHA256[n], h) for n, h in hashes.items() if h != PACK_SHA256[n]}
    assert not mismatched, mismatched
    heads_raw = subprocess.check_output(['git', 'bundle', 'list-heads', str(DATA / 'H3-tiny-aes.bundle')], text=True).split()
    heads = {heads_raw[i + 1]: heads_raw[i] for i in range(0, len(heads_raw), 2)}
    assert heads.get('refs/heads/main') == TARGET and heads.get('HEAD') == TARGET, heads
    assert git('rev-parse', 'HEAD') == TARGET
    assert git('rev-parse', 'HEAD^') == BASE
    save(OUT / 'inputs/tiny-aes/pack-provenance.json', {
        'pack_dir': 'data/e13-personal/tiny-aes',
        'source': 'leader shared dir /root/241250086/e13-c1.drM217/to-a03/H3-tiny-aes (read-only copy)',
        'sha256': hashes, 'bundle_head': TARGET, 'base_commit': BASE,
        'upstream_md': (DATA / 'UPSTREAM.md').read_text()})


def execute(name, request, expected_exit):
    request_path = OUT / 'requests' / (name + '.json')
    save(request_path, request)
    run_dir = OUT / name
    assert not run_dir.exists()
    command = [sys.executable, str(ROOT / 'labs/e11e12/pipeline.py'), '--request', str(request_path), '--out', str(run_dir)]
    save(OUT / (name + '-command.json'), command)
    with (OUT / (name + '-stdout.log')).open('w') as stdout, (OUT / (name + '-stderr.log')).open('w') as stderr:
        code = subprocess.run(command, stdout=stdout, stderr=stderr, timeout=1800).returncode
    save(OUT / (name + '-exit.json'), {'exit_code': code})
    result = json.loads((run_dir / 'result.json').read_text())
    assert code == expected_exit, (name, code, result)
    verified = 0

    def check(artifact):
        nonlocal verified
        prefix = 'artifact://' + result['job_id'] + '/'
        assert artifact['uri'].startswith(prefix)
        path = (run_dir / artifact['uri'][len(prefix):]).resolve()
        assert path.is_relative_to(run_dir.resolve())
        assert sha(path) == artifact['sha256'] and path.stat().st_size == artifact['bytes']
        verified += 1

    for artifact in result['artifacts']:
        check(artifact)
    for stage in result['stages']:
        check(stage['artifact'])
        envelope = json.loads((run_dir / (stage['name'] + '.json')).read_text())
        assert envelope['job_id'] == result['job_id'] and envelope['trace_id'] == result['trace_id']
        commit = result['base_commit'] if stage['name'] == 'full-check' else result['target_commit']
        pipeline.check_envelope(envelope, commit, stage['name'])
        for artifact in envelope['artifacts']:
            check(artifact)
    save(OUT / (name + '-hash-verification.json'), {'passed': True, 'entries': verified,
         'job_id': result['job_id'], 'trace_id': result['trace_id'], 'target_commit': result['target_commit']})
    return result


def main():
    check_pack()
    template = json.loads((DATA / 'request-e12.json').read_text())
    assert template['base'] == BASE and template['target'] == TARGET and template['expected_output'] == '1'
    request = dict(template, repo=str(DATA / 'repo'), candidate=str(DATA / 'candidate.Dockerfile'))
    res = execute('tiny-aes', request, 0)
    assert res['status'] == 'SUCCEEDED' and res['base_commit'] == BASE and res['target_commit'] == TARGET
    assert [s['name'] for s in res['stages']] == ['draft', 'full-check', 'incremental-check', 'repair', 'recheck']

    draft = json.loads((OUT / 'tiny-aes/draft-build/result.json').read_text())
    assert draft['verification']['actual_output'] == '1\n' and draft['verification']['exit_code'] == 0

    incremental = json.loads((OUT / 'tiny-aes/incremental-report.json').read_text())
    incremental = incremental.get('data', incremental)
    findings = [{'type': f['type'], 'target': f['target'], 'dependency': f['dependency']}
                for f in incremental.get('findings', [])]
    added = incremental.get('added', [])

    repair_plan = json.loads((OUT / 'tiny-aes/repair-plan.json').read_text())
    recheck = json.loads((OUT / 'tiny-aes/recheck.json').read_text())
    missing_after = [f for f in recheck['data']['findings'] if f['type'] == 'MISSING']
    assert not missing_after, missing_after

    save(OUT / 'verification.json', {'passed': True, 'tiny_aes': {
        'base': BASE, 'target': TARGET, 'job_id': res['job_id'], 'trace_id': res['trace_id'],
        'output': draft['verification']['actual_output'], 'stages': [s['name'] for s in res['stages']],
        'incremental_findings': findings, 'incremental_added': added,
        'repair_plan': repair_plan,
        'missing_after_recheck': 0, 'patch_sha256': sha(OUT / 'tiny-aes/candidate.patch')}})
    print(json.dumps({'passed': True, 'job_id': res['job_id'], 'trace_id': res['trace_id'],
                      'findings': findings, 'added': added, 'missing_after_recheck': 0}))


if __name__ == '__main__':
    main()
