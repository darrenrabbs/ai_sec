import json

import pytest

from terraform_linter_tool.models.checkov_model import CheckovResult


@pytest.fixture
def checkov_mock_data():
    return {
        "results": {
            "failed_checks": [
                {
                    "check_id": "CKV_AWS_39",
                    "bc_check_id": "BC_AWS_KUBERNETES_2",
                    "check_name": "Ensure Amazon EKS public endpoint disabled",
                    "check_result": {
                        "result": "FAILED",
                        "evaluated_keys": ["vpc_config.endpoint_public_access"]
                    },
                    "code_block": [
                        [25, 'resource "aws_eks_cluster" "this" {'],
                        [26, '  name = var.cluster_name'],
                        [27, '  role_arn = aws_iam_role.eks_role.arn'],
                        [28, '  vpc_config {'],
                        [29, '    subnet_ids = var.subnet_ids'],
                        [30, '    endpoint_public_access = true'],
                        [31, '  }'],
                        [32, '}']
                    ],
                    "file_path": "/modules/eks-cluster/main.tf",
                    "file_abs_path": "/Users/darrenrabbitt/Desktop/dev/side-projects/riskshield/infra/eks/modules/eks-cluster/main.tf",
                    "repo_file_path": "/modules/eks-cluster/main.tf",
                    "file_line_range": [25, 38],
                    "resource": "module.eks_cluster.aws_eks_cluster.this",
                    "evaluations": None,
                    "check_class": "checkov.terraform.checks.resource.aws.EKSPublicAccess",
                    "guideline": "https://docs.prismacloud.io/en/enterprise-edition/policy-reference/aws-policies/aws-kubernetes-policies/bc-aws-kubernetes-2"
                }
            ],
            "passed_checks": []
        }
    }


def test_checkov_model(checkov_mock_data):
    # Convert mock data to JSON string
    mock_data_as_json = json.dumps(checkov_mock_data)
    
    # Call from_raw_json with the JSON string
    result = CheckovResult.from_raw_json(mock_data_as_json)

    # Verify failed checks
    assert len(result.failed_checks) == 1
    failed_check = result.failed_checks[0]

    # Assertions based on the failed check
    assert failed_check.check_id == "CKV_AWS_39"
    assert failed_check.file_path == "/modules/eks-cluster/main.tf"
    assert failed_check.message == "Ensure Amazon EKS public endpoint disabled"
    assert failed_check.severity is None  # No severity in the data
    assert failed_check.guideline == "https://docs.prismacloud.io/en/enterprise-edition/policy-reference/aws-policies/aws-kubernetes-policies/bc-aws-kubernetes-2"
    assert failed_check.line_number_start == 25
    assert failed_check.line_number_end == 38