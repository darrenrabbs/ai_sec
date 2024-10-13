import logging

import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import dash_table, dcc, html
from dash.dash_table.Format import Format

logger = logging.getLogger()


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
        className="sidebar",  # Style with custom.css
    )


# Content layout
def create_content_layout():
    """Create the content area where data will be displayed."""
    return html.Div(id="page-content", className="content")


# Updated example layout with Bootstrap grid system
def create_app_layout(linter_data):
    return dbc.Container([
        dbc.Row([
            dbc.Col(create_sidebar(linter_data), width=2),  # Sidebar taking up 2 columns
            dbc.Col(create_content_layout(), width=10),  # Content taking up 10 columns
        ])
    ], fluid=True)


# Home page rendering (Summary page)
def render_home_page(linter_data):
    """Render a summary page with a pie chart of total issues from all linters."""
    df = pd.DataFrame(linter_data)
    issue_counts = df.groupby('Linter').size().reset_index(name='Count')

    # Create pie chart for issue distribution
    fig = px.pie(
        issue_counts,
        names='Linter',
        values='Count',
        title="Total Issues by Linter",
        hole=0.3  # Donut style
    )

    return html.Div([
        dcc.Graph(id='pie-chart', figure=fig),
        html.H2("Click on a section to view detailed issues.", className="summary-text")
    ])


# Linter-specific page rendering
def render_linter_page(linter_name, linter_data):
    """Render the page for a specific linter with concise table and modal for details."""
    
    # Convert linter_name to lowercase for case-insensitive comparison
    linter_name_lower = linter_name.lower()
    
    # Log the linter name and the available linters for debugging
    available_linters = [entry['Linter'].lower() for entry in linter_data]
    logger.debug(f"Requested linter: {linter_name_lower}, Available linters: {available_linters}")
    
    # Filter linter data based on the selected linter name (case-insensitive)
    filtered_data = [d for d in linter_data if d['Linter'].lower() == linter_name_lower]
    logger.debug(f"Filtered data for {linter_name_lower}: {filtered_data}")
    
    # Create DataFrame from the filtered linter data
    df = pd.DataFrame(filtered_data)

    # Log the DataFrame to ensure it has content
    if df.empty:
        logger.warning(f"No data found for {linter_name_lower}.")
        return html.P(f"No data for {linter_name_lower}.")
    else:
        logger.info(f"DataFrame for {linter_name_lower} created with {len(df)} rows.")
        logger.debug(f"DataFrame contents:\n{df.head()}")

    # Fill NaN/None values to avoid rendering issues
    df = df.fillna('')

    # Convert the 'Links' column to a string or markdown
    if 'Links' in df.columns:
        df['Links'] = df['Links'].apply(lambda links: ', '.join(links) if isinstance(links, list) else str(links))

    # Sort by Severity in descending order and log the sorted DataFrame
    severity_order = {'CRITICAL': 5, 'HIGH': 4, 'MEDIUM': 3, 'LOW': 1}
    df['SeveritySort'] = df['Severity'].map(severity_order)
    df = df.sort_values(by='SeveritySort', ascending=False).drop(columns=['SeveritySort'])

    logger.debug(f"Sorted DataFrame for {linter_name_lower}:\n{df.head()}")

    # Define the columns without "View"
    columns = [
        {"name": "File", "id": "File"},
        {"name": "Line", "id": "Line", "type": "numeric", "format": Format(group=False)},
        {"name": "Severity", "id": "Severity"},
        {"name": "Description", "id": "Description"},
        {"name": "Links", "id": "Links"},
    ]

    # Table component without the View column and radio buttons
    table = dash_table.DataTable(
        id='linting-table',
        columns=columns,
        data=df.to_dict('records'),
        filter_action="native",
        sort_action="native",
        style_cell={
            'whiteSpace': 'normal',
            'height': 'auto',
            'textAlign': 'left',
            'padding': '12px',
            'maxWidth': '220px',
            'overflow': 'hidden',
            'textOverflow': 'ellipsis',
        }
    )

    # Pie chart for issue severity distribution
    fig = px.pie(df, names='Severity', title=f'{linter_name_lower.capitalize()} Severity Distribution')

    # Modal for showing detailed description and guidelines
    modal = dbc.Modal(
        [
            dbc.ModalHeader("Details"),
            dbc.ModalBody(id="modal-body"),
            dbc.ModalFooter(
                dbc.Button("Close", id="close-modal", className="ml-auto", n_clicks=0)
            ),
        ],
        id="context-modal",
        size="lg",
        is_open=False,
    )

    # Log the successful rendering of the page
    logger.info(f"Rendering page for {linter_name_lower} with {len(df)} issues.")

    return html.Div([
        html.H1(f"{linter_name_lower.capitalize()} Linting Results", className="linter-header"),
        table,
        dcc.Graph(figure=fig),
        modal
    ])

