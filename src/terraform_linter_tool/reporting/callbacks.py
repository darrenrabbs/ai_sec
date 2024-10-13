import logging
import os

import dash
from dash import Input, Output, State, html

from terraform_linter_tool.reporting.app_layout import (render_home_page,
                                                        render_linter_page)

logger = logging.getLogger(__name__)


def register_callbacks(app, linter_data):
    """
    Register callbacks to handle modal functionality and dynamic content in the dashboard.
    """

    # Callback for opening/closing modals and displaying details based on table row selection
    @app.callback(
        [
            Output('context-modal', 'is_open'),  # Controls if the modal is open or closed
            Output('modal-description', 'children'),  # The content of the description in the modal
            Output('modal-links', 'children'),  # The list of links shown in the modal
            Output('modal-context', 'children'),  # The additional context (like OpenAI-generated content)
            Output('linting-table', 'active_cell')  # Controls which cell in the table is active
        ],
        [
            Input('linting-table', 'active_cell'),  # Triggered when a cell is clicked in the table
            Input('close-modal', 'n_clicks')  # Triggered when the modal close button is clicked
        ],
        [
            State('linting-table', 'data'),  # Holds the data of the table to find details on the clicked row
            State('context-modal', 'is_open')  # Holds the current open/close state of the modal
        ],
        prevent_initial_call=True  # Ensure this callback does not fire when the page loads
    )
    def toggle_modal(active_cell, n_clicks_close, table_data, is_open):
        """
        Handle modal toggling and content updates based on the table's active cell and the close button.
        """
        try:
            # Log the input state at the start of the callback
            logger.info(f"toggle_modal called with active_cell={active_cell}, n_clicks_close={n_clicks_close}, is_open={is_open}")

            # Context tells us which input triggered the callback
            ctx = dash.callback_context
            logger.debug(f"callback_context: {ctx.triggered}")

            # Handle closing the modal
            if ctx.triggered and ctx.triggered[0]['prop_id'] == 'close-modal.n_clicks':
                logger.info("Modal close triggered.")
                return False, "", "", "", None  # Close the modal and reset contents

            # If a table cell is clicked, the 'active_cell' will have details about the clicked cell
            if active_cell:
                row_index = active_cell['row']  # Get the row that was clicked

                # Ensure the row index is within bounds of the table data
                if row_index < len(table_data):
                    linter_entry = table_data[row_index]  # Get the data for the clicked row
                    logger.debug(f"Linter entry selected: {linter_entry}")

                    # Extract the description, links, and context from the linter entry
                    description = linter_entry.get('Description', 'No details available.')
                    links = linter_entry.get('Links', [])
                    
                    # Create link elements for the modal, handling cases where links are a list or empty
                    link_elements = [
                        html.A(href=link, children=link, target="_blank", style={"word-wrap": "break-word"}) 
                        for link in links
                    ]

                    # Handle special cases for Checkov linter and potential OpenAI integration
                    context = linter_entry.get('Context', '')
                    if 'Checkov' in linter_entry.get('Linter', '') and not context:
                        # Check if OpenAI API key is available in the environment
                        openai_key = os.getenv("OPENAI_API_KEY")
                        context_message = "Enable OpenAI for additional context." if not openai_key else "OpenAI context is enabled."
                        logger.info(f"OpenAI context handling: {context_message}")
                    else:
                        # Fallback if there's no specific context available
                        context_message = context if context else "No additional context available."

                    # Open the modal and populate it with the selected row's details
                    logger.info("Opening modal with details.")
                    return True, description, link_elements, context_message, active_cell

                else:
                    logger.warning(f"Row index {row_index} out of bounds for table data.")

            # If no table cell is clicked or modal close is triggered, maintain the current modal state
            return is_open, "", "", "", active_cell

        except Exception as e:
            # Log any unhandled exceptions with detailed error info
            logger.error(f"An error occurred in toggle_modal: {str(e)}", exc_info=True)
            return is_open, "Error occurred", [], "Error occurred", active_cell

    # Callback for dynamically rendering content based on URL path
    @app.callback(
        Output('page-content', 'children'),  # The content area where pages are rendered
        [Input('url', 'pathname')]  # The current URL path
    )
    def display_page(pathname):
        """
        Display the correct page based on the URL.
        Calls render_linter_page when the URL matches a linter.
        """
        try:
            logger.info(f"display_page called with pathname={pathname}")

            # Extract linter name from the URL (e.g., '/tflint' -> 'tflint')
            linter_name = pathname.strip("/").lower()

            # Check if the URL matches a specific linter
            available_linters = [linter.lower() for linter in set([entry['Linter'] for entry in linter_data])]
            logger.debug(f"Available linters: {available_linters}")
            if linter_name in available_linters:
                logger.info(f"Rendering page for linter: {linter_name}")
                return render_linter_page(linter_name, linter_data)  # Render the specific linter page

            # Default to home page if no specific linter is matched
            logger.info("Rendering home page")
            return render_home_page(linter_data)

        except Exception as e:
            logger.error(f"An error occurred in display_page: {str(e)}", exc_info=True)
            return html.Div("Error occurred while rendering the page.")