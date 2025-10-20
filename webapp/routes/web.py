from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from webapp.main import cargar_datos, verificar_codigo, ultimas_cargas  # import absoluto al paquete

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