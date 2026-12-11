"""Lets the repo's GitHub Actions read reports without any stored AWS keys.

GitHub signs each workflow run (OpenID Connect). AWS trusts those signatures
only for workflows on the main branch of the wicked-sorted repo, and the role
can only read the Reports tables. Deployed once with ./deploy_github.sh.
"""

import aws_cdk as cdk
from aws_cdk import aws_iam as iam
from constructs import Construct

REPO = "sankettandulwadkar/wicked-sorted"
GITHUB_OIDC = "token.actions.githubusercontent.com"


class GitHubStack(cdk.Stack):
    """The GitHub sign-in and the read-only report triage role."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        provider = iam.OidcProviderNative(
            self,
            "GitHubActions",
            url=f"https://{GITHUB_OIDC}",
            client_ids=["sts.amazonaws.com"],
        )
        role = iam.Role(
            self,
            "ReportTriageRole",
            description="Report triage in GitHub Actions: read reports only",
            max_session_duration=cdk.Duration.hours(1),
            assumed_by=iam.WebIdentityPrincipal(
                provider.oidc_provider_arn,
                conditions={
                    "StringEquals": {
                        f"{GITHUB_OIDC}:aud": "sts.amazonaws.com",
                        f"{GITHUB_OIDC}:sub": f"repo:{REPO}:ref:refs/heads/main",
                    }
                },
            ),
        )
        role.add_to_policy(
            iam.PolicyStatement(actions=["dynamodb:ListTables"], resources=["*"])
        )
        role.add_to_policy(
            iam.PolicyStatement(
                actions=["dynamodb:Scan"],
                resources=[
                    cdk.Stack.of(self).format_arn(
                        service="dynamodb",
                        resource="table",
                        resource_name="WickedSorted-*-Reports*",
                    )
                ],
            )
        )
        cdk.CfnOutput(self, "ReportTriageRoleArn", value=role.role_arn)
