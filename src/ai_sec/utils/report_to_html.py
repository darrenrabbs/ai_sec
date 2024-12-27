import argparse
import json
import os
from datetime import datetime


def generate_html_report(input_file, summary_file, output_file, css_file=None):
    try:
        with open(input_file, "r") as file:
            report_data = json.load(file)

        with open(summary_file, "r") as file:
            summary_data = json.load(file)

        # Extract summary and linter data
        summary = report_data.get("summary", {})
        linters = report_data.get("linters", {})

        # Start building the HTML content
        html = ["<!DOCTYPE html>", "<html>", "<head>", "<meta charset='UTF-8'>"]
        html.append("<title>AI Sec Report</title>")

        # Add optional CSS
        if css_file and os.path.exists(css_file):
            with open(css_file, "r") as css:
                html.append("<style>")
                html.append(css.read())
                html.append("</style>")

        html.append("</head>")
        html.append("<body>")
        html.append("<h1>AI Sec Report</h1>")

        # Summary Section
        html.append("<h2>Issue Summary</h2>")
        html.append("<div class='summary-table'>")
        html.append("<table>")
        html.append("<thead><tr><th>Severity</th><th>Count</th></tr></thead>")
        html.append("<tbody>")

        for severity, count in summary_data.get("by_severity", {}).items():
            html.append(f"<tr><td>{severity.capitalize()}</td><td>{count}</td></tr>")

        html.append("</tbody></table></div>")
        html.append(f"<p><strong>Total Linters:</strong> {summary.get('linted_files', 0)}</p>")
        html.append(f"<p><strong>Total Issues:</strong> {summary_data.get('total_issues', 0)}</p>")

        # Linter Issues Section
        html.append("<h2>Lint Issues</h2>")
        html.append("<div class='scrollable-table'>")
        html.append("<table>")
        html.append(
            "<thead><tr><th>LINTER</th><th>FILE</th><th>LINE</th><th>DESCRIPTION</th><th>SEVERITY</th>"
            "<th>CONTEXT</th><th>LINKS</th></tr></thead>"
        )
        html.append("<tbody>")

        for linter_name, issues in linters.items():
            for issue in issues:
                html.append("<tr>")
                html.append(f"<td>{issue.get('Linter', 'N/A')}</td>")
                html.append(f"<td>{issue.get('File', 'N/A')}</td>")
                html.append(f"<td>{issue.get('Line', 'N/A')}</td>")
                html.append(f"<td>{issue.get('Description', 'N/A')}</td>")
                html.append(
                    f"<td class='severity-{issue.get('Severity', '').lower()}'>{issue.get('Severity', 'N/A')}</td>"
                )
                html.append(f"<td>{issue.get('Context', 'N/A')}</td>")

                # Replace the section where links are processed
                if "Links" in issue:
                    links = issue["Links"]
                    if isinstance(links, list):  # If it's a list, join the links
                        link_html = "<br>".join(f'<a href="{link}" target="_blank">{link}</a>' for link in links)
                    else:  # If it's a string, treat it as a single link
                        link_html = f'<a href="{links}" target="_blank">{links}</a>'
                else:
                    link_html = ""
                html.append(f"<td>{link_html}</td>")

                html.append("</tr>")

        html.append("</tbody></table></div>")

        # Footer Section
        html.append("<footer>")
        html.append(
            f"Report generated on <strong>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</strong>"
        )
        html.append("</footer>")

        html.append("</body></html>")

        # Write the HTML content to the output file
        with open(output_file, "w") as file:
            file.write("\n".join(html))

        print(f"HTML report generated successfully: {output_file}")
    except Exception as e:
        print(f"Error generating report: {e}")


# Main function
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert a JSON report to an HTML report.")
    parser.add_argument("--input", required=True, help="Path to the input JSON report file.")
    parser.add_argument("--summary", required=True, help="Path to the summary JSON file.")
    parser.add_argument("--output", required=True, help="Path to the output HTML file.")
    parser.add_argument("--css", help="Path to the optional CSS file for styling.")

    args = parser.parse_args()
    generate_html_report(args.input, args.summary, args.output, args.css)