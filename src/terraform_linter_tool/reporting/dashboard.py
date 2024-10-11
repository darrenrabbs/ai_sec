import json
import logging

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html

from terraform_linter_tool.reporting.callbacks import register_callbacks
from terraform_linter_tool.reporting.data_loader import \
    load_report  # Import the data loader
from terraform_linter_tool.reporting.layout import (create_content_layout,
                                                    create_sidebar)

logger = logging.getLogger()


class DashDashboard:
    def __init__(self, report_path, base_directory):
        self.app = dash.Dash(
            __name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True
        )
        self.base_directory = base_directory
        self.report_path = report_path
        self.linter_data = load_report(self.report_path)  # Load the report using data_loader

    def should_run(self):
        """Check if the dashboard should run (i.e., only if there are linting issues)."""
        return bool(self.linter_data)

    def run(self):
        if not self.should_run():
            logger.info("No issues to display. Exiting dashboard.")
            return

        # Build layout using imported layout functions
        self.app.layout = html.Div([
            dcc.Location(id="url"),
            create_sidebar(self.linter_data),  # Sidebar creation
            create_content_layout(),  # Content layout
        ])

        # Register callbacks from a separate module
        register_callbacks(self.app, self.linter_data)

        # Run the Dash server
        self.app.run_server(debug=True)