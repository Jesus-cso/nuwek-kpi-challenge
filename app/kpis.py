"""Cálculos de KPIs: solo números agregados.

Criterio: el dinero "vendido" son las ventas con estatus 'cerrada'. Las
'abierta' son oportunidades aún en proceso y las 'cancelada' no cuentan.
"""

# Campos por los que se puede agrupar (lista fija: nunca se mete texto del
# usuario dentro del SQL).
AGRUPABLES = {
    "producto": "producto",
    "region": "COALESCE(region, 'Sin región')",
    "vendedor": "COALESCE(vendedor, 'Sin vendedor')",
    "mes": "substr(fecha, 1, 7)",
}


def _filtros(desde=None, hasta=None, region=None):
    condiciones, params = [], []
    if desde:
        condiciones.append("fecha >= ?")
        params.append(desde.isoformat())
    if hasta:
        condiciones.append("fecha <= ?")
        params.append(hasta.isoformat())
    if region:
        condiciones.append("region = ?")
        params.append(region)
    return condiciones, params


def resumen(con, desde=None, hasta=None, region=None):
    condiciones, params = _filtros(desde, hasta, region)
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    filas = con.execute(
        f"""SELECT estatus, COUNT(*) AS ventas, ROUND(SUM(monto), 2) AS monto
            FROM ventas {where} GROUP BY estatus""",
        params,
    ).fetchall()
    por_estatus = {e: {"ventas": 0, "monto": 0.0} for e in ("abierta", "cerrada", "cancelada")}
    for f in filas:
        por_estatus[f["estatus"]] = {"ventas": f["ventas"], "monto": f["monto"]}

    cerradas = por_estatus["cerrada"]
    return {
        "numero_ventas": sum(e["ventas"] for e in por_estatus.values()),
        "total_vendido": cerradas["monto"],
        "ticket_promedio": round(cerradas["monto"] / cerradas["ventas"], 2)
        if cerradas["ventas"] else 0,
        "por_estatus": por_estatus,
    }


def agrupado(con, campo, desde=None, hasta=None, region=None, estatus="cerrada"):
    """Ventas y monto por producto, región, vendedor o mes."""
    expresion = AGRUPABLES[campo]
    condiciones, params = _filtros(desde, hasta, region)
    condiciones.append("estatus = ?")
    params.append(estatus)
    where = "WHERE " + " AND ".join(condiciones)
    orden = "grupo" if campo == "mes" else "monto DESC, grupo"
    filas = con.execute(
        f"""SELECT {expresion} AS grupo,
                   COUNT(*)            AS ventas,
                   ROUND(SUM(monto),2) AS monto
            FROM ventas {where}
            GROUP BY grupo
            ORDER BY {orden}""",
        params,
    ).fetchall()
    return [{campo: f["grupo"], "ventas": f["ventas"], "monto": f["monto"]} for f in filas]