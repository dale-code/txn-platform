variable "region" {
  type    = string
  default = "us-east-1"
}

# Your IAM user or role ARN, so kubectl works from your machine
variable "admin_arn" {
  type    = string
  default = ""
}
