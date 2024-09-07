import json
import logging
import os
import subprocess

from terraform_linter_tool.linters.base_linter import BaseLinter
from terraform_linter_tool.utils.linter_checker import check_linter_installed

logger = logging.getLogger(__name__)


class TFLintLinter(BaseLinter):
    def run(self, path):
        """
        Run TFLint with the recursive option and return raw JSON result.

        :param path: Directory path to lint with TFLint.
        :return: Raw JSON string output from TFLint.
        """
        logger.debug(f"Received path for TFLint: {path}")  # Add logging to see what is being passed to this method

        if not check_linter_installed('tflint'):
            logger.error("TFLint is not installed. Please install it before running the linter.")
            return {'error': 'TFLint is not installed'}

        # Ensure the path is absolute
        abs_path = os.path.abspath(path)
        logger.debug(f"Absolute path for TFLint: {abs_path}")  # Log the absolute path

        # Check if the directory exists
        if not os.path.isdir(abs_path):
            logger.error(f"Provided directory does not exist: {abs_path}")
            return {'error': f'Provided directory does not exist: {abs_path}'}

        logger.info(f"Running TFLint recursively on directory: {abs_path}")
        try:
            result = subprocess.run(
                ['tflint', '--format', 'json', '--recursive'],  # Added the recursive flag
                capture_output=True, text=True, cwd=abs_path, check=False
            )

            if result.returncode != 0:
                logger.debug(f"TFLint stderr: {result.stderr}")
                if result.stdout:
                    logger.info(f"TFLint produced output despite the error. Returning the raw JSON output...")
                    return result.stdout.strip()
                else:
                    return {'error': f'TFLint failed with return code {result.returncode} and no output.'}

            output = result.stdout.strip()
            if not output:
                logger.warning(f"TFLint did not return any output for directory: {abs_path}")
                return {'error': 'No output from TFLint'}

            return output  # Return raw JSON string

        except subprocess.CalledProcessError as e:
            logger.error(f"Subprocess error occurred while running TFLint: {e}")
            return {'error': f'Unexpected error: {str(e)}'}

        except Exception as e:
            logger.error(f"Unexpected error occurred while running TFLint: {e}")
            return {'error': f'Unexpected error: {str(e)}'}