"""Run personal inih and a genuine-old-report Minicalc C2 case, without forging reports."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
import pipeline
from handoff_a_to_b import make_handoff

ROOT = Path('/course')
OUT = ROOT / 'work/e13-241250017'
DATA = ROOT / 'data/e13-personal'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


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
    template = json.loads((DATA / 'inih/request-e12.json').read_text())
    request = dict(template, repo=str(DATA / 'inih/repo'), candidate=str(DATA / 'inih/candidate.Dockerfile'))
    inih = execute('inih', request, 0)
    assert inih['status'] == 'SUCCEEDED'
    assert [s['name'] for s in inih['stages']] == ['draft', 'full-check', 'incremental-check', 'repair', 'recheck']
    draft = json.loads((OUT / 'inih/draft-build/result.json').read_text())
    assert draft['verification']['actual_output'] == '1\n'
    assert draft['verification']['exit_code'] == 0
    final = json.loads((OUT / 'inih/recheck.json').read_text())
    assert not any(f['type'] == 'MISSING' for f in final['data']['findings'])

    # Generate an actual old-target report by full/incremental checks on genuine history.
    old_target = 'f863c2deff1bd95e56f1578b872ae6aa26e3bfc8'
    new_target = 'f443489d753d1e139e239f988a7f1cb1ee88bb56'
    base = 'e3a1eda0965e545d96467d275bccaf78c890fcac'
    old_request = {'mode': 'e11-a', 'repo': str(DATA / 'minicalc/repo'), 'base': base,
                   'target': old_target, 'profile': 'minicalc'}
    old = execute('minicalc-old-report-run', old_request, 0)
    assert old['status'] == 'SUCCEEDED' and old['target_commit'] == old_target
    original = OUT / 'minicalc-old-report-run/incremental-check.json'
    original_hash = sha(original)
    fixed = make_handoff(OUT / 'minicalc-old-report-run/result.json', old_target)
    fixed_path = DATA / 'minicalc/old-fixed-md.json'
    save(fixed_path, fixed)
    fixed_hash = sha(fixed_path)
    assert fixed['commit'] == fixed['data']['commit'] == old_target
    assert fixed['source_report']['sha256'] == original_hash
    # Local Dockerfile mirror adaptation is explicit, not an upstream source commit change.
    broken = subprocess.check_output(['git', '-C', str(DATA / 'minicalc/repo'), 'show', new_target + ':Dockerfile.broken']).decode()
    broken = broken.replace('FROM python:3.13-slim', 'FROM m.daocloud.io/docker.io/library/python:3.13-slim')
    broken_path = DATA / 'minicalc/Dockerfile.broken'
    broken_path.write_text(broken)
    pin = 'FROM m.daocloud.io/docker.io/library/python:3.13-slim@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f'
    install = 'RUN sed -i "s|http://deb.debian.org|https://mirrors.huaweicloud.com|g" /etc/apt/sources.list.d/debian.sources && apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*\nRUN make'
    candidate = broken.replace(broken.splitlines()[0], pin).replace('RUN make', install)
    candidate_path = DATA / 'minicalc/candidate.Dockerfile'
    candidate_path.write_text(candidate)
    stale_request = dict(old_request, mode='e11-b', target=new_target,
        candidate=str(candidate_path), broken_dockerfile=str(broken_path), fixed_report=str(fixed_path),
        fixed_report_sha256=fixed_hash, expected_output='7', build_timeout=600)
    stale = execute('minicalc-c2-stale', stale_request, 1)
    assert stale['status'] == 'FAILED' and stale['error']['code'] == 'STALE_REPORT'
    assert [s['name'] for s in stale['stages']] == ['draft']
    assert not (OUT / 'minicalc-c2-stale/candidate.patch').exists()
    assert sha(original) == original_hash and sha(fixed_path) == fixed_hash
    save(OUT / 'verification.json', {'passed': True, 'inih': {
        'base': request['base'], 'target': request['target'], 'job_id': inih['job_id'], 'trace_id': inih['trace_id'],
        'output': '1', 'missing_after_recheck': 0, 'patch_sha256': sha(OUT / 'inih/candidate.patch')},
        'minicalc_c2': {'base': base, 'old_target': old_target, 'new_target': new_target,
        'old_job_id': old['job_id'], 'old_trace_id': old['trace_id'],
        'original_incremental_report_sha256': original_hash, 'fixed_report_sha256': fixed_hash,
        'job_id': stale['job_id'], 'trace_id': stale['trace_id'], 'error_code': stale['error']['code'],
        'original_report_unchanged': True, 'fixed_report_unchanged': True, 'exit_code': 1}})
    print(json.dumps({'passed': True, 'inih_job': inih['job_id'], 'c2_job': stale['job_id']}))


if __name__ == '__main__':
    main()
