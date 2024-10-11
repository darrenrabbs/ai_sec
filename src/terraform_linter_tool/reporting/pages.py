import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import dash_table, dcc, html
from dash.dash_table.Format import Format  # Add the correct import for Format

from terraform_linter_tool.reporting.styles import (BUTTON_STYLE, HEADER_STYLE,
                                                    TABLE_STYLE,
                                                    TABLE_STYLE_CELL,
                                                    TABLE_STYLE_CONDITIONAL)


def render_home_page(linter_data):
    """Render a summary page with a pie chart of total issues from all linters."""
    df = pd.DataFrame(linter_data)

    # Group data by linter and count the number of issues
    issue_counts = df.groupby('Linter').size().reset_index(name='Count')

    # Create a pie chart for issue distribution
    fig = px.pie(
        issue_counts,
        names='Linter',
        values='Count',
        title="Total Issues by Linter",
        hole=0.3  # Donut style
    )

    return html.Div([
        dcc.Graph(id='pie-chart', figure=fig),
        html.H2("Click on a section to view detailed issues.", style={'textAlign': 'center', 'marginTop': '20px'})
    ])


def render_linter_page(linter_name, linter_data):
    """Render the page for a specific linter with concise table and modal for details."""
    df = pd.DataFrame([d for d in linter_data if d['Linter'] == linter_name])

    if df.empty:
        return html.P(f"No data for {linter_name}.")

    # Fill NaN/None values to avoid rendering issues
    df = df.fillna('')

    # Convert the 'Links' column to a string or markdown
    if 'Links' in df.columns:
        df['Links'] = df['Links'].apply(lambda links: ', '.join(links) if isinstance(links, list) else str(links))

    # Sort by Severity in descending order
    severity_order = {'CRITICAL': 5, 'HIGH': 4, 'MEDIUM': 3, 'LOW': 1}
    df['SeveritySort'] = df['Severity'].map(severity_order)
    df = df.sort_values(by='SeveritySort', ascending=False).drop(columns=['SeveritySort'])

    # Add a "View" button for each row
    df['View'] = ['View'] * len(df)

    # Define the columns, including Description and Links
    columns = [
        {"name": "File", "id": "File"},
        {"name": "Line", "id": "Line", "type": "numeric", "format": Format(group=False)},
        {"name": "Severity", "id": "Severity"},
        {"name": "Description", "id": "Description"},  # Show Description
        {"name": "Links", "id": "Links"},  # Ensure Links are formatted as strings
        {"name": "View", "id": "View"},  # Add the button
    ]

    # Style cell conditional to specify column widths
    style_cell_conditional = [
        {'if': {'column_id': 'File'}, 'width': '30%'},
        {'if': {'column_id': 'Line'}, 'width': '10%'},  # Define width for the 'Line' column here
        {'if': {'column_id': 'Severity'}, 'width': '10%'},
        {'if': {'column_id': 'Description'}, 'width': '30%'},  # Updated to Description
        {'if': {'column_id': 'Links'}, 'width': '30%'},  # Ensure proper width for links
        {'if': {'column_id': 'View'}, 'width': '10%'},
    ]

    # Table styling (using imported styles)
    table = dash_table.DataTable(
        id='linting-table',
        columns=columns,
        data=df.to_dict('records'),
        filter_action="native",
        sort_action="native",
        style_cell=TABLE_STYLE_CELL,
        style_table=TABLE_STYLE,
        style_data_conditional=TABLE_STYLE_CONDITIONAL,  # Use conditional styling
        style_cell_conditional=style_cell_conditional,  # Specify column widths here
        row_selectable=None,  # Remove the first circle column
    )

    # Pie chart for issue severity distribution
    fig = px.pie(df, names='Severity', title=f'{linter_name} Severity Distribution')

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

    return html.Div([
        html.H1(f"{linter_name} Linting Results", style=HEADER_STYLE),
        table,
        dcc.Graph(figure=fig),
        modal  # Include the modal in the layout
    ])