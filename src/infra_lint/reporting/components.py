import dash_bootstrap_components as dbc
from dash import html


def create_header():
    return dbc.Navbar(
        [
            dbc.Container(
                [
                    dbc.Row(
                        [
                            dbc.Col(
                                dbc.NavbarBrand("InfraLint Dashboard", className="navbar-title"),
                            ),
                        ],
                        align="center",
                        className="g-0",
                    ),
                ],
                fluid=True,
            ),
        ],
        color="primary",
        dark=True,
        className="header-container",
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