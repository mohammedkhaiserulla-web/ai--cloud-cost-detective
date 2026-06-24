output "api_url" {
  value = "${aws_apigatewayv2_stage.prod.invoke_url}"
}

output "frontend_url" {
  value = "http://${aws_s3_bucket_website_configuration.frontend.website_endpoint}"
}

output "cognito_user_pool_id" {
  value = aws_cognito_user_pool.main.id
}

output "cognito_client_id" {
  value = aws_cognito_user_pool_client.main.id
}

output "dynamodb_table" {
  value = aws_dynamodb_table.main.name
}