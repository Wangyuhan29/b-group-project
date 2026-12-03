#!/bin/bash
# 241250075 E13 personal tiny-AES-c run, container layout mirrors the archived 241250017 run.sh.
set -eu
cd /root/241250075/e13-20261203
image=$(cat work/e13-241250075/image-id.txt)
args=(--rm --cap-add SYS_PTRACE --cpus 1 --memory 768m --pids-limit 512 -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/course/labs/e11e12:/course/labs/e8e10:/course/labs/e11e12/vendor:/course/labs/e13e14:/app -v "$PWD:/course" -w /course)
docker run "${args[@]}" --network none "$image" bash -c 'git --version; gcc --version; make --version; strace --version; python3 --version' > work/e13-241250075/tools.log 2>&1
set +e
docker run "${args[@]}" --network bridge -v /var/run/docker.sock:/var/run/docker.sock "$image" python3 work/e13-241250075/run_personal_e13_241250075.py > work/e13-241250075/runner.log 2>&1
code=$?
set -e
echo RUN_EXIT=$code > work/e13-241250075/status.log
git rev-parse HEAD > work/e13-241250075/tested-sha.txt
git status --porcelain > work/e13-241250075/source-status-after.txt
exit "$code"
