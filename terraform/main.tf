terraform {
  required_version = ">= 1.6"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region                      = var.aws_region
  access_key                  = var.aws_access_key_id
  secret_key                  = var.aws_secret_access_key
  skip_credentials_validation = var.aws_endpoint_url != "" ? true : false
  skip_metadata_api_check     = var.aws_endpoint_url != "" ? true : false
  skip_requesting_account_id  = var.aws_endpoint_url != "" ? true : false
  s3_use_path_style           = var.aws_endpoint_url != "" ? true : false

  dynamic "endpoints" {
    for_each = var.aws_endpoint_url != "" ? [1] : []
    content {
      dynamodb = var.aws_endpoint_url
      s3       = var.aws_endpoint_url
      iam      = var.aws_endpoint_url
      sts      = var.aws_endpoint_url
    }
  }
}

# ── DynamoDB ──────────────────────────────────────────────────────────────────
module "dynamodb" {
  source      = "./modules/dynamodb"
  table_name  = "${var.project_name}-users"
  environment = var.environment
  tags        = local.common_tags
}

# ── S3 ────────────────────────────────────────────────────────────────────────
module "s3" {
  source      = "./modules/s3"
  bucket_name = var.project_name
  environment = var.environment
  tags        = local.common_tags
}

# ── IAM ───────────────────────────────────────────────────────────────────────
module "iam" {
  source             = "./modules/iam"
  project_name       = var.project_name
  environment        = var.environment
  dynamodb_table_arn = module.dynamodb.table_arn
  s3_bucket_arn      = module.s3.bucket_arn
  tags               = local.common_tags

  # EKS IRSA: set these when deploying against real AWS + EKS
  eks_cluster_oidc_provider_arn = var.eks_cluster_oidc_provider_arn
  eks_namespace                 = var.eks_namespace
  eks_service_account_name      = var.eks_service_account_name
}

locals {
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}
