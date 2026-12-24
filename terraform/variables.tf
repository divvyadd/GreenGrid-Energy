variable "ami_id" {
  description = "Ubuntu 22.04 AMI"
  type        = string
  default     = "ami-0f880068ea8cb0f49"
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.micro"
}

variable "ssh_cidr" {
  description = "Allowed SSH source"
  type        = string
  default     = "138.252.201.7/32"
}
