import json
import os

import pytest

from terraform_linter_tool.linter_runner import run_linters_and_generate_report
from terraform_linter_tool.utils.linter_checker import check_linter_installed


@pytest.fixture(scope='module')
def setup_report_directory(tmpdir_factory):
    """Fixture to create a temporary report directory."""
    report_dir = tmpdir_factory.mktemp('reports')
    return str(report_dir)


@pytest.mark.integration
def test_checkov_end_to_end(setup_report_directory):
    """
    End-to-end test that runs Checkov and checks that reports are generated.
    """
    # Ensure Checkov is installed
    assert check_linter_installed('checkov'), "Checkov is not installed!"

    # Define the configuration
    report_file_path = os.path.join(setup_report_directory, 'report.json')
    config = {
        'linters': {
            'checkov': {'enabled': True},
        },
        'output': {
            'format': 'json',
            'save_to': report_file_path
        }
    }

    # Run linters and generate the report
    generated_report_path = run_linters_and_generate_report(config, 'tests')

    # Check that the report was generated at the expected path
    assert os.path.exists(generated_report_path), f"Report was not generated at {generated_report_path}!"

    # Open the report and ensure it's valid JSON
    with open(generated_report_path, 'r') as report_file:
        try:
            json_data = json.load(report_file)
            assert 'linters' in json_data, "The report does not contain linter results!"

            # Parse Checkov results if they are a string
            checkov_results = json_data['linters'].get('checkov', {})
            if isinstance(checkov_results, str):
                checkov_results = json.loads(checkov_results)

            # Check that Checkov returned failed or passed checks
            assert 'failed_checks' in checkov_results or 'passed_checks' in checkov_results, "Checkov did not return any checks!"
            
        except json.JSONDecodeError:
            pytest.fail(f"Report at {generated_report_path} is not valid JSON!")