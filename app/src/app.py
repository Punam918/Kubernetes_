import os
import logging
from datetime import datetime
from flask import Flask, jsonify, request, abort
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import time

app = Flask(__name__)

# Structured logging
logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}'
)
logger = logging.getLogger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)
REQUEST_LATENCY = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

# In-memory store (replace with DB in production)
todos = {}
next_id = 1


def track_metrics(method, endpoint, status, duration):
    REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()
    REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(duration)


@app.before_request
def start_timer():
    request._start_time = time.time()


@app.after_request
def record_metrics(response):
    duration = time.time() - request._start_time
    endpoint = request.path
    track_metrics(request.method, endpoint, response.status_code, duration)
    logger.info(f"method={request.method} path={endpoint} status={response.status_code} duration={duration:.4f}s")
    return response


@app.route('/healthz', methods=['GET'])
def health():
    return jsonify({"status": "ok", "timestamp": datetime.utcnow().isoformat()})


@app.route('/readyz', methods=['GET'])
def ready():
    return jsonify({"status": "ready", "timestamp": datetime.utcnow().isoformat()})


@app.route('/metrics', methods=['GET'])
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}


@app.route('/api/v1/todos', methods=['GET'])
def list_todos():
    return jsonify({
        "data": list(todos.values()),
        "count": len(todos),
        "timestamp": datetime.utcnow().isoformat()
    })


@app.route('/api/v1/todos/<int:todo_id>', methods=['GET'])
def get_todo(todo_id):
    todo = todos.get(todo_id)
    if not todo:
        abort(404, description=f"Todo {todo_id} not found")
    return jsonify({"data": todo})


@app.route('/api/v1/todos', methods=['POST'])
def create_todo():
    global next_id
    body = request.get_json()
    if not body or not body.get('title'):
        abort(400, description="'title' is required")
    todo = {
        "id": next_id,
        "title": body['title'],
        "description": body.get('description', ''),
        "completed": False,
        "created_at": datetime.utcnow().isoformat()
    }
    todos[next_id] = todo
    next_id += 1
    logger.info(f"Created todo id={todo['id']} title={todo['title']}")
    return jsonify({"data": todo}), 201


@app.route('/api/v1/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    todo = todos.get(todo_id)
    if not todo:
        abort(404, description=f"Todo {todo_id} not found")
    body = request.get_json() or {}
    todo.update({
        "title": body.get('title', todo['title']),
        "description": body.get('description', todo['description']),
        "completed": body.get('completed', todo['completed']),
        "updated_at": datetime.utcnow().isoformat()
    })
    return jsonify({"data": todo})


@app.route('/api/v1/todos/<int:todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    if todo_id not in todos:
        abort(404, description=f"Todo {todo_id} not found")
    del todos[todo_id]
    logger.info(f"Deleted todo id={todo_id}")
    return '', 204


@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": str(e.description)}), 400


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": str(e.description)}), 404


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)
