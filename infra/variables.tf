variable "region" {
  default = "ap-south-1"
}

variable "account_id" {
  description = "Your AWS account ID — set in terraform.tfvars"
}

variable "project" {
  default = "cost-detective"
}