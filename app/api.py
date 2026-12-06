"""API REST de solo lectura (GET). Responde en JSON.

Uso:  python -m uvicorn app.api:app --reload
      y abrir http://127.0.0.1:8000/docs
"""
import re
import sqlite3
from datetime import date
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse

from app import kpis
from app.cargar import DB
from app.limpieza import limpiar_texto

app = FastAPI(title="API de ventas y KPIs")

ESTATICOS = Path(__file__).resolve().parent / "static"

Estatus = Literal["abierta", "cerrada", "cancelada"]
COLUMNAS = "id_venta, fecha, vendedor, region, producto, monto, estatus"


def conectar():
    if not DB.exists():
        raise HTTPException(503, "Base de datos no encontrada. Ejecuta primero: python -m app.cargar")
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def _fecha(valor, nombre):
    """Convierte 'YYYY-MM-DD' a date. Si no es válida responde 400."""
    if valor is None:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        raise HTTPException(400, f"{nombre} debe tener formato YYYY-MM-DD")
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise HTTPException(400, f"{nombre} no es una fecha válida: '{valor}'")


def _region(region):
    """'bajío', ' BAJÍO ' y 'Bajío' son la misma región."""
    return limpiar_texto(region) if region else None


@app.exception_handler(Exception)
async def error_interno(request, exc):
    """Nunca se expone la traza ni detalles internos al cliente."""
    return JSONResponse({"detail": "Error interno del servidor"}, status_code=500)


@app.get("/api/ventas/resumen")
def api_resumen(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None):
    """Resumen de ventas CERRADAS: total, número y total por región
    (de mayor a menor). Rango de fechas inclusivo y opcional."""
    inicio = _fecha(fecha_inicio, "fecha_inicio")
    fin = _fecha(fecha_fin, "fecha_fin")
    if inicio and fin and inicio > fin:
        raise HTTPException(400, "fecha_inicio no puede ser posterior a fecha_fin")
    con = conectar()
    try:
        return kpis.resumen_por_region(con, inicio, fin)
    finally:
        con.close()


@app.get("/", include_in_schema=False)
def inicio():
    """Interfaz web: una sola página que consume esta misma API."""
    return FileResponse(ESTATICOS / "index.html")


@app.get("/opciones")
def opciones():
    """Valores disponibles para llenar los filtros de la interfaz."""
    con = conectar()
    try:
        return {
            campo: [f[0] for f in con.execute(
                f"SELECT DISTINCT {campo} FROM ventas "
                f"WHERE {campo} IS NOT NULL ORDER BY {campo}")]
            for campo in ("region", "vendedor", "producto")  # lista fija
        }
    finally:
        con.close()


@app.get("/ventas")
def listar_ventas(
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    region: Optional[str] = None,
    vendedor: Optional[str] = None,
    producto: Optional[str] = None,
    estatus: Optional[Estatus] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    condiciones, params = [], []
    if desde:
        condiciones.append("fecha >= ?"); params.append(desde.isoformat())
    if hasta:
        condiciones.append("fecha <= ?"); params.append(hasta.isoformat())
    if region:
        condiciones.append("region = ?"); params.append(_region(region))
    if vendedor:
        condiciones.append("vendedor = ?"); params.append(limpiar_texto(vendedor))
    if producto:
        condiciones.append("producto = ?"); params.append(limpiar_texto(producto))
    if estatus:
        condiciones.append("estatus = ?"); params.append(estatus)
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""

    con = conectar()
    try:
        total = con.execute(f"SELECT COUNT(*) FROM ventas {where}", params).fetchone()[0]
        filas = con.execute(
            f"SELECT {COLUMNAS} FROM ventas {where} "
            "ORDER BY fecha, id_venta LIMIT ? OFFSET ?",
            params + [limit, offset],
        ).fetchall()
    finally:
        con.close()
    return {"total": total, "limit": limit, "offset": offset,
            "datos": [dict(f) for f in filas]}


@app.get("/ventas/{id_venta}")
def ver_venta(id_venta: str):
    con = conectar()
    try:
        fila = con.execute(
            f"SELECT {COLUMNAS} FROM ventas WHERE id_venta = ?", (id_venta.strip().upper(),)
        ).fetchone()
    finally:
        con.close()
    if fila is None:
        raise HTTPException(404, f"No existe la venta {id_venta}")
    return dict(fila)


@app.get("/kpis/resumen")
def kpi_resumen(
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    region: Optional[str] = None,
):
    con = conectar()
    try:
        return kpis.resumen(con, desde, hasta, _region(region))
    finally:
        con.close()


@app.get("/kpis/{agrupar_por}")
def kpi_agrupado(
    agrupar_por: Literal["producto", "region", "vendedor", "mes"],
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    region: Optional[str] = None,
    estatus: Estatus = "cerrada",
):
    """Ventas y monto agrupados por producto, region, vendedor o mes
    (por defecto solo ventas cerradas)."""
    con = conectar()
    try:
        return kpis.agrupado(con, agrupar_por, desde, hasta, _region(region), estatus)
    finally:
        con.close()