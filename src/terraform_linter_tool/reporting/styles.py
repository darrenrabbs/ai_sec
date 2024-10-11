# Style for the headers (used in both home and linter pages)
BUTTON_STYLE = {
    'backgroundColor': '#007bff',  # Bootstrap primary blue
    'border': 'none',
    'color': 'white',
    'padding': '8px 12px',
    'textAlign': 'center',
    'textDecoration': 'none',
    'display': 'inline-block',
    'fontSize': '14px',
    'margin': '4px 2px',
    'cursor': 'pointer',
    'borderRadius': '5px',  # Rounded corners for better visual
    'fontFamily': '"Helvetica Neue", Helvetica, Arial, sans-serif',
    'boxShadow': '0px 4px 6px rgba(0, 0, 0, 0.1)',  # Subtle shadow for depth
    'transition': 'background-color 0.3s ease',  # Smooth hover transition
}

# Button hover effect
BUTTON_HOVER_STYLE = {
    'backgroundColor': '#0056b3',  # Darker blue on hover
}

HEADER_STYLE = {
    'fontSize': '1.75em',  # Adjusting to camelCase for React
    'fontWeight': '600',
    'color': '#212529',
    'textAlign': 'center',  # camelCase for React
    'marginTop': '20px',  # camelCase for React
    'marginBottom': '15px',
    'borderBottom': '2px solid #6c757d',
    'paddingBottom': '10px',
    'fontFamily': '"Helvetica Neue", Helvetica, Arial, sans-serif',
}

# Style for table cells
TABLE_STYLE_CELL = {
    'whiteSpace': 'normal',  # Allow text to wrap in all cells
    'height': 'auto',  # Auto height adjustment
    'textAlign': 'left',  # Align text to the left
    'padding': '12px',  # Add padding inside cells
    'maxWidth': '200px',  # Limit max width for text wrap
    'overflow': 'hidden',
    'textOverflow': 'ellipsis',  # Truncate text with ellipsis if needed
}

# Style for the whole table (overflow, size, etc.)
TABLE_STYLE = {
    'border': '1px solid #dee2e6',  # Add a light border around the table
    'borderRadius': '5px',  # Slightly rounded corners
    'boxShadow': '0px 4px 8px rgba(0, 0, 0, 0.1)',  # Add shadow for depth
    'overflowX': 'auto',  # Allow horizontal scrolling if needed
    'minWidth': '100%',  # Ensure the table takes up full width
}

# Conditional styling for rows (alternating row colors and active row effect)
TABLE_STYLE_CONDITIONAL = [
    {
        'if': {'row_index': 'odd'},  # Alternating row colors
        'backgroundColor': '#f9f9f9',
    },
    {
        'if': {'state': 'active'},  # Active row effect (when clicked)
        'backgroundColor': '#D3D3D3',
        'border': '1px solid #000',
    },
    {
        'if': {'state': 'selected'},  # Selected row effect
        'backgroundColor': '#B0C4DE',  # Light steel blue
        'border': '1px solid #000',
    }
]

# Button styling for "View" button
BUTTON_STYLE = {
    'backgroundColor': '#007bff',  # Bootstrap primary blue
    'border': 'none',
    'color': 'white',
    'padding': '8px 16px',
    'textAlign': 'center',
    'textDecoration': 'none',
    'display': 'inline-block',
    'fontSize': '14px',
    'margin': '4px 2px',
    'cursor': 'pointer',
    'borderRadius': '5px',  # Rounded corners for better visual
    'fontFamily': '"Helvetica Neue", Helvetica, Arial, sans-serif',  # Ensure font consistency
    'boxShadow': '0px 4px 6px rgba(0, 0, 0, 0.1)',  # Subtle shadow for depth
    'transition': 'background-color 0.3s ease',  # Smooth hover transition
}

# Button hover effect (Add this in custom CSS or adjust in `html.Button`)
BUTTON_HOVER_STYLE = {
    'backgroundColor': '#0056b3',  # Darker blue on hover
}

# Sidebar style
SIDEBAR_STYLE = {
    "position": "fixed",
    "top": 0,
    "left": 0,
    "bottom": 0,
    "width": "12rem",  # Sidebar width
    "padding": "2rem 1rem",
    "backgroundColor": "#f8f9fa",  # camelCase for React
}

# Content layout style
CONTENT_STYLE = {
    "marginLeft": "12rem",  # Space for sidebar (camelCase)
    "marginRight": "2rem",
    "padding": "2rem 1rem",
}