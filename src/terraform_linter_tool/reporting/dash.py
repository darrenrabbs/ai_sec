import json
import os
import textwrap

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import Input, Output, dash_table, dcc, html

from terraform_linter_tool.models.tflint_model import TFLintIssue
from terraform_linter_tool.models.tfsec_model import TFSecResult
from terraform_linter_tool.reporting.base import BaseDashboard

# Sidebar styles
SIDEBAR_STYLE = {
    "position": "fixed",
    "top": 0,
    "left": 0,
    "bottom": 0,
    "width": "16rem",
    "padding": "2rem 1rem",
    "background-color": "#f8f9fa",
}

# Content styles
CONTENT_STYLE = {
    "margin-left": "18rem",
    "margin-right": "2rem",
    "padding": "2rem 1rem",
}


class DashDashboard(BaseDashboard):
    def __init__(self, report_path, base_directory):
        super().__init__(report_path)
        self.app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True)
        self.linter_data = []
        self.summary = None
        self.issue_details = {}
        self.base_directory = base_directory
        self.config_data = self.load_report()

    def load_report(self):
        """Load the linting report dynamically from the report path."""
        with open(self.report_path, 'r') as file:
            report = json.load(file)
        return report

    def adjust_paths(self, filename):
        """Adjust file paths to be relative to the base directory."""
        abs_path = os.path.abspath(filename)
        return os.path.relpath(abs_path, self.base_directory)

    def preprocess_data(self):
        """Preprocess report data to dynamically fill the table."""
        report = self.load_report()
        self.summary = report.get('summary', {})
        self.linter_data = []

        # Iterate over the linters and issues
        for linter_name, linter_results in report.get('linters', {}).items():
            if linter_name == 'tflint':
                for issue in linter_results.get('issues', []):
                    tflint_issue = TFLintIssue.parse_obj(issue)
                    self.linter_data.append({
                        'Linter': 'TFLint',
                        'File': tflint_issue.get_file_path(),
                        'Line': tflint_issue.range.start['line'],
                        'Description': tflint_issue.message,
                        'Severity': tflint_issue.rule.severity.upper(),
                        'Links': [tflint_issue.rule.link] if tflint_issue.rule.link else []
                    })
            elif linter_name == 'tfsec':
                for result in linter_results.get('results', []):
                    tfsec_result = TFSecResult.parse_obj(result)
                    self.linter_data.append({
                        'Linter': 'TFSec',
                        'File': tfsec_result.get_file_path(self.base_directory),
                        'Line': tfsec_result.location.start_line,
                        'Description': tfsec_result.rule_description,
                        'Severity': tfsec_result.severity.upper(),
                        'Links': tfsec_result.links
                    })

    def create_sidebar(self):
        """Create a sidebar for navigating between linters."""
        return html.Div(
            [
                html.H2("Linters", className="display-4"),
                html.Hr(),
                dbc.Nav(
                    [
                        dbc.NavLink("TFLint", href="/tflint", active="exact"),
                        dbc.NavLink("TFSec", href="/tfsec", active="exact"),
                    ],
                    vertical=True,
                    pills=True,
                ),
            ],
            style=SIDEBAR_STYLE,
        )

    def run(self):
        """Define the layout and run the Dash application."""
        self.preprocess_data()

        # Create a DataFrame from the linter data for dynamic display
        df = pd.DataFrame(self.linter_data)

        # Define app layout
        self.app.layout = html.Div([
            dcc.Location(id="url"),
            self.create_sidebar(),
            html.Div(id="page-content", style=CONTENT_STYLE),
        ])

        # Callback to filter data based on the selected linter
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
            else:
                return html.Div("404: Not found", className="text-danger")

        # Run the Dash server
        self.app.run_server(debug=True)

    def render_home_page(self):
        """Render a summary page with a pie chart of total issues from both linters."""
        df = pd.DataFrame(self.linter_data)

        # Group data by linter and count the number of issues
        issue_counts = df.groupby('Linter').size().reset_index(name='Count')

        # Create a pie chart or bar chart for issue distribution
        fig = px.pie(
            issue_counts,
            names='Linter',
            values='Count',
            title="Total Issues by Linter",
            hole=0.3  # Add a donut shape to help improve readability
        )

        # Add clickable links to each part of the chart
        fig.update_traces(
            hoverinfo='label+percent',
            textinfo='label+percent',  # Only show label and percent
            textposition='inside',  # Ensure the text is inside the pie slices
            insidetextorientation='radial',  # Adjust text orientation for better readability
            customdata=issue_counts['Linter'],
        )

        return html.Div([
            dcc.Graph(id='pie-chart', figure=fig),
            html.H2("Click on a section to view detailed issues.", style={'text-align': 'center', 'margin-top': '20px'})
        ])

    def render_linter_page(self, linter_name):
        """Render the page for a specific linter."""
        df = pd.DataFrame([d for d in self.linter_data if d['Linter'] == linter_name])

        if df.empty:
            return html.P(f"No data for {linter_name}.")

        # Sort by Severity in descending order
        severity_order = {'CRITICAL': 5, 'HIGH': 4, 'MEDIUM': 3, 'WARNING': 2, 'LOW': 1}
        df['SeveritySort'] = df['Severity'].map(severity_order)
        df = df.sort_values(by='SeveritySort', ascending=False).drop(columns=['SeveritySort'])

        # Add clickable links using markdown
        if 'Links' in df.columns:
            df['Links'] = df['Links'].apply(
                lambda links: ', '.join([f'[{link}]({link})' for link in links])
            )

        # Style updates for hover-over, truncation, and wider columns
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
            filter_action="native",  # Enable column filtering
            sort_action="native",  # Enable column sorting
            style_cell={
                'whiteSpace': 'normal',  # Allow text to wrap in all cells
                'height': 'auto',  # Auto height adjustment
                'textAlign': 'left'  # Align text to left
            },
            style_cell_conditional=[
                {'if': {'column_id': 'Severity'}, 'textAlign': 'center'},
                {'if': {'column_id': 'Description'}, 'textAlign': 'left', 'width': '40%'},  # Wider description column
                {'if': {'column_id': 'Links'}, 'textAlign': 'left', 'width': '25%'}  # Wider links column
            ],
            style_data_conditional=[
                {'if': {'filter_query': '{Severity} = "CRITICAL"'}, 'backgroundColor': '#FF6F61', 'color': 'white'},  # Light Coral for CRITICAL
                {'if': {'filter_query': '{Severity} = "HIGH"'}, 'backgroundColor': '#FFA07A', 'color': 'white'},  # Light Salmon for HIGH
                {'if': {'filter_query': '{Severity} = "MEDIUM"'}, 'backgroundColor': '#FFD700', 'color': 'black'},  # Light Yellow for MEDIUM
                {'if': {'filter_query': '{Severity} = "WARNING"'}, 'backgroundColor': '#EEE8AA', 'color': 'black'},  # Pale Goldenrod for WARNING
                {'if': {'filter_query': '{Severity} = "LOW"'}, 'backgroundColor': '#90EE90', 'color': 'black'},  # Light Green for LOW
            ],
            style_table={
                'overflowX': 'auto',  # Allow table scrolling if needed
                'minWidth': '100%',  # Ensure table takes up full width
            },
            tooltip_data=[
                {
                    column: {'value': str(value), 'type': 'markdown'} if column == 'Links' or column == 'Description' and len(str(value)) > 100 else None
                    for column, value in row.items()
                } for row in df.to_dict('records')
            ],
            tooltip_duration=None,
            style_data={
                'overflow': 'hidden',
                'textOverflow': 'ellipsis',
                'maxWidth': 0
            },
        )

        # Pie chart for issue severity distribution
        fig = px.pie(df, names='Severity', title=f'{linter_name} Severity Distribution', color='Severity',
                    color_discrete_map={
                        'CRITICAL': '#FF6F61',  # Light Coral
                        'HIGH': '#FFA07A',  # Light Salmon
                        'MEDIUM': '#FFD700',  # Light Yellow
                        'WARNING': '#EEE8AA',  # Pale Goldenrod
                        'LOW': '#90EE90',  # Light Green
                    })

        return html.Div([
            html.H1(f"{linter_name} Linting Results", style={
                'font-size': '1.75em',
                'font-weight': '600',
                'color': '#212529',
                'text-align': 'center',
                'margin-top': '20px',
                'margin-bottom': '15px',
                'border-bottom': '2px solid #6c757d',
                'padding-bottom': '10px',
                'font-family': '"Helvetica Neue", Helvetica, Arial, sans-serif'
            }),
            table,
            dcc.Graph(figure=fig),
        ])

if __name__ == '__main__':
    dashboard = DashDashboard(report_path="path/to/report.json", base_directory="path/to/base/directory")
    dashboard.run()