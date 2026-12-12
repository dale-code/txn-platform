# IRSA: lets the txn-app service account use S3 without stored keys.
variable "name" { type = string }
variable "oidc_issuer" { type = string }
variable "bucket_arn" { type = string }

resource "aws_iam_openid_connect_provider" "eks" {
  url            = var.oidc_issuer
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.eks.arn]
    }

    condition {
      test     = "StringEquals"
      variable = "${trimprefix(var.oidc_issuer, "https://")}:sub"
      values   = ["system:serviceaccount:default:txn-app"]
    }

    condition {
      test     = "StringEquals"
      variable = "${trimprefix(var.oidc_issuer, "https://")}:aud"
      values   = ["sts.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "s3" {
  statement {
    actions   = ["s3:ListBucket"]
    resources = [var.bucket_arn]
  }

  statement {
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${var.bucket_arn}/uploads/*", "${var.bucket_arn}/reports/*"]
  }
}

resource "aws_iam_role" "app" {
  name               = "${var.name}-app"
  assume_role_policy = data.aws_iam_policy_document.assume.json
}

resource "aws_iam_role_policy" "s3" {
  name   = "s3"
  role   = aws_iam_role.app.id
  policy = data.aws_iam_policy_document.s3.json
}
