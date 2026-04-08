locals {
  # Determine if we should create an IRSA-enabled role (real AWS + EKS)
  use_irsa = var.eks_cluster_oidc_provider_arn != ""

  # Extract the OIDC provider host from the ARN
  # ARN format: arn:aws:iam::ACCOUNT:oidc-provider/oidc.eks.REGION.amazonaws.com/id/XXXX
  oidc_provider_url = local.use_irsa ? replace(
    data.aws_iam_openid_connect_provider.eks[0].url,
    "https://", ""
  ) : ""
}

# ── OIDC provider data source (only for IRSA) ─────────────────────────────────
data "aws_iam_openid_connect_provider" "eks" {
  count = local.use_irsa ? 1 : 0
  arn   = var.eks_cluster_oidc_provider_arn
}

# ── IAM assume-role policy ────────────────────────────────────────────────────
# When IRSA is available: only the specific Kubernetes ServiceAccount can assume.
# Otherwise: EC2 / generic service assume (e.g. for local/LocalStack use).
data "aws_iam_policy_document" "assume_role" {
  # IRSA trust relationship
  dynamic "statement" {
    for_each = local.use_irsa ? [1] : []
    content {
      effect  = "Allow"
      actions = ["sts:AssumeRoleWithWebIdentity"]

      principals {
        type        = "Federated"
        identifiers = [var.eks_cluster_oidc_provider_arn]
      }

      condition {
        test     = "StringEquals"
        variable = "${local.oidc_provider_url}:sub"
        values   = ["system:serviceaccount:${var.eks_namespace}:${var.eks_service_account_name}"]
      }

      condition {
        test     = "StringEquals"
        variable = "${local.oidc_provider_url}:aud"
        values   = ["sts.amazonaws.com"]
      }
    }
  }

  # Fallback: EC2/task-execution trust (for non-IRSA environments)
  dynamic "statement" {
    for_each = local.use_irsa ? [] : [1]
    content {
      effect  = "Allow"
      actions = ["sts:AssumeRole"]

      principals {
        type        = "Service"
        identifiers = ["ec2.amazonaws.com"]
      }
    }
  }
}

# ── IAM Role ─────────────────────────────────────────────────────────────────
resource "aws_iam_role" "api" {
  name               = "${var.project_name}-${var.environment}-api-role"
  assume_role_policy = data.aws_iam_policy_document.assume_role.json

  tags = merge(var.tags, {
    Name = "${var.project_name}-${var.environment}-api-role"
  })
}

# ── DynamoDB policy ───────────────────────────────────────────────────────────
data "aws_iam_policy_document" "dynamodb" {
  statement {
    sid    = "DynamoDBTableAccess"
    effect = "Allow"

    actions = [
      "dynamodb:PutItem",
      "dynamodb:GetItem",
      "dynamodb:UpdateItem",
      "dynamodb:DeleteItem",
      "dynamodb:Scan",
      "dynamodb:Query",
      "dynamodb:DescribeTable",
    ]

    resources = [
      var.dynamodb_table_arn,
      "${var.dynamodb_table_arn}/index/*",
    ]
  }
}

resource "aws_iam_policy" "dynamodb" {
  name        = "${var.project_name}-${var.environment}-dynamodb-policy"
  description = "Grants the API least-privilege access to the users DynamoDB table"
  policy      = data.aws_iam_policy_document.dynamodb.json
  tags        = var.tags
}

resource "aws_iam_role_policy_attachment" "dynamodb" {
  role       = aws_iam_role.api.name
  policy_arn = aws_iam_policy.dynamodb.arn
}

# ── S3 policy ─────────────────────────────────────────────────────────────────
data "aws_iam_policy_document" "s3" {
  statement {
    sid    = "S3AvatarUpload"
    effect = "Allow"

    actions = [
      "s3:PutObject",
      "s3:GetObject",
      "s3:DeleteObject",
    ]

    resources = ["${var.s3_bucket_arn}/avatars/*"]
  }

  statement {
    sid       = "S3BucketList"
    effect    = "Allow"
    actions   = ["s3:ListBucket"]
    resources = [var.s3_bucket_arn]
  }
}

resource "aws_iam_policy" "s3" {
  name        = "${var.project_name}-${var.environment}-s3-policy"
  description = "Grants the API least-privilege access to avatar S3 bucket"
  policy      = data.aws_iam_policy_document.s3.json
  tags        = var.tags
}

resource "aws_iam_role_policy_attachment" "s3" {
  role       = aws_iam_role.api.name
  policy_arn = aws_iam_policy.s3.arn
}
