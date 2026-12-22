"""Backend unit tests (run in the CI/CD 'test' stage).

They use an in-memory SQLite database, so no Docker or PostgreSQL is needed.
Run:  cd backend && python -m pytest -v
"""
import os
import sys

import pytest

os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db  # noqa: E402


@pytest.fixture()
def client():
    app.config['TESTING'] = True
    with app.app_context():
        db.drop_all()
        db.create_all()
    with app.test_client() as test_client:
        yield test_client


def test_health_reports_database_connected(client):
    response = client.get('/api/health')
    assert response.status_code == 200
    body = response.get_json()
    assert body['status'] == 'ok'
    assert body['database'] == 'connected'


def test_task_list_starts_empty(client):
    response = client.get('/api/tasks')
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_task(client):
    response = client.post('/api/tasks', json={'title': 'Write Dockerfiles'})
    assert response.status_code == 201
    assert response.get_json()['title'] == 'Write Dockerfiles'
    assert response.get_json()['status'] == 'Pending'


def test_create_task_requires_title(client):
    response = client.post('/api/tasks', json={'title': '   '})
    assert response.status_code == 400
    assert 'required' in response.get_json()['error']


def test_update_task_status(client):
    task_id = client.post('/api/tasks', json={'title': 'Deploy to Kubernetes'}).get_json()['id']
    response = client.patch(f'/api/tasks/{task_id}', json={'status': 'Completed'})
    assert response.status_code == 200
    assert response.get_json()['status'] == 'Completed'


def test_update_rejects_invalid_status(client):
    task_id = client.post('/api/tasks', json={'title': 'Bad status'}).get_json()['id']
    response = client.patch(f'/api/tasks/{task_id}', json={'status': 'Done-ish'})
    assert response.status_code == 400


def test_delete_task(client):
    task_id = client.post('/api/tasks', json={'title': 'Temporary'}).get_json()['id']
    assert client.delete(f'/api/tasks/{task_id}').status_code == 200
    assert client.delete(f'/api/tasks/{task_id}').status_code == 404


def test_stats(client):
    client.post('/api/tasks', json={'title': 'A'})
    task_id = client.post('/api/tasks', json={'title': 'B'}).get_json()['id']
    client.patch(f'/api/tasks/{task_id}', json={'status': 'Completed'})
    body = client.get('/api/stats').get_json()
    assert body == {'total': 2, 'pending': 1, 'in_progress': 0, 'completed': 1}
