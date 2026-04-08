resource "aws_dynamodb_table" "users" {
  name         = var.table_name
  billing_mode = "PAY_PER_REQUEST" # On-demand; no capacity planning needed
  hash_key     = "email"

  attribute {
    name = "email"
    type = "S"
  }

  # Point-in-time recovery for production resilience
  # Skipped in local env as LocalStack CE has limited support
  dynamic "point_in_time_recovery" {
    for_each = var.environment != "local" ? [1] : []
    content {
      enabled = var.environment == "production"
    }
  }

  # Server-side encryption with AWS-managed key
  # Skipped in local env as LocalStack CE has limited support
  dynamic "server_side_encryption" {
    for_each = var.environment != "local" ? [1] : []
    content {
      enabled = true
    }
  }

  tags = merge(var.tags, {
    Name = var.table_name
  })
}
