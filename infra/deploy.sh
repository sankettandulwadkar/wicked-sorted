#!/usr/bin/env bash
# Builds everything and deploys one stage (default: dev) with the
# "wicked-sorted" AWS profile. Usage: ./deploy.sh [dev|prod] [extra cdk args]
set -euo pipefail
cd "$(dirname "$0")"
STAGE="${1:-dev}"
shift || true
# The CDK needs Node 20+; use Homebrew's node@22 if it's installed.
if [ -d /opt/homebrew/opt/node@22/bin ]; then
  export PATH="/opt/homebrew/opt/node@22/bin:$PATH"
fi
export AWS_PROFILE="${AWS_PROFILE:-wicked-sorted}"

./build.sh
npx --yes aws-cdk@2.1149.0 deploy "WickedSorted-$STAGE" -c "stage=$STAGE" \
  --require-approval never --outputs-file "build/outputs-$STAGE.json" "$@"

# Smoke test: the deploy only counts if the live API answers.
URL=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['WickedSorted-$STAGE']['SiteUrl'])" "build/outputs-$STAGE.json")
for attempt in 1 2 3; do
  if curl -sf "$URL/v1/health" >/dev/null &&
    curl -sf "$URL/v1/sort" -H 'content-type: application/json' \
      -d '{"town":"somerville","items":[{"name":"soda can"}]}' >/dev/null; then
    echo "Smoke test passed: $URL"
    exit 0
  fi
  sleep $((attempt * 5))
done
echo "Smoke test FAILED: $URL" >&2
exit 1
