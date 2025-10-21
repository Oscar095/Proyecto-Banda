import pandas as pd
import numpy as np
import requests as req
from flask import flash
import requests
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import urllib
import os
import datetime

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
            #Documento
            "Documentos": [
                {
                "f350_id_tipo_docto": "EPT",
                "f350_consec_docto": 1,
                "f350_fecha": str(datetime.datetime.now().strftime('%Y%m%d')),
                "f350_notas": "Sistema Automatizado",
                }
            ],
            #Movimiento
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

            if response.status_code == 200:
                # Marcar registro como enviado
                conn.execute(
                    text("""
                        INSERT INTO cargas_pt (codigo_raw, codigo_barras, fecha, documento, estado)
                        VALUES (:codigo_raw, :codigo_barras, :fecha, :documento, :estado)
                    """),
                    {
                        "codigo_raw" : codigo_raw,
                        "codigo_barras": cod_barras_item,
                        "fecha": datetime.datetime.now(),
                        "documento": docto,
                        "estado": 1
                    }
                )

                flash(f"Registro del {docto} enviado y actualizado.")
            else:

                conn.execute(
                    text("""
                        INSERT INTO cargas_pt (codigo_raw, codigo_barras, fecha, documento, estado, codigo_error)
                        VALUES (:codigo_raw, :codigo_barras, :fecha, :documento, :estado,:codigo_error)
                    """),
                    {
                        "codigo_raw" : codigo_raw,
                        "codigo_barras": cod_barras_item,
                        "fecha": datetime.datetime.now(),
                        "documento": docto,
                        "estado": 1,
                        "codigo_error" : response.text
                    }
                )
                flash(f"Registro del {docto} no pudo ser cargado Error: {response.text}")

        except Exception as e:
            flash(f"Excepción en envío del ID: {e}")
        
    except Exception as e:
        flash(f"Error : {e}")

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
            return count is not None
    except Exception as e:
        flash(f"Error al verificar código: {e}")
        return False
    
def ultimas_cargas(limit: int = 10):
    """Retorna las últimas N filas de la tabla cargas_pt ordenadas por fecha desc."""
    try:
        limit = int(limit)
        sql = f"""
            SELECT TOP {limit}
                codigo_raw, codigo_barras, fecha, documento, estado, codigo_error
            FROM cargas_pt
            ORDER BY fecha DESC
        """
        with engine.begin() as conn:
            result = conn.execute(text(sql))
            return [dict(row._mapping) for row in result]
    except Exception as e:
        flash(f"Error al cargar últimas filas: {e}", "error")
        return []    

def crear_codigo(docto, cantidad_caja, num_cajas):
    try:
        with engine.begin() as conn:
            query = text("""
                SELECT cod_barras, bodega, lote
                FROM op_numeros
                WHERE docto = :docto AND CAST(tipo_inv AS VARCHAR(50)) = :tipo_inv
            """)
            df = pd.read_sql(query, conn, params={"docto": int(docto), "tipo_inv": "IN1430K.ex"})

            if df.empty:
                flash(f"No se encontraron datos para docto {docto}", "error")
                return None

            cod_barras = str(df.loc[0, 'cod_barras']).strip()
            # Asegurar tipo numérico antes de mapear
            try:
                bodega_num = int(df.loc[0, 'bodega'])
            except Exception:
                bodega_num = df.loc[0, 'bodega']
            lote = str(df.loc[0, 'lote']).strip()

            if bodega_num == 19:
                bodega_code = "018"
            elif bodega_num == 2:
                bodega_code = "020"
            else:
                bodega_code = "020"

            cantidad = int(cantidad_caja) * int(num_cajas)

            aleatorio = str(np.random.randint(1000, 9999))

            codigo_raw = f"{docto} {cod_barras} {bodega_code} {lote} {cantidad} {aleatorio}"
            return codigo_raw

    except Exception as e:
        flash(f"Error al crear código: {e}", "error")
        return None