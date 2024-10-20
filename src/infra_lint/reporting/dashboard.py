import json
import logging

import dash
import dash_bootstrap_components as dbc
from dash import dash_table, dcc, html

from infra_lint.reporting.app_layout import create_sidebar
from infra_lint.reporting.callbacks import register_callbacks
from infra_lint.reporting.data_loader import \
    load_report  # Import the data loader

logger = logging.getLogger(__name__)


class DashDashboard:
    def __init__(self, report_path, base_directory, host='127.0.0.1', port=8050):
        """
        Initialize the Dash dashboard with given report and configurations.
        
        :param report_path: Path to the linting report JSON file
        :param base_directory: Base directory for the project
        :param host: Host address for the Dash server
        :param port: Port number for the Dash server
        """
        self.app = dash.Dash(
            __name__,
            external_stylesheets=[dbc.themes.SPACELAB],  # Use Bootstrap for theming
            suppress_callback_exceptions=True
        )
        self.base_directory = base_directory
        self.report_path = report_path
        self.linter_data = self.load_linter_data(report_path)  # Load and process report data
        self.host = host  # Customize host
        self.port = port  # Customize port

        # Build the app layout
        self.app.layout = self.create_app_layout()

        # Register callbacks
        register_callbacks(self.app, self.linter_data)

    def load_linter_data(self, report_path):
        """
        Load the linter data from the given report file.
        :param report_path: Path to the report JSON file
        :return: Parsed linter data as list or dict
        """
        try:
            linter_data = load_report(report_path)
            if not linter_data:
                logger.warning("No linting issues found in the report.")
            else:
                logger.info(f"Linter data loaded from {report_path}.")
            return linter_data
        except FileNotFoundError:
            logger.error(f"Report file not found at {report_path}. Exiting dashboard.")
            return None
        except json.JSONDecodeError:
            logger.error(f"Error decoding JSON from report file: {report_path}")
            return None

    def should_run(self):
        """
        Check if the dashboard should run by verifying if there are linting issues to display.
        
        :return: True if there are linting issues, False otherwise
        """
        if isinstance(self.linter_data, list):
            return len(self.linter_data) > 0  # Return True if list contains linting issues

        if isinstance(self.linter_data, dict):
            return self.linter_data and any(self.linter_data.get("linters", {}).values())  # Check for linting issues

        return False  # Default case: no issues

    def create_table(self):
        """
        Create a Dash DataTable with Linter issues.
        """
        columns = [
            {"name": "Linter", "id": "Linter", "type": "text"},
            {"name": "File", "id": "File", "type": "text"},
            {"name": "Line", "id": "Line", "type": "numeric"},
            {"name": "Description", "id": "Description", "type": "text"},
            {"name": "Severity", "id": "Severity", "type": "text"},
            {"name": "Links", "id": "Links", "type": "text"},
            {"name": "Result", "id": "Context", "type": "text"},  # Add the Result column here
        ]

        table = dash_table.DataTable(
            id='linter-issues-table',
            columns=columns,
            data=self.linter_data,  # Assuming linter_data is in the correct format
            style_table={'overflowX': 'auto'},
            style_cell={
                'textAlign': 'left',
                'whiteSpace': 'normal',
                'height': 'auto',
            },
            style_data_conditional=[
                {
                    'if': {'column_id': 'Line'},
                    'width': '50px',  # Reduce the width of the Line column
                },
                {
                    'if': {'column_id': 'Description'},
                    'width': '250px',  # Ensure Description column has enough space
                },
                {
                    'if': {'filter_query': '{Severity} = "CRITICAL"'},
                    'backgroundColor': '#FF4136',  # Critical severity in red
                    'color': 'white',
                },
                {
                    'if': {'filter_query': '{Context} = "PASSED"'},
                    'backgroundColor': '#2ECC40',  # Passed results in green
                    'color': 'white',
                },
            ]
        )
        return table

    def create_app_layout(self):
        """
        Create the full layout of the app, including the sidebar and content area.
        """
        return dbc.Container([
            dcc.Location(id="url"),  # Allows for navigation
            dbc.Row([
                dbc.Col(create_sidebar(self.linter_data), width=2),  # Sidebar navigation with linter data
                dbc.Col(html.Div(self.create_table(), id="page-content"), width=10),  # Main content layout with table
            ])
        ], fluid=True)

    def run(self):
        """
        Run the Dash dashboard server if linting issues are found.
        """
        if not self.should_run():
            logger.info("No issues to display. Exiting dashboard.")
            return

        issue_count = len(self.linter_data) if isinstance(self.linter_data, list) else len(self.linter_data['linters'])
        logger.info(f"Starting dashboard with {issue_count} linter issues.")

        # Run the Dash server
        self.app.run_server(debug=True, host=self.host, port=self.port)