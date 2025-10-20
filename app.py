# Wrapper de arranque para Azure/Gunicorn
# Permite que el comando por defecto `gunicorn app:app` funcione
from webapp.app import app  # noqa: F401
