output "instance_id" {
  value = aws_instance.greengrid.id
}

output "public_ip" {
  value = aws_instance.greengrid.public_ip
}

output "vpc_id" {
  value = aws_vpc.greengrid.id
}

output "security_group_id" {
  value = aws_security_group.web.id
}
