import json
import logging
import os
from typing import Dict

import click

from terraform_linter_tool.config import ensure_config_exists, load_config
from terraform_linter_tool.linters.tflint import TFLintLinter
from terraform_linter_tool.linters.tfsec import TFSecLinter
from terraform_linter_tool.models.tflint_model import TFLintResult
from terraform_linter_tool.models.tfsec_model import TFSecReport
from terraform_linter_tool.reporting.dash import DashDashboard
from terraform_linter_tool.utils.linter_checker import check_linter_installed
from terraform_linter_tool.utils.report_generator import generate_report
from terraform_linter_tool.utils.terraform_utils import \
    validate_terraform_directory

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@click.group()
def cli():
    """CLI group for Infralint."""
    pass

@cli.command()
@click.argument('directory', type=click.Path(exists=True), default='.')
@click.option('--config', type=click.Path(exists=True), help="Path to the configuration file.")
@click.option('--output', type=str, help="Specify output format (json or html) and path.")
@click.option('--no-dash', is_flag=True, help="Do not run the dashboard after linting.")
def run(directory, config, output, no_dash):
    """
    Run multiple Terraform linters and generate a report. By default, it will launch the Dash dashboard after the report is generated.
    """

    # Ensure the config exists
    logger.debug(f"Config file path received: {config}")
    if not config:
        config = ensure_config_exists()
        logger.debug(f"Using default config: {config}")
    
    # Load the config data
    try:
        config_data = load_config(config)
        logger.debug(f"Config data loaded: {config_data}")
    except FileNotFoundError as e:
        logger.error(f"Configuration file not found: {e}")
        return
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        return

    # Handle output format and path if provided
    if output:
        try:
            output_format, output_path = output.split(':')
            if validate_output_format(output_format):
                config_data['output']['format'] = output_format
                config_data['output']['save_to'] = output_path
            else:
                logger.error("Invalid output format specified.")
                return
        except ValueError:
            logger.error(f"Invalid output format argument: {output}")
            return

    # Validate and run linters
    logger.debug(f"Validating directory: {directory}")
    if not validate_terraform_directory(directory):
        logger.error(f"Invalid Terraform directory: {directory}")
        return

    logger.info(f"Validated directory: {directory}")
    report_path = run_linters_and_generate_report(config_data, directory)
    logger.info(f"Report generated at: {report_path}")

    # Only skip Dash if the user specified `--no-dash`
    if not no_dash:
        base_directory = os.path.abspath(directory)
        logger.info(f"Starting the Dash app with report from: {report_path}")
        dashboard = DashDashboard(report_path=report_path, base_directory=base_directory)
        dashboard.run()

def validate_output_format(output_format):
    if output_format not in ['json', 'html']:
        logger.error(f"Invalid output format: {output_format}. Supported formats: json, html.")
        return False
    return True

def run_linter(linter_name, LinterClass, directory: str):
    """
    Runs the specified linter and returns raw results or error messages.
    """
    logger.debug(f"Checking if {linter_name} is installed...")
    if check_linter_installed(linter_name):
        logger.info(f"Running {linter_name} on directory: {directory}")
        linter_instance = LinterClass()
        try:
            return linter_instance.run(directory)  # Pass the correct directory path
        except Exception as e:
            logger.error(f"Failed to run {linter_name}: {e}")
            return {'error': f"Failed to run {linter_name}: {e}"}
    else:
        logger.error(f"{linter_name} is not installed.")
        return {'error': f'{linter_name} is not installed'}

def run_linters_and_generate_report(config: Dict, directory: str) -> str:
    """
    Runs all configured linters, generates, and saves reports.
    """
    results = {'summary': {'directory': directory, 'linted_files': 0}, 'linters': {}}
    linters = [('tflint', TFLintLinter, TFLintResult), ('tfsec', TFSecLinter, TFSecReport)]

    for linter_name, LinterClass, ResultModel in linters:
        if config['linters'].get(linter_name, {}).get('enabled', False):
            logger.debug(f"Running linter {linter_name} for directory {directory}")
            raw_result = run_linter(linter_name, LinterClass, directory)

            # Check if raw_result is a string and try to parse it into a dictionary
            if isinstance(raw_result, str):
                try:
                    raw_result = json.loads(raw_result)  # Parse the JSON string
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON from {linter_name}: {e}")
                    results['linters'][linter_name] = {'error': f"Failed to parse JSON: {e}"}
                    continue

            if 'error' not in raw_result:
                try:
                    parsed_result = ResultModel.model_validate(raw_result)  # Use model_validate
                    results['linters'][linter_name] = parsed_result.model_dump()
                    results['summary']['linted_files'] += 1
                except ValueError as e:
                    logger.error(f"Failed to parse {linter_name} output: {e}")
                    results['linters'][linter_name] = {'error': f'Failed to parse {linter_name} output: {e}'}
            else:
                results['linters'][linter_name] = {'error': raw_result['error']}
                logger.error(f"{linter_name} encountered an error.")
    
    # Generate the report
    generate_report(results, config['output'])
    return config['output']['save_to']

if __name__ == '__main__':
    cli()