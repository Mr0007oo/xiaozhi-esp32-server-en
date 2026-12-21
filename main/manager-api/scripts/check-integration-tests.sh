#!/usr/bin/env bash
# Checks whether the integration tests that require MySQL and Redis actually ran.
# The guard must keep CI red if someone accidentally skips these tests and silently cuts the gate in half.
set -uo pipefail

REPORT_DIR="${1:-target/surefire-reports}"

WATCHED=(
  "xiaozhi.modules.agent.service.impl.AgentChatTimestampIntegrationTest"
  "xiaozhi.modules.device.DeviceTest"
  "xiaozhi.modules.model.service.impl.ModelConfigPersistenceTest"
  "xiaozhi.modules.sys.loginControllerTest"
)

if [ ! -d "$REPORT_DIR" ]; then
  echo "Test report directory not found: $REPORT_DIR"
  exit 1
fi

missing=()
for class in "${WATCHED[@]}"; do
  count=0
  for report in "$REPORT_DIR"/TEST-*.xml; do
    [ -e "$report" ] || continue
    name=$(sed -n 's/.*<testsuite[^>]*name="\([^"]*\)".*/\1/p' "$report" | head -1)
    if [ "$name" = "$class" ]; then
      count=$(sed -n 's/.*<testsuite[^>]*tests="\([0-9]*\)".*/\1/p' "$report" | head -1)
      count=${count:-0}
      break
    fi
  done
  if [ "$count" -eq 0 ]; then
    missing+=("$class")
  else
    echo "OK  $class ran $count tests"
  fi
done

if [ ${#missing[@]} -ne 0 ]; then
  echo "None of these integration tests ran: ${missing[*]}"
  echo "The guard detected an empty integration-test gate; the build must fail"
  exit 1
fi

echo "All integration tests ran"
