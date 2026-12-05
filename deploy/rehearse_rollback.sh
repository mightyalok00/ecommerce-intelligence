#!/usr/bin/env bash
set -euo pipefail

known_good="${1:?Pass the verified rollback commit SHA}"
candidate="$(git rev-parse HEAD)"
git cat-file -e "${known_good}^{commit}"
scratch="$(mktemp -d)"
suffix="$(basename "$scratch" | tr '.' '-')"
container="retail-rehearsal-${suffix}"
candidate_image="retail-rehearsal-candidate:${suffix}"
rollback_image="retail-rehearsal-known-good:${suffix}"

cleanup() {
    docker logs --tail 80 "$container" 2>/dev/null || true
    docker stop -t 12 "$container" >/dev/null 2>&1 || true
    rm -rf -- "$scratch"
}
trap cleanup EXIT

mkdir "$scratch/known-good" "$scratch/empty-artifacts"
git archive "$known_good" | tar -x -C "$scratch/known-good"
docker build --target dashboard --label "org.opencontainers.image.revision=$candidate" \
    -t "$candidate_image" .
docker build --target dashboard --label "org.opencontainers.image.revision=$known_good" \
    -t "$rollback_image" "$scratch/known-good"

probe() {
    docker exec -i "$container" python - "$1" <<'PY'
import json
import math
import sys
from datetime import date, timedelta
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

api = "http://127.0.0.1:8000"
dashboard = "http://127.0.0.1:8501"


def wait_for_health(url):
    deadline = monotonic() + 45
    while True:
        try:
            with urlopen(url, timeout=3) as response:
                if response.status == 200:
                    return response.read()
        except (URLError, TimeoutError):
            pass
        if monotonic() >= deadline:
            raise RuntimeError(f"Service did not reach health at {url}")
        sleep(1)


assert json.loads(wait_for_health(api + "/health")) == {"status": "ok"}
assert wait_for_health(dashboard + "/_stcore/health").strip() == b"ok"
try:
    with urlopen(api + "/ready", timeout=90) as response:
        ready = json.load(response)
except HTTPError as error:
    if sys.argv[1] != "missing" or error.code != 503:
        raise
    print("Missing-model simulation: liveness stayed up and readiness returned 503.")
    sys.exit(0)
assert sys.argv[1] == "ready", "The intentionally incomplete release unexpectedly passed readiness."
assert ready["status"] == "ready"
request = Request(
    api + "/predict",
    data=json.dumps({"stock_code": "23166", "model": "LSTM", "weeks": 8}).encode(),
    headers={"Content-Type": "application/json"},
)
with urlopen(request, timeout=30) as response:
    result = json.load(response)
assert result["stock_code"] == "23166" and result["model_version"] == ready["models"]["LSTM"]
last_week = date.fromisoformat(result["last_observed_week"])
predictions = result["predictions"]
assert len(predictions) == 8
for horizon, row in enumerate(predictions, start=1):
    assert date.fromisoformat(row["week_start"]) == last_week + timedelta(weeks=horizon)
    assert math.isfinite(row["units_sold"]) and row["units_sold"] >= 0
from streamlit.testing.v1 import AppTest

view = AppTest.from_file("/service/app/app.py", default_timeout=30)
view.session_state["retail_page"] = "Model monitoring"
view.run()
assert not list(view.exception) and not list(view.error), "Model monitoring did not render cleanly."
print("Dashboard and API are healthy. Monitoring, readiness, and the eight-week forecast passed.")
PY
}

run_release() {
    local image="$1" revision="$2"
    shift 2
    docker run --rm -d --name "$container" -e PORT=8501 -e RETAIL_MCP_ENABLED=0 "$@" "$image"
    local deployed_revision
    deployed_revision="$(docker inspect -f '{{ index .Config.Labels "org.opencontainers.image.revision" }}' "$container")"
    [[ "$deployed_revision" == "$revision" ]]
}

echo "Verify clean candidate $candidate"
run_release "$candidate_image" "$candidate"
probe ready
docker stop -t 12 "$container"

echo "Rehearse an unhealthy candidate with model files unavailable"
run_release "$candidate_image" "$candidate" --mount "type=bind,src=$scratch/empty-artifacts,dst=/service/artifacts,readonly"
probe missing
docker stop -t 12 "$container"

echo "Restore verified release $known_good"
run_release "$rollback_image" "$known_good"
probe ready
echo "Isolated rollback passed. Restored commit $known_good."
