# Wicked Sorted infrastructure (AWS CDK, Python)

One stack per stage in us-east-1: the web app on S3 + CloudFront, and the API on
Lambda behind API Gateway. CloudFront sends `/v1/*` to the API.

## First-time setup

1. Install the AWS command-line tool and Node 22 (the CDK needs Node 20 or newer):

   ```bash
   brew install awscli node@22
   ```

2. Save the `wicked-sorted` IAM user's access key:

   ```bash
   aws configure --profile wicked-sorted
   ```

3. Prepare the AWS account for the CDK (once per account and region):

   ```bash
   PATH="/opt/homebrew/opt/node@22/bin:$PATH" AWS_PROFILE=wicked-sorted npx aws-cdk@2.1149.0 bootstrap
   ```

## Deploy

```bash
./deploy.sh dev
```

The site address is printed as `SiteUrl` and saved in `build/outputs-dev.json`.

## CloudFront

New AWS accounts must be verified by AWS Support before they can create CloudFront
distributions. Until then the Lambda serves the web app too, and the site address
is the API Gateway address. Once verified, deploy with CloudFront:

```bash
./deploy.sh dev -c cloudfront=true
```

## Notes

- The API reads `ANTHROPIC_API_KEY` from Secrets Manager (`wicked-sorted/<stage>`, in us-east-2).
- API Gateway is limited to 5 requests a second (bursts of 10) until per-phone limits land.
- The dev stack adds a $50 monthly AWS budget that emails wickedsorted@gmail.com at 80%.
- The rules pack ships inside the Lambda for now; moving it to S3 comes later.
