provider "aws" {
  region = "eu-west-1"
}

variable "instance_type" {
  default = "t3.micro"
}

resource "aws_s3_bucket" "logs" {
  bucket = "example-logs-bucket"
}

resource "aws_security_group" "ssh" {
  name        = "allow-ssh"
  description = "Allow SSH from anywhere"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "web" {
  ami                    = "ami-12345678"
  instance_type          = var.instance_type
  vpc_security_group_ids = [aws_security_group.ssh.id]
}
