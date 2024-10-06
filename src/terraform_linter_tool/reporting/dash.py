import json
import logging

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import Input, Output, dash_table, dcc, html

# Import processor classes
from terraform_linter_tool.processor.checkov_processor import CheckovProcessor
from terraform_linter_tool.processor.tflint_processor import TFLintProcessor
from terraform_linter_tool.processor.tfsec_processor import TFSecProcessor

# Logging setup
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

from terraform_linter_tool.reporting.base import BaseDashboard

# Sidebar and content styles
SIDEBAR_STYLE = {"position": "fixed", "top": 0, "left": 0, "bottom": 0, "width": "16rem", "padding": "2rem 1rem", "background-color": "#f8f9fa"}
CONTENT_STYLE = {"margin-left": "18rem", "margin-right": "2rem", "padding": "2rem 1rem"}

class DashDashboard(BaseDashboard):
    def __init__(self, report_path, base_directory):
        super().__init__(report_path)
        self.app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True)
        self.linter_data = []
        self.summary = None
        self.base_directory = base_directory
        self.config_data = self.load_report()  # Load configuration and report

    def load_report(self):
        """Load the linting report dynamically from the report path."""
        with open(self.report_path, 'r') as file:
            return json.load(file)

    def preprocess_data(self):
        """Preprocess report data to dynamically fill the table."""
        report = self.config_data
        self.summary = report.get('summary', {})
        self.linter_data = []

        logger.debug(f"Preprocessing data for report: {report}")
        # Iterate over the enabled linters and process their results
        for linter_name, linter_results in report.get('linters', {}).items():
            if linter_name == 'tflint':
                processor = TFLintProcessor()
            elif linter_name == 'tfsec':
                processor = TFSecProcessor()
            elif linter_name == 'checkov':
                processor = CheckovProcessor()
            else:
                logger.warning(f"Unknown linter: {linter_name}")
                continue

            # Process the linter data and append it to the overall linter_data list
            linter_data = processor.process_data(linter_results)
            self.linter_data.extend(linter_data)

        logger.debug(f"Processed linter data: {self.linter_data}")

    def create_sidebar(self):
        """Create a sidebar for navigating between linters."""
        enabled_linters = list(set([entry['Linter'] for entry in self.linter_data]))  # Dynamic linters from processed data
        links = [dbc.NavLink(linter, href=f"/{linter.lower()}", active="exact") for linter in enabled_linters]

        return html.Div([
            html.H2("Linters", className="display-4"),
            html.Hr(),
            dbc.Nav(links, vertical=True, pills=True),
        ], style=SIDEBAR_STYLE)

    def render_home_page(self):
        """Render a summary page with a pie chart of total issues from all linters."""
        df = pd.DataFrame(self.linter_data)
        if df.empty:
            return html.P("No data available.")

        # Group by linter and count the number of issues
        issue_counts = df.groupby('Linter').size().reset_index(name='Count')

        # Pie chart for total issues
        fig = px.pie(issue_counts, names='Linter', values='Count', title="Total Issues by Linter", hole=0.3)

        return html.Div([
            dcc.Graph(id='pie-chart', figure=fig),
            html.H2("Click on a section to view detailed issues.", style={'text-align': 'center', 'margin-top': '20px'})
        ])

    def render_linter_page(self, linter_name):
        """Render the page for a specific linter."""
        df = pd.DataFrame([d for d in self.linter_data if d['Linter'] == linter_name])

        if df.empty:
            return html.P(f"No data for {linter_name}.")

        # Sorting by severity
        severity_order = {'CRITICAL': 5, 'HIGH': 4, 'MEDIUM': 3, 'WARNING': 2, 'LOW': 1}
        df['SeveritySort'] = df['Severity'].map(severity_order)
        df = df.sort_values(by='SeveritySort', ascending=False).drop(columns=['SeveritySort'])

        # Load color scheme from config
        color_scheme = self.config_data.get('color_scheme', {
            'CRITICAL': '#FF6F61', 'HIGH': '#FFA07A', 'MEDIUM': '#FFD700', 'LOW': '#90EE90', 'INFO': '#B0C4DE'
        })

        # Pie chart for severity
        fig = px.pie(df, names='Severity', title=f'{linter_name} Severity Distribution',
                    color='Severity', color_discrete_map=color_scheme)

        # DataTable rendering
        table = dash_table.DataTable(
            id='linting-table',
            columns=[
                {"name": "File", "id": "File"},
                {"name": "Line", "id": "Line"},
                {"name": "Description", "id": "Description"},
                {"name": "Severity", "id": "Severity"},
                {"name": "Links", "id": "Links", "presentation": "markdown"}  # Render links using markdown
            ],
            data=df.to_dict('records'),
            style_table={'overflowX': 'auto'},
            style_cell={'whiteSpace': 'normal', 'height': 'auto', 'textAlign': 'left'},
        )

        return html.Div([
            html.H1(f"{linter_name} Linting Results", style={'text-align': 'center'}),
            table,
            dcc.Graph(figure=fig),
        ])

    def run(self):
        """Define the layout and run the Dash application."""
        self.preprocess_data()

        self.app.layout = html.Div([
            dcc.Location(id="url"),
            self.create_sidebar(),
            html.Div(id="page-content", style=CONTENT_STYLE),
        ])

        # Callback to dynamically render the page based on the selected linter
        @self.app.callback(
            Output('page-content', 'children'),
            Input('url', 'pathname')
        )
        def display_page(pathname):
            if pathname == "/":
                return self.render_home_page()
            elif pathname == "/tflint":
                return self.render_linter_page('TFLint')
            elif pathname == "/tfsec":
                return self.render_linter_page('TFSec')
            elif pathname == "/checkov":
                return self.render_linter_page('Checkov')
            else:
                return html.Div("404: Not found", className="text-danger")

        # Run the Dash server
        self.app.run_server(debug=True)