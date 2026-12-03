import pytest

pytestmark = pytest.mark.deprecated("remove: mocks scanners")

from ai_sec.models.tflint_model import TFLintResult


@pytest.fixture
def tflint_mock_data():
    return {
        "issues": [
            {
                "rule": {
                    "name": "terraform_typed_variables",
                    "severity": "warning"
                },
                "message": "`region` variable has no type",
                "range": {
                    "filename": "eks/variables.tf",
                    "start": {"line": 2, "column": 1},
                    "end": {"line": 2, "column": 18}
                }
            }
        ],
        "errors": []
    }


def test_tflint_model(tflint_mock_data):
    result = TFLintResult.model_validate(tflint_mock_data)  # Use model_validate instead of parse_obj
    assert len(result.issues) == 1
    assert result.issues[0].rule.name == "terraform_typed_variables"
    assert result.issues[0].range.filename == "eks/variables.tf"