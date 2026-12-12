# Transaction Ingestion Platform

CSV uploads -> validated -> S3 -> nightly customer report. FastAPI on EKS, built by Terraform, shipped by GitHub Actions.

## CSV format

    transaction_id,customer_id,amount,date
    t1,alice,10.50,2026-12-01

Negative amounts are refunds. For a repeated ID the first one wins. One bad row rejects the file.

## Run locally (free)

LocalStack is a fake AWS in a container; here it stands in for S3.

    docker compose up --build
    curl -F file=@sample.csv http://localhost:8000/upload
    curl http://localhost:8000/totals
    docker compose exec api python -m app.jobs.report
    docker compose exec localstack awslocal s3 ls s3://txn-local --recursive

Tests: `pip install -r requirements-dev.txt && ruff check . && pytest`

## Deploy to AWS (costs money)

1. Set a £10 AWS Budget alert.
2. Push this folder to a GitHub repo on `main`. The first runs will fail until steps 3 and 4 are done.
3. Get your subject prefix (newer repos include numeric IDs):

       gh api repos/OWNER/REPO/actions/oidc/customization/sub

   Use `sub_claim_prefix` if shown, otherwise `repo:OWNER/REPO`. Then, once, with your own AWS credentials:

       cd infra/bootstrap
       terraform init
       terraform apply -var 'github_sub_prefix=repo:...'

   Keep the local `terraform.tfstate` safe. If the account already has a GitHub OIDC provider, import it.
4. In GitHub settings add variables `AWS_ACCOUNT_ID` and `ADMIN_ARN` (from `aws sts get-caller-identity`; for an assumed role use the IAM role ARN), secret `API_KEY` (any long random string), and an environment `production` with yourself as required reviewer (private repos need a paid plan for reviewers).
5. Protect `main`: require a PR and the `test` check.
6. Run the `infra` workflow, approve it, then run the `deploy` workflow.

Call the API with `-H "X-API-Key: <your key>"` at the address from `kubectl get service txn-api`. It is plain HTTP, so use dummy data only.

Run the report now: `kubectl create job --from=cronjob/txn-report report-now`

## Teardown (every session)

Run the `destroy` workflow. The state bucket, ECR repo and IAM roles from `bootstrap/` remain.
