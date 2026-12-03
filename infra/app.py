"""CDK entry point: one stack per stage (dev now, prod later), us-east-1."""

import aws_cdk as cdk

from wicked_sorted_stack import WickedSortedStack

app = cdk.App()
stage = app.node.try_get_context("stage") or "dev"
WickedSortedStack(
    app,
    f"WickedSorted-{stage}",
    stage=stage,
    env=cdk.Environment(region="us-east-1"),
)
app.synth()
