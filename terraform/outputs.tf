output "dynamodb_table_name" {
  description = "DynamoDB table name"
  value       = module.dynamodb.table_name
}

output "dynamodb_table_arn" {
  description = "DynamoDB table ARN"
  value       = module.dynamodb.table_arn
}

output "s3_bucket_name" {
  description = "S3 bucket name"
  value       = module.s3.bucket_name
}

output "s3_bucket_arn" {
  description = "S3 bucket ARN"
  value       = module.s3.bucket_arn
}

output "api_role_arn" {
  description = "IAM role ARN for the API (use with IRSA or EC2 instance profile)"
  value       = module.iam.api_role_arn
}

output "api_role_name" {
  description = "IAM role name"
  value       = module.iam.api_role_name
}
