import json
import os

import pytest

pytestmark = pytest.mark.deprecated("remove: mocks scanners")

from ai_sec.linter_runner import run_linters_and_generate_report
from ai_sec.utils.infra_utils import detect_infra_files
from ai_sec.utils.linter_checker import check_linter_installed


@pytest.fixture(scope='module')
def setup_report_directory(tmpdir_factory):
    """Fixture to create a temporary report directory."""
    report_dir = tmpdir_factory.mktemp('reports')
    return str(report_dir)


@pytest.mark.integration
@pytest.mark.parametrize("framework_dir", [
    "terraform",
    "cloudformation",
    "kubernetes"
])
def test_frameworks_end_to_end(setup_report_directory, framework_dir, monkeypatch):
    """
    End-to-end test that runs Checkov for each framework and checks that reports are generated.
    This test uses parametrize to run for each supported framework (Terraform, CloudFormation, Kubernetes).
    """

    # Ensure Checkov is installed
    assert check_linter_installed('checkov'), "Checkov is not installed!"

    # Remove the OPENAI_API_KEY for this test to prevent its use
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    # Define the path for the specific framework directory (e.g., tests/terraform, tests/cloudformation, etc.)
    framework_path = os.path.join('tests', framework_dir)

    # Detect the infrastructure type
    infra_type = detect_infra_files(framework_path)
    assert infra_type, f"Failed to detect infrastructure type in {framework_path}"

    # Define the configuration for the report generation
    report_file_path = os.path.join(setup_report_directory, f'report_{infra_type}.json')
    config = {
        'linters': {
            'checkov': {'enabled': True},
            'framework': infra_type  # Pass the detected framework type here
        },
        'output': {
            'format': 'json',
            'save_to': report_file_path
        }
    }

    # Run linters and generate the report
    generated_report_path = run_linters_and_generate_report(config, framework_path)

    # Check that the report was generated at the expected path
    assert os.path.exists(generated_report_path), f"Report was not generated at {generated_report_path}!"

    # Open the report and ensure it's valid JSON
    with open(generated_report_path, 'r') as report_file:
        try:
            json_data = json.load(report_file)
            assert 'linters' in json_data, "The report does not contain linter results!"

            # Check if there are any errors in the Checkov results
            if 'error' in json_data['linters'].get('checkov', {}):
                pytest.fail(f"Checkov returned an error: {json_data['linters']['checkov']['error']}")

            # Parse Checkov results
            checkov_results = json_data['linters'].get('checkov', [])

            # Ensure that the processed results are not empty
            assert len(checkov_results) > 0, f"Checkov did not return any processed issues for {infra_type}!"

            # Check the structure of the processed Checkov results
            for issue in checkov_results:
                assert 'Linter' in issue, f"Processed Checkov issue for {infra_type} missing 'Linter' field"
                assert 'File' in issue, f"Processed Checkov issue for {infra_type} missing 'File' field"
                assert 'Description' in issue, f"Processed Checkov issue for {infra_type} missing 'Description' field"
                assert 'Severity' in issue, f"Processed Checkov issue for {infra_type} missing 'Severity' field"

        except json.JSONDecodeError:
            pytest.fail(f"Report at {generated_report_path} is not valid JSON!")