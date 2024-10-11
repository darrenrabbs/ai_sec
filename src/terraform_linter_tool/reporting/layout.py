import dash_bootstrap_components as dbc
from dash import html

from terraform_linter_tool.reporting.styles import CONTENT_STYLE, SIDEBAR_STYLE


def create_sidebar(linter_data):
    """Create a sidebar for navigating between linters."""
    enabled_linters = list(set([entry['Linter'] for entry in linter_data]))
    links = [dbc.NavLink(linter, href=f"/{linter.lower()}", active="exact") for linter in enabled_linters]
    
    return html.Div(
        [
            html.H2("Linters", className="display-4"),
            html.Hr(),
            dbc.Nav(links, vertical=True, pills=True),
        ],
        style=SIDEBAR_STYLE,  # Style imported directly from module
    )


def create_content_layout():
    """Create the content area where data will be displayed."""
    return html.Div(id="page-content", style=CONTENT_STYLE)