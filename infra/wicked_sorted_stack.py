"""Web app and API for one stage of Wicked Sorted.

With CloudFront (the plan in the spec): the web app is on S3 + CloudFront, and
CloudFront sends /v1/* to the API, so both share one address.

Without CloudFront (until AWS verifies the account for it): the Lambda serves
the web app itself, so the API Gateway address is the site address.
"""

from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_apigatewayv2_integrations as integrations
from aws_cdk import aws_budgets as budgets
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy
from aws_cdk import aws_secretsmanager as secretsmanager
from constructs import Construct

ROOT = Path(__file__).resolve().parent
LAMBDA_BUILD = ROOT / "build" / "lambda"
WEB_BUILD = ROOT.parent / "app" / "dist"
ALERT_EMAIL = "wickedsorted@gmail.com"
# The keys were created in us-east-2; the app runs in us-east-1 and reads them there.
SECRET_REGION = "us-east-2"
MONTHLY_BUDGET_USD = 50


class WickedSortedStack(cdk.Stack):
    """Everything one stage of Wicked Sorted needs."""

    def __init__(
        self,
        scope: Construct,
        stack_id: str,
        *,
        stage: str,
        use_cloudfront: bool,
        **kwargs,
    ):
        super().__init__(scope, stack_id, **kwargs)
        api = self._api(stage, serve_web=not use_cloudfront)
        if use_cloudfront:
            site = self._site(api)
            url = f"https://{site.distribution_domain_name}"
        else:
            url = api.api_endpoint
        if stage == "dev":
            self._budget()
        cdk.CfnOutput(self, "SiteUrl", value=url)

    def _api(self, stage: str, serve_web: bool) -> apigw.HttpApi:
        secret = secretsmanager.Secret.from_secret_partial_arn(
            self,
            "Keys",
            f"arn:aws:secretsmanager:{SECRET_REGION}:{self.account}"
            f":secret:wicked-sorted/{stage}",
        )
        log_group = logs.LogGroup(
            self,
            "ApiLogs",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )
        # What people typed that the rules didn't know, and which item it turned
        # out to mean. Item words only: no device, user or location data.
        matches = dynamodb.TableV2(
            self,
            "LearnedMatches",
            partition_key=dynamodb.Attribute(
                name="text", type=dynamodb.AttributeType.STRING
            ),
            billing=dynamodb.Billing.on_demand(),
            removal_policy=cdk.RemovalPolicy.RETAIN,
        )
        # Daily usage counters (hashed phone ID or network, expire via TTL) and
        # one-vote-per-phone-per-word claims (a hash of phone ID and word).
        usage = dynamodb.TableV2(
            self,
            "UsageLimits",
            partition_key=dynamodb.Attribute(
                name="pk", type=dynamodb.AttributeType.STRING
            ),
            time_to_live_attribute="expires",
            billing=dynamodb.Billing.on_demand(),
            removal_policy=cdk.RemovalPolicy.RETAIN,
        )
        # Anonymous daily totals: "day#event" and a count. Kept about 13 months.
        totals = dynamodb.TableV2(
            self,
            "PilotTotals",
            partition_key=dynamodb.Attribute(
                name="pk", type=dynamodb.AttributeType.STRING
            ),
            time_to_live_attribute="expires",
            billing=dynamodb.Billing.on_demand(),
            removal_policy=cdk.RemovalPolicy.RETAIN,
        )
        # Wrong-answer and wrong-place reports: what was shown, the reason and a
        # short note; no phone or person. Deleted after 90 days.
        report_table = dynamodb.TableV2(
            self,
            "Reports",
            partition_key=dynamodb.Attribute(
                name="id", type=dynamodb.AttributeType.STRING
            ),
            time_to_live_attribute="expires",
            billing=dynamodb.Billing.on_demand(),
            removal_policy=cdk.RemovalPolicy.RETAIN,
        )
        # Card text translated into Spanish and Portuguese, saved under a
        # fingerprint of the exact English sentence; deleted after 180 days.
        translations = dynamodb.TableV2(
            self,
            "Translations",
            partition_key=dynamodb.Attribute(
                name="pk", type=dynamodb.AttributeType.STRING
            ),
            time_to_live_attribute="expires",
            billing=dynamodb.Billing.on_demand(),
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )
        function = lambda_.Function(
            self,
            "ApiFunction",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            handler="wicked_sorted.lambda_handler.handler",
            code=lambda_.Code.from_asset(str(LAMBDA_BUILD)),
            memory_size=1024,
            timeout=cdk.Duration.seconds(29),
            log_group=log_group,
            environment={
                "WS_SECRET_ID": f"wicked-sorted/{stage}",
                "WS_SECRET_REGION": SECRET_REGION,
                "WS_MATCH_TABLE": matches.table_name,
                "WS_USAGE_TABLE": usage.table_name,
                "WS_TOTALS_TABLE": totals.table_name,
                "WS_REPORTS_TABLE": report_table.table_name,
                "WS_TRANSLATIONS_TABLE": translations.table_name,
                **({"WS_WEB_DIR": "web"} if serve_web else {}),
                # Testers on dev get 20x the daily limits (200 scans a day).
                **({"WS_LIMIT_SCALE": "20"} if stage == "dev" else {}),
            },
        )
        secret.grant_read(function)
        matches.grant_read_write_data(function)
        usage.grant_read_write_data(function)
        totals.grant_write_data(function)
        report_table.grant_write_data(function)
        translations.grant_read_write_data(function)
        api = apigw.HttpApi(self, "Api", create_default_stage=False)
        apigw.HttpStage(
            self,
            "ApiStage",
            http_api=api,
            stage_name="$default",
            auto_deploy=True,
            throttle=apigw.ThrottleSettings(rate_limit=5, burst_limit=10),
        )
        integration = integrations.HttpLambdaIntegration("ApiIntegration", function)
        paths = ["/v1/{proxy+}"] + (["/", "/{proxy+}"] if serve_web else [])
        for path in paths:
            api.add_routes(
                path=path, methods=[apigw.HttpMethod.ANY], integration=integration
            )
        return api

    def _site(self, api: apigw.HttpApi) -> cloudfront.Distribution:
        bucket = s3.Bucket(
            self,
            "WebBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=cdk.RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )
        api_origin = origins.HttpOrigin(
            f"{api.api_id}.execute-api.{self.region}.amazonaws.com"
        )
        distribution = cloudfront.Distribution(
            self,
            "Site",
            default_root_object="index.html",
            price_class=cloudfront.PriceClass.PRICE_CLASS_100,
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(bucket),
                viewer_protocol_policy=(
                    cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS
                ),
            ),
            additional_behaviors={
                "/v1/*": cloudfront.BehaviorOptions(
                    origin=api_origin,
                    viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.HTTPS_ONLY,
                    allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                    cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=(
                        cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER
                    ),
                )
            },
        )
        s3deploy.BucketDeployment(
            self,
            "WebDeploy",
            sources=[s3deploy.Source.asset(str(WEB_BUILD))],
            destination_bucket=bucket,
            distribution=distribution,
            distribution_paths=["/*"],
        )
        return distribution

    def _budget(self) -> None:
        budgets.CfnBudget(
            self,
            "MonthlyBudget",
            budget=budgets.CfnBudget.BudgetDataProperty(
                budget_type="COST",
                time_unit="MONTHLY",
                budget_limit=budgets.CfnBudget.SpendProperty(
                    amount=MONTHLY_BUDGET_USD, unit="USD"
                ),
            ),
            notifications_with_subscribers=[
                budgets.CfnBudget.NotificationWithSubscribersProperty(
                    notification=budgets.CfnBudget.NotificationProperty(
                        comparison_operator="GREATER_THAN",
                        notification_type=kind,
                        threshold=80,
                        threshold_type="PERCENTAGE",
                    ),
                    subscribers=[
                        budgets.CfnBudget.SubscriberProperty(
                            address=ALERT_EMAIL, subscription_type="EMAIL"
                        )
                    ],
                )
                for kind in ("ACTUAL", "FORECASTED")
            ],
        )
