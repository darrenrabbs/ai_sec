from typing import Dict, List

from infra_lint.models.tfsec_model import TFSecResult
from infra_lint.processor.lint_processor import LinterProcessor

# infra_lint/processor/tfsec_processor.py


class TFSecProcessor(LinterProcessor):
    def __init__(self, framework: str, base_directory=None):
        super().__init__(framework=framework)
        self.base_directory = base_directory

    def process_data(self, linter_results: Dict) -> List[Dict]:
        """Process TFSec results and append to linter_data."""
        data = []
        for result in linter_results.get('results', []):
            tfsec_result = TFSecResult.parse_obj(result)
            data.append({
                'Linter': 'TFSec',
                'File': tfsec_result.get_file_path(self.base_directory),
                'Line': tfsec_result.location.start_line,
                'Description': tfsec_result.rule_description,
                'Severity': tfsec_result.severity.upper(),
                'Links': tfsec_result.links
            })
        return data
