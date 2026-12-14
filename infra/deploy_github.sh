#!/usr/bin/env bash
# Deploys the GitHub Actions sign-in and the read-only report triage role.
# Run once (and again if github_stack.py changes). Prints the role ARN to save
# as the AWS_TRIAGE_ROLE repository secret.
set -euo pipefail
cd "$(dirname "$0")"
if [ -d /opt/homebrew/opt/node@22/bin ]; then
  export PATH="/opt/homebrew/opt/node@22/bin:$PATH"
fi
export AWS_PROFILE="${AWS_PROFILE:-wicked-sorted}"
mkdir -p build
npx --yes aws-cdk@2.1149.0 deploy WickedSorted-github --require-approval never \
  --outputs-file build/outputs-github.json
