import os, sys
# añade la raíz: C:\Users\oscaro\Proyecto Banda
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Flask
from webapp.routes.web import web_bp
import os

def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv('FLASK_SECRET_KEY', 'dev-secret')
    app.register_blueprint(web_bp)
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)