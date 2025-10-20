import os
from flask import Flask
from webapp.routes.web import web_bp

def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv('FLASK_SECRET_KEY', 'dev-secret')
    app.register_blueprint(web_bp)
    return app

# Exponer app para Gunicorn/Azure
app = create_app()

if __name__ == '__main__':
    app.run(debug=True)