import os

import psycopg2
import psycopg2.extras


def connect():
    """Connexion à PostgreSQL ; les paramètres viennent des variables d'environnement."""
    conn = psycopg2.connect(
        dbname=os.environ.get('PGDATABASE', 'jeu_de_role'),
        host=os.environ.get('PGHOST', 'localhost'),
        user=os.environ.get('PGUSER', 'postgres'),
        password=os.environ.get('PGPASSWORD', ''),
        cursor_factory=psycopg2.extras.NamedTupleCursor
    )
    conn.autocommit = True
    return conn
