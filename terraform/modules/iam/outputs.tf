output "api_role_arn" {
  description = "IAM role ARN for the API service"
  value       = aws_iam_role.api.arn
}

output "api_role_name" {
  description = "IAM role name"
  value       = aws_iam_role.api.name
}
