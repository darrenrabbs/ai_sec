# tests/test_api.py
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


def test_get_full_report(client):
    response = client.get('/api/report')
    assert response.status_code == 200
    assert 'issues' in response.json


def test_get_report_summary(client):
    response = client.get('/api/report/summary')
    assert response.status_code == 200
    assert 'total_issues' in response.json


def test_get_filtered_issues_no_filter(client):
    response = client.get('/api/report/issues')
    assert response.status_code == 200
    assert isinstance(response.json, list)


def test_get_filtered_issues_with_severity_filter(client):
    response = client.get('/api/report/issues?severity=HIGH')
    assert response.status_code == 200
    assert isinstance(response.json, list)