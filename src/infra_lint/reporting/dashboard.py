import json
import logging

import dash
import dash_bootstrap_components as dbc
from dash import dash_table, dcc, html

from infra_lint.reporting.app_layout import create_sidebar, get_columns
from infra_lint.reporting.callbacks import register_callbacks
from infra_lint.reporting.data_loader import load_report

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

        # Build the app layout with header and footer, and include the modal
        self.app.layout = self.create_app_layout()

        # Register callbacks
        self.register_callbacks()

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
        columns = get_columns()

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

    def create_modal(self):
        """
        Create a modal to display detailed information about selected linter issues.
        """
        return dbc.Modal(
            [
                dbc.ModalHeader(dbc.ModalTitle("Linter Issue Details")),
                dbc.ModalBody(html.Div(id="modal-body")),  # This will hold the issue details
                dbc.ModalFooter(
                    dbc.Button("Close", id="close-modal-btn", className="ms-auto", n_clicks=0)
                ),
            ],
            id="modal",
            is_open=False,
        )

    def create_summary_cards(self):
        """
        Create summary cards to display passed, failed, and skipped checks.
        """
        summary = {}
        if isinstance(self.linter_data, dict):
            summary = self.linter_data.get("summary", {})

        passed = summary.get('passed', 0)
        failed = summary.get('failed', 0)
        skipped = summary.get('skipped', 0)
        passed_percentage, failed_percentage = self.calculate_percentage({
            'passed': passed,
            'failed': failed,
            'skipped': skipped
        })

        summary_cards = dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H4("Passed Checks", className="card-title"),
                    html.P(f"{passed} ({passed_percentage:.2f}%)"),
                ])
            ], color="success", inverse=True), width=4),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H4("Failed Checks", className="card-title"),
                    html.P(f"{failed} ({failed_percentage:.2f}%)"),
                ])
            ], color="danger", inverse=True), width=4),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H4("Skipped Checks", className="card-title"),
                    html.P(f"{skipped}"),
                ])
            ], color="warning", inverse=True), width=4),
        ])
        return summary_cards

    def calculate_percentage(self, summary):
        """
        Calculate the percentage of passed and failed checks.
        """
        total_checks = summary.get('passed', 0) + summary.get('failed', 0) + summary.get('skipped', 0)
        passed_percentage = (summary.get('passed', 0) / total_checks) * 100 if total_checks else 0
        failed_percentage = (summary.get('failed', 0) / total_checks) * 100 if total_checks else 0
        return passed_percentage, failed_percentage

    def create_header(self):
        """
        Create the header for the dashboard.
        """
        return dbc.NavbarSimple(
            brand="InfraLint Dashboard",
            color="primary",
            dark=True,
            fluid=True
        )

    def create_footer(self):
        """
        Create the footer for the dashboard.
        """
        return dbc.Container([
            dbc.Row([
                dbc.Col(html.P("InfraLint Dashboard © 2024"), className="text-center"),
            ])
        ], fluid=True, className="footer")

    def create_app_layout(self):
        """
        Create the full layout of the app, including header, sidebar, content area, modal, and footer.
        """
        return dbc.Container([
            dcc.Location(id="url"),  # Tracks the URL for dynamic content loading
            self.create_header(),  # Header at the top
            dbc.Row([
                dbc.Col(create_sidebar(self.linter_data, "/"), width=2),  # Sidebar with linters
                dbc.Col(html.Div(id="page-content"), width=10),  # Main content will be dynamically loaded here
            ]),
            self.create_footer(),  # Footer at the bottom of the page
            self.create_modal()  # Modal for issue details
        ], fluid=True)

    def register_callbacks(self):
        """
        Register the necessary callbacks for handling modals and other interactions.
        """
        register_callbacks(self.app, self.linter_data)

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