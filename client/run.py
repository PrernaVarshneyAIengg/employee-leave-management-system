"""Entry point for the Flask client application (development server)."""

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Development only. Use a production WSGI server behind HTTPS in deployment.
    app.run(
        host=os.environ.get("CLIENT_HOST", "127.0.0.1"),
        port=int(os.environ.get("CLIENT_PORT", "5001")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )
