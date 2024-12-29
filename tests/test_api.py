from unittest.mock import patch

import pytest
from flask import Flask

from ai_sec.reporting.api import api_bp


@pytest.fixture
def client():
    app = Flask(__name__)
    app.register_blueprint(api_bp)
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_get_full_report(client, mocker):
    # Mock the all_issues variable
    mocker.patch("ai_sec.reporting.api.all_issues", [
        {"Severity": "HIGH"},
        {"Severity": "LOW"}
    ])
    response = client.get('/api/report')
    assert response.status_code == 200
    assert 'issues' in response.json
    assert len(response.json['issues']) == 2


def test_get_report_summary(client, mocker):
    # Mock the all_issues variable
    mocker.patch("ai_sec.reporting.api.all_issues", [
        {"Severity": "CRITICAL"},
        {"Severity": "LOW"},
        {"Severity": "HIGH"}
    ])
    response = client.get('/api/report/summary')
    assert response.status_code == 200
    assert response.json['total_issues'] == 3
    assert response.json['by_severity'] == {
        "critical": 1,
        "high": 1,
        "medium": 0,
        "low": 1,
        "warning": 0,
    }


def test_get_filtered_issues_no_filter(client, mocker):
    # Mock the all_issues variable
    mocker.patch("ai_sec.reporting.api.all_issues", [
        {"Severity": "HIGH"},
        {"Severity": "LOW"}
    ])
    response = client.get('/api/report/issues')
    assert response.status_code == 200
    assert isinstance(response.json, list)
    assert len(response.json) == 2


def test_get_filtered_issues_with_severity_filter(client, mocker):
    # Mock the all_issues variable
    mocker.patch("ai_sec.reporting.api.all_issues", [
        {"Severity": "HIGH"},
        {"Severity": "LOW"},
        {"Severity": "HIGH"}
    ])
    response = client.get('/api/report/issues?severity=HIGH')
    assert response.status_code == 200
    assert isinstance(response.json, list)
    assert len(response.json) == 2  # Only HIGH severity issues are returned