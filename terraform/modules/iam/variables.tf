variable "project_name" {
  description = "Project name used in resource naming"
  type        = string
}

variable "environment" {
  description = "Deployment environment"
  type        = string
}

variable "dynamodb_table_arn" {
  description = "ARN of the DynamoDB table to grant access to"
  type        = string
}

variable "s3_bucket_arn" {
  description = "ARN of the S3 bucket to grant access to"
  type        = string
}

variable "tags" {
  description = "Resource tags"
  type        = map(string)
  default     = {}
}

variable "eks_cluster_oidc_provider_arn" {
  description = "ARN of the EKS OIDC provider for IRSA. Leave empty for non-EKS."
  type        = string
  default     = ""
}

variable "eks_namespace" {
  description = "Kubernetes namespace (used in IRSA trust policy)"
  type        = string
  default     = "prima"
}

variable "eks_service_account_name" {
  description = "Kubernetes ServiceAccount name (used in IRSA trust policy)"
  type        = string
  default     = "prima-api"
}
