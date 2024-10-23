import logging

import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import dash_table, dcc, html
from dash.dash_table.Format import Format

logger = logging.getLogger()


def get_columns():
    """Return the column definitions for the DataTable."""
    return [
        {"name": "File", "id": "File"},
        {"name": "Line", "id": "Line", "type": "numeric", "format": Format(group=False)},
        {"name": "Severity", "id": "Severity"},
        {"name": "Description", "id": "Description"},
        {"name": "Links", "id": "Links"},
    ]


def create_header():
    return dbc.Navbar(
        dbc.Container(
            [
                dbc.Row(
                    [
                        dbc.Col(
                            dbc.NavbarBrand(
                                "InfraLint Dashboard",
                                className="navbar-title navbar-brand",  # Adding class for specific styling
                                style={
                                    "fontWeight": "bold",
                                    "fontSize": "34px",  # Increased font size
                                    "color": "#FFFFFF",
                                    "letterSpacing": "1px",  # Add letter spacing for modern look
                                    "padding": "5px 20px",  # Padding for spacing
                                },
                            ),
                        ),
                    ],
                    align="center",
                    className="g-0",
                ),
            ],
            fluid=True,
            className="navbar-container",  # Applying the container class for background and shadow styling
        ),
        color="primary",
        dark=True,
        style={
            "width": "100%",
            "background": "linear-gradient(90deg, #4A90E2, #1464F6)",  # Gradient background
            "padding": "15px 0",  # Extra padding for height
            "boxShadow": "0px 4px 10px rgba(0, 0, 0, 0.2)",  # Slightly larger shadow for emphasis
        },
        sticky="top",
    )


def create_footer():
    return html.Footer(
        html.Div(
            [
                html.Span("darrenrabbitt.com | All rights reserved | v1.2.5", className="footer-text")
            ],
            className="footer-container"
        ),
        style={
            "marginTop": "40px",
            "padding": "10px 0",
            "backgroundColor": "#f8f9fa",
            "textAlign": "center",
            "color": "#333",
            "fontSize": "14px"
        }
    )


def create_sidebar(linter_data, current_path):
    enabled_linters = list(set([entry['Linter'] for entry in linter_data]))

    links = [
        dbc.NavLink(
            linter,
            href=f"/{linter.lower()}",
            active="exact" if f"/{linter.lower()}" == current_path else "",
            style={
                "fontSize": "16px",
                "padding": "12px 20px",
                "borderRadius": "6px",
                "textAlign": "center",
                "color": "#ffffff" if f"/{linter.lower()}" == current_path else "#b0bec5",
                "backgroundColor": "#0056b3" if f"/{linter.lower()}" == current_path else "transparent",
            },
        )
        for linter in enabled_linters
    ]

    return html.Div(
        [
            html.Div(
                [
                    html.Img(src="/assets/logo.webp", className="logo", style={
                        "width": "50%",  # Adjust width for better fit
                        "height": "auto",
                        "margin": "20px auto 10px auto",  # Add more space above and below the logo
                        "paddingBottom": "10px",
                    }),
                    html.H2("InfraLint", className="sidebar-title", style={
                        "fontSize": "22px",
                        "fontWeight": "bold",
                        "color": "#00bfa5",
                        "marginTop": "0",  # Align title closer to the logo
                        "marginBottom": "20px",
                        "textAlign": "center"
                    })
                ],
                style={
                    "display": "flex",
                    "flexDirection": "column",
                    "alignItems": "center",
                    "backgroundColor": "#1E2A38",
                    "padding": "15px 0",
                    "borderRadius": "8px",
                    "boxShadow": "0 2px 6px rgba(0, 0, 0, 0.1)"
                }
            ),
            html.Div(
                dbc.NavLink(
                    html.Img(src="/assets/home-solid.svg", style={"width": "30px", "height": "auto"}), 
                    href="/",
                    active="exact" if current_path == "/" else "",
                    className="home-link",
                    style={"textAlign": "center", "marginBottom": "20px"}
                )
            ),
            html.Hr(style={"border": "1px solid #E0E0E0", "width": "80%", "margin": "auto"}),
            dbc.Nav(links, vertical=True, pills=True, style={
                "paddingTop": "10px",
                "paddingLeft": "10px",
                "paddingRight": "10px",
                "textAlign": "center"
            }),
        ],
        className="sidebar",
        id="sidebar-wrapper",
        style={
            "backgroundColor": "#2E3C4A",
            "padding": "15px",
            "width": "220px",
            "height": "100vh",
            "boxShadow": "2px 0 8px rgba(0, 0, 0, 0.1)",
        }
    )

# Content layout
def create_content_layout():
    """Create the content area where data will be displayed."""
    return html.Div(id="page-content", className="content")


def create_app_layout(linter_data, current_path):
    """
    Create the full layout of the app, including the header, content area, and footer.
    Sidebar is removed or hidden dynamically based on the current_path.
    """
    is_home = current_path == "/"
    
    return dbc.Container([
        create_header(),
        dbc.Row([
            dbc.Col(
                create_sidebar(linter_data, current_path) if is_home else None,  
                xs=12, sm=12, md=2, lg=2, className="sidebar-wrapper", style={"minHeight": "100vh"} if is_home else {},
            ),
            dbc.Col(
                html.Div([
                    create_content_layout(),
                    create_footer()
                ], style={"display": "flex", "flexDirection": "column", "minHeight": "100vh", "width": "100%"}),
                xs=12, sm=12, md=10, lg=12, className="content-wrapper"
            ),
        ], className="g-0"),
    ], fluid=True)


def render_home_page(linter_data):
    df = pd.DataFrame(linter_data)
    issue_counts = df.groupby('Linter').size().reset_index(name='Count')

    fig = px.pie(
        issue_counts,
        names='Linter',
        values='Count',
        title="Linter Breakdown",
        hole=0.3,
        color_discrete_sequence=["#1f77b4", "#2ca02c", "#ff7f0e"]
    )

    fig.update_layout(
        title_x=0.5,
        title_font=dict(size=22, family="Open Sans, sans-serif", color="rgb(42, 63, 95)"),
        margin=dict(t=50),
        legend=dict(
            orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5
        ),
    )

    return html.Div([
        html.Div(
            dcc.Graph(id='pie-chart', figure=fig, style={"width": "50%", "margin": "0 auto", "height": "auto"}),
            style={
                "display": "flex",
                "alignItems": "center",
                "justifyContent": "center",
                "minHeight": "70vh",
            }
        ),
        html.H2("Select a section of the chart to explore specific issues.", className="summary-text", style={
            "textAlign": "center",
            "fontSize": "18px",
            "color": "#333",
            "marginTop": "20px"
        }),
    ])


def render_linter_page(linter_name, linter_data, report_summary=None):
    """Render the page for a specific linter with concise table and modal for details."""
    
    # Convert linter_name to lowercase for case-insensitive comparison
    linter_name_lower = linter_name.lower()

    # Filter linter data based on the selected linter name (case-insensitive)
    filtered_data = [d for d in linter_data if d['Linter'].lower() == linter_name_lower]

    if len(filtered_data) == 0:
        return html.P(f"No data for {linter_name_lower}.")

    # Create DataFrame from the filtered linter data
    df = pd.DataFrame(filtered_data)

    # Handle Checkov-specific logic for passed/unknown entries
    issue_summary = None
    if linter_name_lower == 'checkov':
        # Total issues
        total_issues = len(df)
        
        # Calculate passed and unknown issues
        passed_issues = df[df['Context'] == 'PASSED'].shape[0]
        unknown_issues = df[df['Severity'] == 'UNKNOWN'].shape[0]

        # Calculate pass percentage
        pass_percentage = (passed_issues / total_issues) * 100 if total_issues > 0 else 0

        # Display the summary for Checkov
        issue_summary = html.Div([
            # Total Issues Card
            dbc.Card(
                dbc.CardBody([
                    html.H4("Total Issues", className="card-title", style={"fontWeight": "bold", "textAlign": "center"}),
                    html.H2(f"{total_issues}", style={"fontSize": "36px", "textAlign": "center", "color": "#343a40"}),
                ]), className="shadow-sm mb-4", style={"borderRadius": "15px", "padding": "20px"}
            ),
            
            # Passed Issues Card with Icon
            dbc.Card(
                dbc.CardBody([
                    html.Div([
                        html.I(className="bi bi-check-circle-fill", style={"color": "#2ECC40", "fontSize": "24px"}),  # Check icon
                        html.H4("Passed", className="card-title", style={"fontWeight": "bold", "textAlign": "center", "marginLeft": "10px"})
                    ], style={"display": "flex", "alignItems": "center", "justifyContent": "center"}),
                    html.H2(f"{passed_issues}", style={"fontSize": "36px", "textAlign": "center", "color": "#2ECC40"}),
                ]), className="shadow-sm mb-4", style={"borderRadius": "15px", "padding": "20px"}
            ),
            
            # Unknown Issues Card with Icon
            dbc.Card(
                dbc.CardBody([
                    html.Div([
                        html.I(className="bi bi-exclamation-circle-fill", style={"color": "#FF851B", "fontSize": "24px"}),  # Warning icon
                        html.H4("Unknown", className="card-title", style={"fontWeight": "bold", "textAlign": "center", "marginLeft": "10px"})
                    ], style={"display": "flex", "alignItems": "center", "justifyContent": "center"}),
                    html.H2(f"{unknown_issues}", style={"fontSize": "36px", "textAlign": "center", "color": "#FF851B"}),
                ]), className="shadow-sm mb-4", style={"borderRadius": "15px", "padding": "20px"}
            ),
            
            # Pass Percentage Card with Progress Bar
            dbc.Card(
                dbc.CardBody([
                    html.H4("Pass Percentage", className="card-title", style={"fontWeight": "bold", "textAlign": "center"}),
                    dbc.Progress(value=pass_percentage, color="info", className="mb-3", style={"height": "20px"}),
                    html.H5(f"{pass_percentage:.2f}% ({passed_issues}/{total_issues})", style={"fontSize": "20px", "textAlign": "center", "color": "#0074D9"}),
                ]), className="shadow-sm mb-4", style={"borderRadius": "15px", "padding": "20px"}
            )
        ], style={
            "display": "grid", "gridTemplateColumns": "repeat(2, 1fr)", "gap": "20px",  # Use grid to arrange cards in two columns
            "alignItems": "center", "justifyContent": "center"
        })

        # Filter the DataFrame to show only unknown severity issues
        df = df[df['Context'] != 'PASSED']

    # Fill NaN/None values to avoid rendering issues
    df = df.fillna('')

    # Convert the 'Links' column to a string
    if 'Links' in df.columns:
        df['Links'] = df['Links'].apply(lambda links: ', '.join(links) if isinstance(links, list) else str(links))

    # Sort by Severity in descending order
    severity_order = {'CRITICAL': 5, 'HIGH': 4, 'MEDIUM': 3, 'LOW': 1}
    df['SeveritySort'] = df['Severity'].map(severity_order)
    df = df.sort_values(by='SeveritySort', ascending=False).drop(columns=['SeveritySort'])

    # Define the columns
    columns = [
        {"name": "File", "id": "File"},
        {"name": "Line", "id": "Line", "type": "numeric", "format": Format(group=False)},
        {"name": "Severity", "id": "Severity"},
        {"name": "Description", "id": "Description"},
        {"name": "Links", "id": "Links"},
    ]

    table = dash_table.DataTable(
        id='linting-table',
        columns=columns,
        data=df.to_dict('records'),
        filter_action="native",
        sort_action="native",
        style_table={
            'overflowX': 'auto',  # Horizontal scrolling for narrow screens
            'minWidth': '100%'  # Ensure full-width for mobile
        },
        style_cell={
            'whiteSpace': 'normal',
            'height': 'auto',
            'textAlign': 'left',
            'padding': '12px',
            'minWidth': '70px',  # Default minimum width for all columns
            'maxWidth': '250px',  # Default max width for smaller columns
            'overflow': 'hidden',
            'textOverflow': 'ellipsis',  # Truncate overflowing text with ellipsis
        },
        style_data_conditional=[
            {
                'if': {'column_id': 'Line'},
                'width': '45px',  # Narrower width for Line on all devices
                'textAlign': 'center',
            },
            {
                'if': {'column_id': 'File'},
                'minWidth': '250px',  # Set equal width for File
                'maxWidth': '350px',  # Adjust width for better balance
            },
            {
                'if': {'column_id': 'Severity'},
                'width': '80px',  # Reduce width for Severity column
                'textAlign': 'center',
            },
            {
                'if': {'column_id': 'Description'},
                'minWidth': '250px',  # Set equal width for Description
                'maxWidth': '350px',  # Adjust width for better balance
                'wordWrap': 'break-word',  # Ensure descriptions wrap to fit
            },
            {
                'if': {'column_id': 'Links'},
                'minWidth': '250px',  # Set equal width for Links
                'maxWidth': '350px',  # Adjust width for better balance
                'whiteSpace': 'normal',  # Allow wrapping for links
                'wordWrap': 'break-word',  # Handle long URLs or texts
            },
            {
                'if': {'filter_query': '{Severity} = "CRITICAL"'},
                'backgroundColor': '#FF4136',  # Red for CRITICAL
                'color': 'white',
            },
            {
                'if': {'filter_query': '{Severity} = "HIGH"'},
                'backgroundColor': '#FF851B',  # Orange for HIGH
                'color': 'white',
            },
            {
                'if': {'filter_query': '{Severity} = "MEDIUM"'},
                'backgroundColor': '#FFDC00',  # Yellow for MEDIUM
                'color': 'black',
            },
            {
                'if': {'filter_query': '{Severity} = "LOW"'},
                'backgroundColor': '#01FF70',  # Green for LOW
                'color': 'black',
            },
            {
                'if': {'filter_query': '{Context} = "PASSED"'},
                'backgroundColor': '#2ECC40',  # Green for PASSED
                'color': 'white',
            },
        ],
        style_header={
            'backgroundColor': 'rgb(230, 230, 230)',
            'fontWeight': 'bold',
            'textAlign': 'center',
        },
        style_data={
            'whiteSpace': 'normal',
            'height': 'auto',
            'wordWrap': 'break-word',  # Ensure text wraps inside the cells
        }
    )

    # Pie chart for issue severity distribution
    fig = px.pie(df, names='Severity', title='Severity Distribution')

    # Style updates for pie chart title
    fig.update_layout(
        title_x=0.5,
        title_font=dict(size=22, family="Open Sans, sans-serif", color="rgb(42, 63, 95)"),
        margin=dict(t=50),
    )
    
    pie_chart_div = html.Div(
        dcc.Graph(figure=fig),
        style={
            "width": "60%",  # Adjust the width to control size
            "margin": "0 auto",  # Center horizontally
            "paddingBottom": "20px"  # Add padding below the pie chart
        }
    )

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

    # Return layout with Pie Chart at the top, followed by the issue summary and then the table
    return html.Div([
        html.H2(f"{linter_name_lower.capitalize()} Linting Results", className="linter-header", 
            style={"textAlign": "center", "marginBottom": "30px"}),
        pie_chart_div,  # Pie chart at the top
        issue_summary if issue_summary else html.Div(),  # Checkov-specific summary or nothing for others
        table,  # Table below the pie chart
        modal,  # Modal for detailed context
        create_footer()  # Footer added at the bottom of the page
    ])