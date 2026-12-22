"""TaskFlow backend - REST API (tier 2 of 3).

The frontend (Nginx) forwards every /api/* request to this service.
This service talks to the PostgreSQL database (tier 3).
"""
import os
import socket
import time

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.engine import URL
from sqlalchemy import text


def build_database_url():
    """Pick the database connection string.

    1. DATABASE_URL           -> used as-is (handy for local experiments)
    2. DB_HOST + DB_USER ...  -> PostgreSQL (Docker Compose / Kubernetes)
    3. nothing set            -> local SQLite file (unit tests / quick dev)
    """
    if os.getenv('DATABASE_URL'):
        return os.environ['DATABASE_URL']
    host = os.getenv('DB_HOST')
    if host:
        user = os.getenv('DB_USER', 'taskflow')
        password = os.getenv('DB_PASSWORD', '')
        name = os.getenv('DB_NAME', 'taskflow')
        port = os.getenv('DB_PORT', '5432')
        return URL.create(
            'postgresql+psycopg', username=user, password=password,
            host=host, port=int(port), database=name,
        ).render_as_string(hide_password=False)
    return 'sqlite:///taskflow_dev.db'


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = build_database_url()
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}
db = SQLAlchemy(app)

VALID_STATUSES = ['Pending', 'In Progress', 'Completed']


class Task(db.Model):
    __tablename__ = 'tasks'  # same table name as database/init/01-schema.sql
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Pending')

    def as_dict(self):
        return {'id': self.id, 'title': self.title, 'status': self.status}


def initialize_database(retries=15, delay=2):
    """Wait for the database to accept connections, then make sure the table exists."""
    for attempt in range(1, retries + 1):
        try:
            with app.app_context():
                db.session.execute(text('SELECT 1'))
                db.create_all()
                db.session.remove()
                db.engine.dispose()  # don't share pooled connections with gunicorn workers
            print('Database is ready.', flush=True)
            return
        except Exception as error:  # database still starting
            print(f'Database not ready yet ({attempt}/{retries}): {error}', flush=True)
            time.sleep(delay)
    raise RuntimeError('Could not connect to database after retries.')


def database_engine_name():
    return db.engine.url.get_backend_name()  # 'postgresql' or 'sqlite'


@app.get('/api/health')
@app.get('/health')
def health():
    """Used by Docker/Kubernetes health probes and by the frontend status badge."""
    try:
        db.session.execute(text('SELECT 1'))
        return jsonify({
            'status': 'ok',
            'service': 'taskflow-backend',
            'database': 'connected',
            'database_engine': database_engine_name(),
            'hostname': socket.gethostname(),  # container ID / pod name
        }), 200
    except Exception:
        return jsonify({
            'status': 'error',
            'service': 'taskflow-backend',
            'database': 'unreachable',
            'hostname': socket.gethostname(),
        }), 503


@app.get('/api/tasks')
def get_tasks():
    tasks = Task.query.order_by(Task.id.desc()).all()
    return jsonify([task.as_dict() for task in tasks])


@app.post('/api/tasks')
def create_task():
    data = request.get_json(silent=True) or {}
    title = str(data.get('title', '')).strip()
    if not title:
        return jsonify({'error': 'Task title is required.'}), 400
    if len(title) > 160:
        return jsonify({'error': 'Task title must be 160 characters or fewer.'}), 400
    task = Task(title=title, status='Pending')
    db.session.add(task)
    db.session.commit()
    return jsonify(task.as_dict()), 201


@app.patch('/api/tasks/<int:task_id>')
def update_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return jsonify({'error': 'Task not found.'}), 404
    data = request.get_json(silent=True) or {}
    status = data.get('status')
    if status not in VALID_STATUSES:
        return jsonify({'error': 'Invalid task status.'}), 400
    task.status = status
    db.session.commit()
    return jsonify(task.as_dict())


@app.delete('/api/tasks/<int:task_id>')
def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        return jsonify({'error': 'Task not found.'}), 404
    db.session.delete(task)
    db.session.commit()
    return jsonify({'message': 'Task deleted.'})


@app.get('/api/stats')
def stats():
    tasks = Task.query.all()
    return jsonify({
        'total': len(tasks),
        'pending': sum(t.status == 'Pending' for t in tasks),
        'in_progress': sum(t.status == 'In Progress' for t in tasks),
        'completed': sum(t.status == 'Completed' for t in tasks),
    })


if __name__ == '__main__':
    initialize_database()
    app.run(host='0.0.0.0', port=5000)
