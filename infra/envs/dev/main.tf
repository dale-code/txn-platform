provider "aws" {
  region = var.region
}

data "aws_caller_identity" "me" {}

locals {
  name  = "txn-dev"
  roles = "arn:aws:iam::${data.aws_caller_identity.me.account_id}:role"
}

module "vpc" {
  source = "../../modules/vpc"
  name   = local.name
}

module "s3" {
  source = "../../modules/s3"
  name   = "${local.name}-data-${data.aws_caller_identity.me.account_id}"
}

module "eks" {
  source          = "../../modules/eks"
  name            = local.name
  subnet_ids      = module.vpc.subnet_ids
  admin_arns      = toset(compact([var.admin_arn, "${local.roles}/txn-gha-apply"]))
  deploy_role_arn = "${local.roles}/txn-gha-deploy"
}

module "iam" {
  source      = "../../modules/iam"
  name        = local.name
  oidc_issuer = module.eks.oidc_issuer
  bucket_arn  = module.s3.arn
}

output "bucket" { value = module.s3.name }
