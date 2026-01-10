from flask import Flask, render_template, request, redirect, url_for, flash
import os
from .routes.web import web_bp
from .main import crear_codigo, ultimas_cargas

def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.secret_key = os.getenv('SECRET_KEY', 'dev-secret')

    # Registrar una sola vez el blueprint
    app.register_blueprint(web_bp)

    @app.route("/", methods=["GET", "POST"])
    def leer_codigos():
        if request.method == "POST":
            codigo = request.form.get("codigo", "").strip()
            if not codigo:
                flash("Ingrese un código.", "error")
            else:
                # Aquí iría la lógica real para procesar 'codigo'
                flash("Código leído correctamente.", "ok")
            return redirect(url_for("leer_codigos"))

        last10 = ultimas_cargas(30)
        return render_template("index.html", last10=last10)

    @app.route("/crear", methods=["GET", "POST"])
    def crear_codigos():
        # Delegar a la vista del blueprint para que toda la lógica viva en routes/web.py
        return redirect(url_for("web.crear"))

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
