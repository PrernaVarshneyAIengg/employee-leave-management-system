"""Entry point for the Leave Management API (development server)."""

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Development only. Use a production WSGI server (e.g. gunicorn) behind HTTPS.
    app.run(
        host=os.environ.get("API_HOST", "127.0.0.1"),
        port=int(os.environ.get("API_PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )
