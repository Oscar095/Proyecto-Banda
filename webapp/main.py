import pandas as pd
import numpy as np
import requests as req
from flask import flash
import requests
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import urllib
import os, datetime
from flask import current_app, flash
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm, mm
from reportlab.graphics.barcode import createBarcodeDrawing
from reportlab.graphics import renderPDF

load_dotenv()

CONNI_KEY = os.getenv("CONNI_KEY")
CONNI_TOKEN = os.getenv("CONNI_TOKEN")
PASS_DB = os.getenv("PASS_DB")

headers = {
        "ConniKey": CONNI_KEY,
        "ConniToken": CONNI_TOKEN
    }

API_URL = os.getenv("API_CARGUES_SIESA")

#Conexion a la base de datos
params = urllib.parse.quote_plus(
    "DRIVER=ODBC Driver 18 for SQL Server;"
    "SERVER=myappskos.database.windows.net;"
    "DATABASE=kos_apps;"
    "UID=kos;"
    f"PWD={PASS_DB};"
    "TrustServerCertificate=yes;"
    "Encrypt=yes;"
)

engine_str = f"mssql+pyodbc:///?odbc_connect={params}"
engine = create_engine(engine_str)

def cargar_datos(codigo_raw, docto, cod_barras_item, bodega, lote, cantidad):
    try:
       with engine.begin() as conn:  
        payload = {
            "Documentos": [
                {
                "f350_id_tipo_docto": "EPT",
                "f350_consec_docto": 1,
                "f350_fecha": str(datetime.datetime.now().strftime('%Y%m%d')),
                "f350_notas": "Sistema Automatizado",
                }
            ],
            "Movimientos": [
                {
                "f470_id_tipo_docto": "EPT",
                "f470_consec_docto": 1,
                "f470_nro_registro": 1,
                "f850_consec_docto": int(docto),
                "f470_id_item": "",
                "f470_referencia_item": "",
                "f470_codigo_barras": str(cod_barras_item),
                "f470_id_ext1_detalle": "",
                "f470_id_ext2_detalle": "",
                "f470_id_bodega": str(bodega), 
                "f470_id_lote": str(lote),
                "f470_cant_base_entrega" : int(cantidad)
                }
            ]
        }

            # Llamada al API
        try:
                response = requests.post(API_URL, json=payload, headers=headers)
        except Exception as e:
                # Error de red/solicitud
                conn.execute(
                    text("""
                        INSERT INTO cargas_pt (codigo_raw, codigo_barras, fecha, documento, estado, codigo_error, cantidad)
                        VALUES (:codigo_raw, :codigo_barras, :fecha, :documento, :estado, :codigo_error, :cantidad)
                    """),
                    {
                        "codigo_raw": codigo_raw,
                        "codigo_barras": cod_barras_item,
                        "fecha": datetime.datetime.now(),
                        "documento": docto,
                        "estado": 2,
                        "codigo_error": f"EXC_POST: {e}",
                        "cantidad": cantidad
                    },
                )
                return False

        if response.ok:
                # Éxito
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
                        "estado": 1,
                        "cantidad": cantidad
                    },
                )
                return True
        else:
                # Error de API
                try:
                    data = response.json()
                    error_detalle = (
                        data.get("detalle", [{}])[0].get("f_detalle") or response.text
                    )
                except Exception:
                    error_detalle = response.text

                conn.execute(
                    text("""
                        INSERT INTO cargas_pt (codigo_raw, codigo_barras, fecha, documento, estado, codigo_error, cantidad, payload)
                        VALUES (:codigo_raw, :codigo_barras, :fecha, :documento, :estado, :codigo_error, :cantidad, :payload)
                    """),
                    {
                        "codigo_raw": codigo_raw,
                        "codigo_barras": cod_barras_item,
                        "fecha": datetime.datetime.now(),
                        "documento": docto,
                        "estado": 2,
                        "codigo_error": error_detalle,
                        "cantidad": cantidad,
                        "payload": str(payload)
                    },
                )
                return False

    except Exception as e:
        # Error general
        # Opcional: loggear e
        return False


def process_carga_async(codigo_raw, docto, cod_barras_item, bodega, lote, cantidad):
    """Ejecuta la llamada al API en background y actualiza la fila en cargas_pt.
    Se espera que exista una fila previa con codigo_raw insertada con estado=0.
    """
    try:
        payload = {
            "Documentos": [
                {
                "f350_id_tipo_docto": "EPT",
                "f350_consec_docto": 1,
                "f350_fecha": str(datetime.datetime.now().strftime('%Y%m%d')),
                "f350_notas": "Sistema Automatizado",
                }
            ],
            "Movimientos": [
                {
                "f470_id_tipo_docto": "EPT",
                "f470_consec_docto": 1,
                "f470_nro_registro": 1,
                "f850_consec_docto": int(docto),
                "f470_id_item": "",
                "f470_referencia_item": "",
                "f470_codigo_barras": str(cod_barras_item),
                "f470_id_ext1_detalle": "",
                "f470_id_ext2_detalle": "",
                "f470_id_bodega": str(bodega), 
                "f470_id_lote": str(lote),
                "f470_cant_base_entrega" : int(cantidad)
                }
            ]
        }

        try:
            response = requests.post(API_URL, json=payload, headers=headers)
        except Exception as e:
            # Error de red/solicitud -> actualizar fila como ERROR
            with engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE cargas_pt
                        SET estado = 2, codigo_error = :codigo_error
                        WHERE codigo_raw = :codigo_raw
                    """),
                    {"codigo_error": f"EXC_POST: {e}", "codigo_raw": codigo_raw}
                )
            return False

        if response.ok:
            with engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE cargas_pt
                        SET estado = 1
                        WHERE codigo_raw = :codigo_raw
                    """),
                    {"codigo_raw": codigo_raw}
                )
            return True
        else:
            try:
                data = response.json()
                error_detalle = (
                    data.get("detalle", [{}])[0].get("f_detalle") or response.text
                )
            except Exception:
                error_detalle = response.text

            with engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE cargas_pt
                        SET estado = 2, codigo_error = :codigo_error, payload = :payload
                        WHERE codigo_raw = :codigo_raw
                    """),
                    {"codigo_error": error_detalle, "payload": str(payload), "codigo_raw": codigo_raw}
                )
            return False

    except Exception as e:
        # En caso de error inesperado, marca como error
        try:
            with engine.begin() as conn:
                conn.execute(
                    text("""
                        UPDATE cargas_pt
                        SET estado = 2, codigo_error = :codigo_error
                        WHERE codigo_raw = :codigo_raw
                    """),
                    {"codigo_error": f"EXC_BG: {e}", "codigo_raw": codigo_raw}
                )
        except Exception:
            pass
        return False

def verificar_codigo(codigo_raw) -> bool:
    try:
        with engine.begin() as conn:
            result = conn.execute(
                text("""
                    SELECT COUNT(*) FROM cargas_pt
                    WHERE codigo_raw = :codigo_raw AND estado = 1
                """),
                {"codigo_raw": codigo_raw}
            )
            count = result.scalar()
            return count > 0
    except Exception as e:
        flash(f"Error al verificar código, el codigo no existe", "error")
        return False
    
def ultimas_cargas(limit: int = 30):
    """Retorna las últimas N filas de la tabla cargas_pt ordenadas por fecha desc."""
    try:
        limit = int(limit)
        sql = f"""
            SELECT TOP {limit}
                codigo_raw,
                ops.item,
                cargas_pt.cantidad,
                ops.marca, ops.tipo_inv,
                codigo_barras, fecha, documento,
                estado,
                codigo_error
            FROM cargas_pt
            LEFT JOIN op_numeros ops on cargas_pt.documento = ops.docto
            WHERE CONVERT(VARCHAR(50), ops.tipo_inv) =  'IN1430K.ex'
            ORDER BY fecha DESC
        """
        with engine.begin() as conn:
            result = conn.execute(text(sql))
            rows = [dict(row._mapping) for row in result]
            # añade flag is_today para facilitar la plantilla
            today = datetime.datetime.now().date()
            for r in rows:
                try:
                    r_fecha = r.get('fecha')
                    r['is_today'] = (r_fecha.date() == today) if r_fecha is not None else False
                except Exception:
                    r['is_today'] = False
            return rows
    except Exception as e:
        flash(f"Error al cargar últimas filas: {e}", "error")
        return []    

def crear_codigo(docto, cantidad_caja, num_cajas):
    try:
        with engine.begin() as conn:
            query = text("""
                SELECT cod_barras, bodega, lote, marca
                FROM op_numeros
                WHERE docto = :docto AND CAST(tipo_inv AS VARCHAR(50)) = :tipo_inv
            """)
            df = pd.read_sql(query, conn, params={"docto": int(docto), "tipo_inv": "IN1430K.ex"})

            if df.empty:
                flash("No se encontraron datos para el documento.", "warning")
                return None, None

            cod_barras = str(df.loc[0, 'cod_barras']).strip()
            try:
                cod_barras = str(int(cod_barras))
            except Exception:
                cod_barras = cod_barras.strip()
            lote = str(df.loc[0, 'lote']).strip()
            marca = str(df.loc[0, 'marca']).strip()
            bodega_code = str(df.loc[0, 'bodega']).strip()

            if bodega_code == "17":
                bodega_code = "018"
            elif bodega_code == "2":
                bodega_code = "020"
            else:
                bodega_code = "020"

            cantidad = int(cantidad_caja) * int(num_cajas)

            aleatorio = str(np.random.randint(1000, 9999))

            codigo_raw = f"{docto} {cod_barras} {bodega_code} {lote} {cantidad} {aleatorio}"
            
            #filename = crear_rotulo(docto, marca, bodega_code, lote, cantidad, codigo_raw)

            return codigo_raw

    except Exception as e:
        flash(f"Error al crear código: {e}", "error")
        return None, None
    
def crear_rotulo(docto, marca, bodega, lote, cantidad, codigo_raw):
    try:
        out_dir = os.path.join(current_app.static_folder, "rotulos")
        os.makedirs(out_dir, exist_ok=True)

        filename = f"rotulo_{docto}_{lote}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        out_path = os.path.join(out_dir, filename)

        width, height = 10 * cm, 8 * cm
        c = canvas.Canvas(out_path, pagesize=(width, height))

        # helper para miles con punto
        def _fmt_miles(n):
            try:
                return f"{int(n):,}".replace(",", ".")
            except Exception:
                return str(n)

        margin, y, line_gap = 0.5 * cm, (8 * cm) - 0.7 * cm, 0.9 * cm
        c.setFont("Helvetica-Bold", 12)
        for linea in [
            f"Docto: {docto}",
            f"Marca: {marca}",
            f"Bodega: {bodega}",
            f"Lote: {lote}",
            f"Cantidad: {_fmt_miles(cantidad)}",  # <- con separador de miles
        ]:
            c.drawString(margin, y, str(linea))
            y -= line_gap

        # y quedó una línea por debajo; recupera la última línea dibujada
        last_text_y = y + line_gap

        barcode_max_width = width - 2 * margin
        barcode_max_height = 25 * mm  # puedes bajar a 35*mm si lo quieres más pequeño
        gap_text_barcode = 10 * mm     # separación mínima entre texto y barcode
        bottom_min_for_label = margin + 2 * mm  # margen inferior extra por la leyenda

        bcode = createBarcodeDrawing('Code128', value=str(codigo_raw), barHeight=barcode_max_height, humanReadable=False)
        scale = 1.0
        if bcode.width > barcode_max_width:
            scale = barcode_max_width / float(bcode.width)
            bcode.scale(scale, 1.0)

        # Posicionar el código: por debajo del texto, respetando márgenes
        barcode_y = max(
            bottom_min_for_label,
            last_text_y - gap_text_barcode - barcode_max_height
        )
        x = (width - (bcode.width * scale)) / 2.0
        renderPDF.draw(bcode, c, x, barcode_y)

        c.setFont("Helvetica", 8)
        # leyenda bajo el código; 8 pt ~ 2.8 mm
        c.drawCentredString(width / 2.0, barcode_y - 8, str(codigo_raw))

        c.showPage()
        c.save()

        if not os.path.exists(out_path):
            flash("No se encontró el archivo del rótulo.", "error")
            return None

        print(f"[rotulo] generado: {out_path}")
        return filename
    except Exception as e:
        flash(f"Error al generar el rótulo: {e}", "error")
        return None
    
def cargar_op_desde_siesa(code_siesa):
    op_numero = code_siesa[:15][-5:].strip()
    op_cantidad = code_siesa[-8:][:4].strip()
    return op_numero, op_cantidad
