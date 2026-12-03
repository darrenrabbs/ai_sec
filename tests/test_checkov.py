import json

import pytest

pytestmark = pytest.mark.deprecated("remove: mocks scanners")

from ai_sec.models.checkov_model import CheckovResult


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


@pytest.fixture
def cloudformation_mock_data():
    return {
        "results": {
            "failed_checks": [
                {
                    "check_id": "CKV_AWS_21",
                    "bc_check_id": "BC_AWS_CloudFormation_21",
                    "check_name": "Ensure CloudFormation stacks have termination protection enabled",
                    "check_result": {
                        "result": "FAILED",
                        "evaluated_keys": ["Resources.MyStack.Properties.EnableTerminationProtection"]
                    },
                    "code_block": [
                        [1, 'Resources:'],
                        [2, '  MyStack:'],
                        [3, '    Type: "AWS::CloudFormation::Stack"'],
                        [4, '    Properties:'],
                        [5, '      EnableTerminationProtection: false']
                    ],
                    "file_path": "/cloudformation/my_stack.yml",
                    "file_abs_path": "/Users/darrenrabbitt/Desktop/dev/side-projects/riskshield/infra/cloudformation/my_stack.yml",
                    "repo_file_path": "/cloudformation/my_stack.yml",
                    "file_line_range": [1, 5],
                    "resource": "Resources.MyStack",
                    "evaluations": None,
                    "check_class": "checkov.cloudformation.checks.resource.aws.CloudFormationTerminationProtection",
                    "guideline": "https://docs.prismacloud.io/en/enterprise-edition/policy-reference/aws-policies/cloudformation-policies/bc-aws-cloudformation-21"
                }
            ],
            "passed_checks": []
        }
    }


@pytest.fixture
def kubernetes_mock_data():
    return {
        "results": {
            "failed_checks": [
                {
                    "check_id": "CKV_K8S_29",
                    "bc_check_id": "BC_K8S_43",
                    "check_name": "Apply security context to your pods and containers",
                    "check_result": {
                        "result": "FAILED",
                        "evaluated_keys": []
                    },
                    "code_block": [
                        [1, 'apiVersion: apps/v1'],
                        [2, 'kind: Deployment'],
                        [3, 'metadata:'],
                        [4, '  name: nginx-deployment'],
                        [5, '  labels:'],
                        [6, '    app: nginx'],
                        [7, 'spec:'],
                        [8, '  replicas: 3'],
                        [9, '  selector:']
                    ],
                    "file_path": "/k8s/deployments/nginx-deployment.yaml",
                    "file_abs_path": "/Users/darrenrabbitt/Desktop/dev/side-projects/riskshield/infra/k8s/nginx-deployment.yaml",
                    "repo_file_path": "/k8s/deployments/nginx-deployment.yaml",
                    "file_line_range": [1, 9],
                    "resource": "Deployment.apps/nginx-deployment",
                    "evaluations": None,
                    "check_class": "checkov.kubernetes.checks.resource.k8s.SecurityContext",
                    "guideline": "https://docs.prismacloud.io/en/enterprise-edition/policy-reference/kubernetes-policies/kubernetes-policy-index/bc-k8s-43"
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


def test_checkov_cloudformation_model(cloudformation_mock_data):
    # Convert mock data to JSON string
    mock_data_as_json = json.dumps(cloudformation_mock_data)
    
    # Call from_raw_json with the JSON string
    result = CheckovResult.from_raw_json(mock_data_as_json)

    # Verify failed checks
    assert len(result.failed_checks) == 1
    failed_check = result.failed_checks[0]

    # Assertions based on the failed check
    assert failed_check.check_id == "CKV_AWS_21"
    assert failed_check.file_path == "/cloudformation/my_stack.yml"
    assert failed_check.message == "Ensure CloudFormation stacks have termination protection enabled"
    assert failed_check.severity is None  # No severity in the data
    assert failed_check.guideline == "https://docs.prismacloud.io/en/enterprise-edition/policy-reference/aws-policies/cloudformation-policies/bc-aws-cloudformation-21"
    assert failed_check.line_number_start == 1
    assert failed_check.line_number_end == 5


def test_checkov_kubernetes_model(kubernetes_mock_data):
    # Convert mock data to JSON string
    mock_data_as_json = json.dumps(kubernetes_mock_data)
    
    # Call from_raw_json with the JSON string
    result = CheckovResult.from_raw_json(mock_data_as_json)

    # Verify failed checks
    assert len(result.failed_checks) == 1
    failed_check = result.failed_checks[0]

    # Assertions based on the failed check
    assert failed_check.check_id == "CKV_K8S_29"
    assert failed_check.file_path == "/k8s/deployments/nginx-deployment.yaml"
    assert failed_check.message == "Apply security context to your pods and containers"
    assert failed_check.severity is None  # No severity in the data
    assert failed_check.guideline == "https://docs.prismacloud.io/en/enterprise-edition/policy-reference/kubernetes-policies/kubernetes-policy-index/bc-k8s-43"
    assert failed_check.line_number_start == 1
    assert failed_check.line_number_end == 9