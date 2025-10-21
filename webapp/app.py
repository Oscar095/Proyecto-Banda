from flask import Flask, render_template, request, redirect, url_for, flash
import os
from .routes.web import bp as web_bp
from main import crear_codigo, ultimas_cargas

def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.secret_key = os.getenv('SECRET_KEY', 'dev-secret')
    #app.register_blueprint(web_bp)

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

        last10 = ultimas_cargas(10)
        return render_template("index.html", last10=last10)

    @app.route("/crear-codigos", methods=["GET", "POST"])
    def crear_codigos():
        generado = None
        if request.method == "POST":
            docto = request.form.get("docto", "").strip()
            cantidad_caja = request.form.get("cantidad_caja", "").strip()
            num_cajas = request.form.get("num_cajas", "").strip()

            if not docto or not cantidad_caja or not num_cajas:
                flash("Complete todos los campos.", "error")
            else:
                try:
                    generado = crear_codigo(int(docto), int(cantidad_caja), int(num_cajas))
                    if not generado:
                        flash("No se pudo generar el código. Verifique el docto.", "error")
                    else:
                        flash("Código generado.", "ok")
                except Exception as e:
                    flash(f"Error al generar: {e}", "error")

        return render_template("crear.html", generado=generado)

    # Registra el blueprint en la raíz (sin url_prefix)
    app.register_blueprint(web_bp)

    return app

# Exponer app para Gunicorn/Azure
app = create_app()

if __name__ == "__main__":
    app.run(debug=True)