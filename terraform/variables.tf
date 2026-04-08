variable "aws_region" {
  description = "AWS region to deploy resources into"
  type        = string
  default     = "us-east-1"
}

variable "aws_access_key_id" {
  description = "AWS access key ID (use IAM role / IRSA in production)"
  type        = string
  default     = "test"
  sensitive   = true
}

variable "aws_secret_access_key" {
  description = "AWS secret access key (use IAM role / IRSA in production)"
  type        = string
  default     = "test"
  sensitive   = true
}

variable "aws_endpoint_url" {
  description = "Custom AWS endpoint URL (e.g. LocalStack). Leave empty for real AWS."
  type        = string
  default     = ""
}

variable "project_name" {
  description = "Project name prefix used for all resource names"
  type        = string
  default     = "prima-tech-challenge"
}

variable "environment" {
  description = "Deployment environment: local | staging | production"
  type        = string
  default     = "production"

  validation {
    condition     = contains(["local", "staging", "production"], var.environment)
    error_message = "environment must be one of: local, staging, production"
  }
}

# ── EKS / IRSA (optional – only needed for real EKS deployments) ─────────────
variable "eks_cluster_oidc_provider_arn" {
  description = "ARN of the EKS OIDC provider (required for IRSA). Leave empty for LocalStack."
  type        = string
  default     = ""
}

variable "eks_namespace" {
  description = "Kubernetes namespace where the API runs (used for IRSA trust policy)"
  type        = string
  default     = "prima"
}

variable "eks_service_account_name" {
  description = "Kubernetes ServiceAccount name (used for IRSA trust policy)"
  type        = string
  default     = "prima-api"
}
