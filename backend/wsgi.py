"""Entry point for Gunicorn (production WSGI server).

Gunicorn runs with --preload, so this file is imported once in the master
process: the database is checked/initialised once, then workers are forked.
"""
from app import app, initialize_database

initialize_database()
