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

# Keep the code that's live now, so a bad deploy can be put back in seconds.
function_name() {
  aws cloudformation describe-stack-resources --stack-name "WickedSorted-$STAGE" \
    --query "StackResources[?ResourceType=='AWS::Lambda::Function' && starts_with(LogicalResourceId, 'ApiFunction')].PhysicalResourceId" \
    --output text 2>/dev/null || true
}
FUNCTION=$(function_name)
BACKUP="build/rollback-$STAGE.zip"
rm -f "$BACKUP"
if [ -n "$FUNCTION" ]; then
  CODE_URL=$(aws lambda get-function --function-name "$FUNCTION" --query Code.Location --output text)
  curl -sf -o "$BACKUP" "$CODE_URL" && echo "Saved the live code for rollback."
fi

npx --yes aws-cdk@2.1149.0 deploy "WickedSorted-$STAGE" -c "stage=$STAGE" \
  --require-approval never --outputs-file "build/outputs-$STAGE.json" "$@"

# Smoke test: the deploy only counts if the live API answers.
URL=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['WickedSorted-$STAGE']['SiteUrl'])" "build/outputs-$STAGE.json")
smoke_test() {
  for attempt in 1 2 3; do
    if curl -sf "$URL/v1/health" >/dev/null &&
      curl -sf "$URL/v1/sort" -H 'content-type: application/json' \
        -d '{"town":"somerville","items":[{"name":"soda can"}]}' >/dev/null; then
      return 0
    fi
    sleep $((attempt * 5))
  done
  return 1
}

if smoke_test; then
  echo "Smoke test passed: $URL"
  exit 0
fi
echo "Smoke test FAILED: $URL" >&2

# Put the previous code back so people aren't left with a broken app.
if [ -f "$BACKUP" ]; then
  FUNCTION=$(function_name)
  echo "Rolling back $FUNCTION to the code that was live before this deploy..." >&2
  aws lambda update-function-code --function-name "$FUNCTION" \
    --zip-file "fileb://$BACKUP" >/dev/null
  aws lambda wait function-updated --function-name "$FUNCTION"
  if smoke_test; then
    echo "Rolled back; the previous version is live again. Fix the build before redeploying." >&2
  else
    echo "Rollback did not fix it either. Check the Lambda log now." >&2
  fi
fi
exit 1
