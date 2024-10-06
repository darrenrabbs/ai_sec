from typing import Dict, List

from terraform_linter_tool.models.checkov_model import (CheckovIssue,
                                                        CheckovResult)
from terraform_linter_tool.processor.lint_processor import LinterProcessor


class CheckovProcessor(LinterProcessor):
    def process_data(self, linter_results: Dict) -> List[Dict]:
        """Process Checkov results and append to linter_data."""
        data = []
        for issue in linter_results.get('failed_checks', []):
            checkov_issue = CheckovIssue(
                check_id=issue.get("check_id"),
                message=issue.get("message"),
                result=issue.get("result", "FAILED"),
                file_path=issue.get("file_path"),
                line_number_start=issue.get("line_number_start"),
                line_number_end=issue.get("line_number_end"),
                severity=issue.get("severity"),
                guideline=issue.get("guideline")
            )
            data.append({
                'Linter': 'Checkov',
                'File': checkov_issue.file_path,
                'Line': checkov_issue.line_number_start,
                'Description': checkov_issue.message,
                'Severity': checkov_issue.severity.upper() if checkov_issue.severity else "UNKNOWN",
                'Links': [checkov_issue.guideline] if checkov_issue.guideline else []
            })
        return data