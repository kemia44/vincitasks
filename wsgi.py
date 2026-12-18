import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Serveur de développement uniquement : en production, gunicorn est utilisé
    app.run(
        host=os.environ.get("FLASK_RUN_HOST", "127.0.0.1"),
        port=8000,
        debug=False,
    )
