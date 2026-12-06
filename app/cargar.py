"""Lee data/ventas.csv, limpia, guarda en SQLite y escribe un reporte.

Uso:
    python -m app.cargar                 (usa data/ventas.csv)
    python -m app.cargar otra/ruta.csv   (usa otro archivo)
"""
import csv
import sqlite3
import sys
from pathlib import Path

from app.limpieza import validar_fila

# Rutas relativas a la carpeta del proyecto (funciona en cualquier PC).
DATA = Path(__file__).resolve().parent.parent / "data"
CSV_ENTRADA = DATA / "ventas.csv"
DB = DATA / "ventas.db"
RECHAZADOS = DATA / "rechazados.csv"
COLUMNAS = ["id_venta", "fecha", "vendedor", "region", "producto", "monto", "estatus"]


def cargar(ruta_csv=CSV_ENTRADA):
    validas, rechazadas, por_id = [], [], {}

    # utf-8-sig: también lee bien archivos guardados desde Excel (con BOM)
    with open(ruta_csv, newline="", encoding="utf-8-sig") as f:
        lector = csv.DictReader(f)
        faltan = set(COLUMNAS) - set(lector.fieldnames or [])
        if faltan:
            raise SystemExit(f"Al CSV le faltan columnas: {sorted(faltan)}")

        for fila in lector:
            try:
                limpia = validar_fila(fila)
            except ValueError as error:
                rechazadas.append({**fila, "motivo": str(error)})
                continue

            # Duplicado = mismo id_venta. Se compara DESPUÉS de limpiar, porque
            # el mismo registro puede venir con otro formato de fecha o monto.
            previa = por_id.get(limpia["id_venta"])
            if previa is not None:
                if previa == limpia:
                    motivo = f"duplicado exacto de {limpia['id_venta']}"
                else:
                    motivo = (f"{limpia['id_venta']} repetido con datos distintos "
                              "(se conservó la primera aparición)")
                rechazadas.append({**fila, "motivo": motivo})
                continue

            por_id[limpia["id_venta"]] = limpia
            validas.append(limpia)

    guardar_db(validas)
    guardar_rechazados(rechazadas)
    reporte(len(validas) + len(rechazadas), validas, rechazadas)


def guardar_db(validas):
    DATA.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    try:
        with con:
            con.execute("DROP TABLE IF EXISTS ventas")
            con.execute(
                """CREATE TABLE ventas (
                    id_venta TEXT PRIMARY KEY,
                    fecha    TEXT NOT NULL,    -- AAAA-MM-DD
                    vendedor TEXT,             -- puede ser NULL
                    region   TEXT,             -- puede ser NULL
                    producto TEXT NOT NULL,
                    monto    REAL NOT NULL CHECK (monto > 0),
                    estatus  TEXT NOT NULL CHECK (estatus IN
                             ('abierta','cerrada','cancelada'))
                )"""
            )
            con.execute("CREATE INDEX idx_ventas_fecha ON ventas(fecha)")
            con.executemany(
                "INSERT INTO ventas VALUES (:id_venta,:fecha,:vendedor,:region,"
                ":producto,:monto,:estatus)",
                validas,
            )
    finally:
        con.close()


def guardar_rechazados(rechazadas):
    # utf-8-sig para que Excel muestre bien los acentos al abrirlo
    with open(RECHAZADOS, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS + ["motivo"])
        escritor.writeheader()
        escritor.writerows(rechazadas)


def reporte(leidas, validas, rechazadas):
    print(f"Filas leídas:  {leidas}")
    print(f"Guardadas:     {len(validas)}")
    print(f"Rechazadas:    {len(rechazadas)}  (detalle en {RECHAZADOS.name})")

    motivos = {}
    for r in rechazadas:
        tipo = r["motivo"].split(":")[0]
        if tipo.startswith("duplicado exacto"):
            tipo = "duplicado exacto"
        elif "repetido con datos distintos" in tipo:
            tipo = "id repetido con datos distintos"
        motivos[tipo] = motivos.get(tipo, 0) + 1
    for tipo, n in sorted(motivos.items(), key=lambda x: -x[1]):
        print(f"  - {tipo}: {n}")

    sin_vendedor = sum(1 for v in validas if v["vendedor"] is None)
    sin_region = sum(1 for v in validas if v["region"] is None)
    if sin_vendedor or sin_region:
        print(f"AVISO: guardadas sin vendedor: {sin_vendedor}, sin región: {sin_region}")


if __name__ == "__main__":
    cargar(Path(sys.argv[1]) if len(sys.argv) > 1 else CSV_ENTRADA)