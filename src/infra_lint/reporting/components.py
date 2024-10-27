import dash_bootstrap_components as dbc
from dash import html


def create_header():
    return dbc.Navbar(
        dbc.Container(
            dbc.NavbarBrand(
                "Dashboard",
                className="navbar-title",
                style={
                    "fontSize": "28px",
                    "color": "#ffffff",
                    "padding": "8px 20px",
                    "borderRadius": "10px",
                },
            ),
            fluid=True,
            className="d-flex justify-content-center",
        ),
        color="primary",
        dark=True,
        style={
            "width": "100%",
            "background": "linear-gradient(90deg, #4A90E2, #1464F6)",
            "padding": "15px 0",
            "boxShadow": "0px 4px 12px rgba(0, 0, 0, 0.2)",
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
        )
    )


def create_sidebar(linter_data, current_path):
    enabled_linters = list(set([entry['Linter'] for entry in linter_data]))

    links = [
        dbc.NavLink(
            linter,
            href=f"/{linter.lower()}",
            active="exact" if f"/{linter.lower()}" == current_path else "",
            className="nav-link" if f"/{linter.lower()}" != current_path else "nav-link active",
        )
        for linter in enabled_linters
    ]

    return html.Div(
        [
            html.Div(
                [
                    html.Img(src="/assets/logo.webp", className="logo"),
                    html.H2("InfraLint", className="sidebar-title")
                ],
                className="logo-container"
            ),
            html.Div(
                dbc.NavLink(
                    html.Img(src="/assets/home-solid.svg", className="home-icon"),
                    href="/",
                    active="exact" if current_path == "/" else "",
                    className="home-link"
                )
            ),
            html.Hr(className="sidebar-hr"),
            dbc.Nav(links, vertical=True, pills=True, className="sidebar-nav"),
        ],
        className="sidebar",
        id="sidebar-wrapper",
    )