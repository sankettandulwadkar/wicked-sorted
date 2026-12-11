"""CDK entry point: one stack per stage (dev now, prod later), us-east-1."""

import aws_cdk as cdk

from github_stack import GitHubStack
from wicked_sorted_stack import WickedSortedStack

app = cdk.App()
stage = app.node.try_get_context("stage") or "dev"
WickedSortedStack(
    app,
    f"WickedSorted-{stage}",
    stage=stage,
    # CloudFront stays off until AWS verifies the account for it.
    use_cloudfront=app.node.try_get_context("cloudfront") == "true",
    env=cdk.Environment(region="us-east-1"),
)
GitHubStack(app, "WickedSorted-github", env=cdk.Environment(region="us-east-1"))
app.synth()
