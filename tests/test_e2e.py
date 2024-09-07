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
def test_end_to_end(setup_report_directory):
    """
    End-to-end test that runs TFLint and TFSec, and checks that reports are generated.
    """
    # Ensure the tools are installed
    assert check_linter_installed('tflint'), "TFLint is not installed!"
    assert check_linter_installed('tfsec'), "TFSec is not installed!"

    # Define the configuration
    report_file_path = os.path.join(setup_report_directory, 'report.json')
    config = {
        'linters': {
            'tflint': {'enabled': True},
            'tfsec': {'enabled': True},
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

            # Parse TFLint results if they are a string
            tflint_results = json_data['linters'].get('tflint', {})
            if isinstance(tflint_results, str):
                tflint_results = json.loads(tflint_results)
            
            # Check that TFLint returned issues or errors
            assert 'issues' in tflint_results or 'errors' in tflint_results, "TFLint did not return any issues or errors!"
            
            # Parse TFSec results if they are a string
            tfsec_results = json_data['linters'].get('tfsec', {})
            if isinstance(tfsec_results, str):
                tfsec_results = json.loads(tfsec_results)
            
            # Check that TFSec returned results or errors
            assert 'results' in tfsec_results or 'errors' in tfsec_results, "TFSec did not return any results or errors!"
            
        except json.JSONDecodeError:
            pytest.fail(f"Report at {generated_report_path} is not valid JSON!")