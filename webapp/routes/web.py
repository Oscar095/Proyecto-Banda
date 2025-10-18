from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from main import cargar_datos  # main.py está en la carpeta webapp

web_bp = Blueprint('web', __name__)

def parse_barcode(barcode: str):
    parts = [p for p in barcode.strip().split() if p]
    if len(parts) < 6:
        raise ValueError("Formato de código inválido. Se esperan 6 valores separados por espacios.")
    # Si viene un séptimo consecutivo (p. ej. '01'), se ignora
    docto, item, cod_barras_item, bodega, lote, cantidad = parts[:6]
    return docto, item, cod_barras_item, bodega, lote, cantidad

@web_bp.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        codigo_raw = request.form.get('codigo', '').strip()
        if not codigo_raw:
            flash('Ingrese un código válido', 'error')
            return redirect(url_for('web.index'))

        try:
            docto, item, cod_barras_item, bodega, lote, cantidad = parse_barcode(codigo_raw)
            cargar_datos(codigo_raw, docto, item, cod_barras_item, bodega, lote, cantidad)
            flash('Carga enviada correctamente.', 'success')
        except Exception as e:
            flash(f'Error al cargar: {e}', 'error')

        return redirect(url_for('web.index'))

    return render_template('index.html')

@web_bp.route('/scan', methods=['POST'])
def scan():
    barcode_data = (request.json or {}).get('barcode', '').strip()
    if not barcode_data:
        return jsonify({'success': False, 'message': 'No barcode data provided'}), 400

    try:
        docto, item, cod_barras_item, bodega, lote, cantidad = parse_barcode(barcode_data)
        cargar_datos(barcode_data, docto, item, cod_barras_item, bodega, lote, cantidad)
        return jsonify({'success': True}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 400