import pytest
import json
from app import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def test_health(client):
    r = client.get('/healthz')
    assert r.status_code == 200
    assert r.get_json()['status'] == 'ok'


def test_ready(client):
    r = client.get('/readyz')
    assert r.status_code == 200
    assert r.get_json()['status'] == 'ready'


def test_list_todos_empty(client):
    r = client.get('/api/v1/todos')
    assert r.status_code == 200
    assert r.get_json()['count'] == 0


def test_create_todo(client):
    r = client.post('/api/v1/todos',
                    data=json.dumps({"title": "Buy milk", "description": "2% please"}),
                    content_type='application/json')
    assert r.status_code == 201
    data = r.get_json()['data']
    assert data['title'] == 'Buy milk'
    assert data['completed'] is False


def test_create_todo_missing_title(client):
    r = client.post('/api/v1/todos',
                    data=json.dumps({}),
                    content_type='application/json')
    assert r.status_code == 400


def test_get_todo(client):
    # Create first
    create = client.post('/api/v1/todos',
                         data=json.dumps({"title": "Test"}),
                         content_type='application/json')
    todo_id = create.get_json()['data']['id']
    r = client.get(f'/api/v1/todos/{todo_id}')
    assert r.status_code == 200
    assert r.get_json()['data']['id'] == todo_id


def test_get_todo_not_found(client):
    r = client.get('/api/v1/todos/9999')
    assert r.status_code == 404


def test_update_todo(client):
    create = client.post('/api/v1/todos',
                         data=json.dumps({"title": "Task"}),
                         content_type='application/json')
    todo_id = create.get_json()['data']['id']
    r = client.put(f'/api/v1/todos/{todo_id}',
                   data=json.dumps({"completed": True}),
                   content_type='application/json')
    assert r.status_code == 200
    assert r.get_json()['data']['completed'] is True


def test_delete_todo(client):
    create = client.post('/api/v1/todos',
                         data=json.dumps({"title": "Delete me"}),
                         content_type='application/json')
    todo_id = create.get_json()['data']['id']
    r = client.delete(f'/api/v1/todos/{todo_id}')
    assert r.status_code == 204
    r2 = client.get(f'/api/v1/todos/{todo_id}')
    assert r2.status_code == 404
