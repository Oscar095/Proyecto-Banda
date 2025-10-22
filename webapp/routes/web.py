from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_from_directory, current_app, abort
from ..main import cargar_datos, verificar_codigo, ultimas_cargas, crear_rotulo, crear_codigo
import os
import datetime
import time

web_bp = Blueprint('web', __name__)

def parse_barcode(barcode: str):
    parts = [p for p in barcode.strip().split() if p]
    if len(parts) < 5:
        raise ValueError("Formato de código inválido. Se esperan 5 valores separados por espacios.")
    # Si viene un séptimo consecutivo (p. ej. '01'), se ignora
    docto, cod_barras_item, bodega, lote, cantidad = parts[:5]
    return docto, cod_barras_item, bodega, lote, cantidad

@web_bp.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        codigo_raw = request.form.get('codigo', '').strip()
        if not codigo_raw:
            flash('Ingrese un código válido', 'error')
            return redirect(url_for('web.index'))

        if verificar_codigo(codigo_raw):
            flash('El codigo ingresado ya fue procesado', 'error')
            return redirect(url_for('web.index'))

        try:
            docto, cod_barras_item, bodega, lote, cantidad = parse_barcode(codigo_raw)
            cargar_datos(codigo_raw, docto, cod_barras_item, bodega, lote, cantidad)
            flash('Carga enviada correctamente.', 'success')
        except Exception as e:
            flash(f'Error al cargar: {e}', 'error')

        # tras procesar POST, usa PRG:
        return redirect("/")

    # GET: consultar últimas 10
    last10 = ultimas_cargas(10)
    return render_template("index.html", last10=last10)

@web_bp.route('/scan', methods=['POST'])
def scan():
    barcode_data = (request.json or {}).get('barcode', '').strip()
    if not barcode_data:
        return jsonify({'success': False, 'message': 'No barcode data provided'}), 400

    try:
        docto, cod_barras_item, bodega, lote, cantidad = parse_barcode(barcode_data)
        cargar_datos(barcode_data, docto, cod_barras_item, bodega, lote, cantidad)
        return jsonify({'success': True}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@web_bp.route("/crear", methods=["GET", "POST"])
def crear():
    pdf_url = None
    generado = None
    form_data = {}

    # Soporte GET con ?pdf= y ?gen= tras PRG
    pdf_name = request.args.get("pdf")
    if pdf_name:
        pdf_url = url_for("web.rotulo_pdf", filename=pdf_name, v=int(time.time()))
    generado = request.args.get("gen") or None

    if request.method == "POST":
        docto = request.form.get("docto", "").strip()
        cantidad_caja = request.form.get("cantidad_caja", "").strip()
        num_cajas = request.form.get("num_cajas", "").strip()

        form_data = request.form

        if all([docto, cantidad_caja, num_cajas]):
            codigo_raw, fname = crear_codigo(docto, cantidad_caja, num_cajas)
            if codigo_raw and fname:
                # Verifica que el archivo exista
                directory = os.path.join(current_app.static_folder, "rotulos")
                full_path = os.path.join(directory, os.path.basename(fname))
                if os.path.exists(full_path):
                    # PRG: redirige y muestra PDF + código generado
                    return redirect(url_for("web.crear", pdf=os.path.basename(fname), gen=codigo_raw))
                else:
                    flash("El archivo PDF no se encontró después de generarlo.", "error")
                    generado = codigo_raw
            else:
                flash("No se pudo generar el rótulo.", "error")
        else:
            flash("Faltan datos para generar el rótulo.", "warning")

    return render_template("crear.html", pdf_url=pdf_url, form=form_data, generado=generado)

@web_bp.get("/rotulos/<path:filename>")
def rotulo_pdf(filename):
    if not filename.lower().endswith(".pdf"):
        abort(404)
    directory = os.path.join(current_app.static_folder, "rotulos")
    full_path = os.path.join(directory, filename)
    if not os.path.exists(full_path):
        abort(404)
    # Evita caché en navegadores modernos
    resp = send_from_directory(directory, filename, mimetype="application/pdf", as_attachment=False, max_age=0)
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp