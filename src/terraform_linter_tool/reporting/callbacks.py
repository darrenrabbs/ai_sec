import json
import logging

import dash  # To use dash dependencies such as callback context
from dash import Input, Output, State, html

# Import page rendering functions
from terraform_linter_tool.reporting.pages import (render_home_page,
                                                   render_linter_page)

logger = logging.getLogger()

def register_callbacks(app, linter_data):
    """
    Register all the callbacks for the app.
    """

    @app.callback(
        Output('page-content', 'children'),
        Input('url', 'pathname')
    )
    def display_page(pathname):
        """
        Displays the appropriate page based on the URL path.
        """
        if pathname == "/":
            return render_home_page(linter_data)
        elif pathname == "/tflint":
            return render_linter_page('TFLint', linter_data)
        elif pathname == "/tfsec":
            return render_linter_page('TFSec', linter_data)
        elif pathname == "/checkov":
            return render_linter_page('Checkov', linter_data)
        else:
            return html.Div("404: Not found", className="text-danger")

    # Callback to update URL when pie chart is clicked
    @app.callback(
        Output('url', 'pathname'),
        Input('pie-chart', 'clickData')
    )
    def navigate_on_click(clickData):
        """
        Navigates to the linter-specific page when a pie chart section is clicked.
        """
        if clickData:
            linter_name = clickData['points'][0]['label']
            return f'/{linter_name.lower()}'
        return '/'

    @app.callback(
        Output('context-modal', 'is_open'),
        Output('modal-body', 'children'),
        Input('linting-table', 'active_cell'),
        Input('close-modal', 'n_clicks'),
        State('context-modal', 'is_open'),
        State('url', 'pathname'),
        prevent_initial_call=True
    )
    def toggle_modal(active_cell, n_clicks_close, is_open, pathname):
        """
        Handles opening and closing of the modal when a "View" button is clicked.
        """
        ctx = dash.callback_context

        # Log the active cell for debugging purposes
        if active_cell:
            logger.info(f"Active cell clicked: {active_cell}")

        # Handle modal close button click
        if ctx.triggered and ctx.triggered[0]['prop_id'] == 'close-modal.n_clicks':
            return False, ""  # Close the modal

        # If a "View" button is clicked, extract the row and fetch context data
        if active_cell and not is_open:
            row_index = active_cell['row']  # Get the row index from the active cell

            # Filter the linter data based on the selected linter (pathname)
            selected_linter = None
            linter_name_map = {
                "/tflint": "TFLint",
                "/tfsec": "TFSec",
                "/checkov": "Checkov"
            }
            linter_name = linter_name_map.get(pathname, None)

            if not linter_name:
                return is_open, "Linter data not found for the selected section."

            # Filter data for the selected linter
            linter_data_section = [entry for entry in linter_data if entry['Linter'] == linter_name]

            # Ensure row_index is valid
            if row_index < len(linter_data_section):
                linter_entry = linter_data_section[row_index]

                # Log the selected linter entry
                logger.info(f"Selected linter entry for row {row_index}: {linter_entry}")

                # Extract details for the modal
                description = linter_entry.get('Description', 'No details available.')
                context = linter_entry.get('Context', None)

                # Handle guidelines/links
                guidelines = linter_entry.get('Links', [])
                if guidelines:
                    links = [html.A(link, href=link, target="_blank", style={"word-wrap": "break-word", "color": "#007bff", "text-decoration": "underline"}) for link in guidelines]
                    guideline_message = html.Div(links, style={"word-wrap": "break-word"})
                else:
                    guideline_message = "No additional guidelines available."

                # Add additional context if available
                additional_context = ""
                if context:
                    additional_context = html.Div([
                        html.Hr(),
                        html.H4("Additional Context:", style={"font-weight": "bold", "font-size": "1.2em"}),
                        html.P(context, style={"word-wrap": "break-word", "font-size": "1.0em", "line-height": "1.5"})
                    ])

                # Build modal content with updated font sizes
                modal_content = html.Div([
                    html.H4(description, style={"word-wrap": "break-word", "font-size": "1.4em", "margin-bottom": "0.8em"}),  # Make description larger
                    html.Hr(),
                    html.H4("Guidelines:", style={"font-weight": "bold", "font-size": "1.2em", "margin-bottom": "0.5em"}),  # Keep headers bold and large
                    guideline_message,
                    additional_context  # Append additional context if present
                ], style={"padding": "20px"})

                return True, modal_content

        return is_open, ""