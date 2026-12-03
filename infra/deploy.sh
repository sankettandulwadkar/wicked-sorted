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
