"""Flask extension instances shared across the API application.

The instances are created here without an app so they can be imported
anywhere (models, services, routes) and bound later in ``create_app``.
"""

from flask_caching import Cache
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cache = Cache()
