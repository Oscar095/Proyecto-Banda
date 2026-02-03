from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_from_directory, current_app, abort
# Cambia el import para evitar colisión de nombres con la vista
from ..main import cargar_datos, cargar_op_desde_siesa, verificar_codigo, ultimas_cargas, crear_rotulo, crear_codigo, process_carga_async, engine
from sqlalchemy import text
import threading
import os
import datetime
import time

web_bp = Blueprint('web', __name__)

# Ruta principal -> cargar_directo
@web_bp.get('/')
def home():
    return redirect(url_for('web.cargar_directo'))

def parse_barcode(barcode: str):
    parts = [p for p in barcode.strip().split() if p]
    if len(parts) < 5:
        raise ValueError("Formato de código inválido. Se esperan 5 valores separados por espacios.")
    # Si viene un séptimo consecutivo (p. ej. '01'), se ignora
    docto, cod_barras_item, bodega, lote, cantidad = parts[:5]
    return docto, cod_barras_item, bodega, lote, cantidad

@web_bp.route('/index', methods=['GET', 'POST'])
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
            result = cargar_datos(codigo_raw, docto, cod_barras_item, bodega, lote, cantidad)
            if result is False:
                flash('No se pudo enviar la carga.', 'error')
            else:
                flash('Carga enviada correctamente.', 'success')
        except Exception as e:
            flash(f'Error al cargar, el codigo no tiene los campos requeridos', 'error')

        # tras procesar POST, usa PRG:
        return redirect(url_for('web.index'))

    # GET: consultar últimas 10
    last10 = ultimas_cargas(30)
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

@web_bp.route('/cargar_directo', methods=["GET", "POST"])
def cargar_directo():
    # GET: renderiza la página
    if request.method == "GET":
        last10 = ultimas_cargas(30)
        return render_template("cargar_directo.html", form={}, last10=last10)

    # POST: admite JSON o formulario
    code_siesa = ""
    num_cajas = ""

    payload = request.get_json(silent=True) if request.is_json else None
    if payload is not None:
        code_siesa = str(payload.get("code_siesa", "")).strip()
        num_cajas = str(payload.get("num_cajas", "")).strip()
    else:
        code_siesa = request.form.get("code_siesa", "").strip()
        num_cajas = request.form.get("num_cajas", "").strip()

    if not code_siesa:
        if request.is_json:
            return jsonify({'success': False, 'message': 'No code_siesa provided'}), 400
        flash('Debe ingresar el Código Siesa', 'error')
        return redirect(url_for('web.cargar_directo'))

    try:
        # Usa el alias para evitar llamar recursivamente a la vista
        op_numero, op_cantidad = cargar_op_desde_siesa(code_siesa)

        # crear_codigo devuelve (codigo_raw, fname)
        codigo_raw = crear_codigo(op_numero, op_cantidad, num_cajas)
        if not codigo_raw:
            msg = 'Ingrese un código válido'
            if request.is_json:
                return jsonify({'success': False, 'message': msg}), 400
            flash(msg, 'error')
            return redirect(url_for('web.cargar_directo'))

        if verificar_codigo(codigo_raw):
            msg = 'El codigo ingresado ya fue procesado'
            if request.is_json:
                return jsonify({'success': False, 'message': msg}), 409
            flash(msg, 'error')
            return redirect(url_for('web.cargar_directo'))
        # Inserta registro pendiente (estado=0) y lanza procesamiento en background
        docto, cod_barras_item, bodega, lote, cantidad = parse_barcode(codigo_raw)
        try:
            with engine.begin() as conn:
                conn.execute(
                    text("""
                        INSERT INTO cargas_pt (codigo_raw, codigo_barras, fecha, documento, estado, cantidad)
                        VALUES (:codigo_raw, :codigo_barras, :fecha, :documento, :estado, :cantidad)
                    """),
                    {
                        "codigo_raw": codigo_raw,
                        "codigo_barras": cod_barras_item,
                        "fecha": datetime.datetime.now(),
                        "documento": docto,
                        "estado": 0,
                        "cantidad": cantidad,
                    },
                )
        except Exception as e:
            if request.is_json:
                return jsonify({'success': False, 'message': f'No se pudo crear registro inicial: {e}'}), 500
            flash(f'No se pudo crear registro inicial: {e}', 'error')
            return redirect(url_for('web.cargar_directo'))

        # lanzar hilo: no bloqueante
        thread = threading.Thread(target=process_carga_async, args=(codigo_raw, docto, cod_barras_item, bodega, lote, cantidad), daemon=True)
        thread.start()

        if request.is_json:
            return jsonify({'success': True, 'message': 'Carga iniciada en background', 'codigo_raw': codigo_raw}), 202
        flash('Carga iniciada en segundo plano.', 'success')
        return redirect(url_for('web.cargar_directo'))

    except Exception as e:
        if request.is_json:
            return jsonify({'success': False, 'message': str(e)}), 400
        flash(f'Error al cargar: {e}', 'error')
        return redirect(url_for('web.cargar_directo'))



@web_bp.get('/cargar_directo/status')
def cargar_directo_status():
    """Devuelve las últimas cargas en formato JSON (serializable)."""
    try:
        rows = ultimas_cargas(30)
        out = []
        for r in rows:
            rr = dict(r)
            # serializar fecha a ISO si existe
            f = rr.get('fecha')
            try:
                if hasattr(f, 'isoformat'):
                    rr['fecha'] = f.isoformat()
                else:
                    rr['fecha'] = None
            except Exception:
                rr['fecha'] = None
            # asegurar que campos textuales sean cadenas para JSON
            for key in ('codigo_error', 'item', 'marca', 'cantidad', 'documento', 'codigo_barras'):
                try:
                    v = rr.get(key)
                    rr[key] = None if v is None else str(v)
                except Exception:
                    rr[key] = None
            out.append(rr)
        return jsonify(out)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
