"""Funciones de validación y limpieza. Cada una recibe texto y devuelve el
valor limpio, o lanza ValueError con el motivo (que luego se guarda en
data/rechazados.csv)."""
import math
from datetime import datetime

NULOS = {"", "n/a", "na", "null", "none", "nan", "-"}

# Todas las variantes de estatus que trae el CSV -> valor único
ESTATUS = {
    "abierto": "abierta", "abierta": "abierta",
    "cerrado": "cerrada", "cerrada": "cerrada",
    "cancelado": "cancelada", "cancelada": "cancelada",
}

# Formatos de fecha que aparecen en el CSV. Siempre DÍA primero: hay fechas
# como 26-05-2026 o 27/03/2026 donde el 26 o el 27 no pueden ser un mes.
FORMATOS_FECHA = (
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M:%S",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%Y/%m/%d",
)


def es_nulo(valor):
    return valor is None or valor.strip().lower() in NULOS


def limpiar_texto(valor):
    """Quita espacios de más y unifica mayúsculas: ' BAJÍO ' -> 'Bajío'."""
    return " ".join(valor.split()).title()


def limpiar_fecha(valor):
    """Devuelve 'AAAA-MM-DD' o lanza ValueError."""
    valor = (valor or "").strip()
    for formato in FORMATOS_FECHA:
        try:
            return datetime.strptime(valor, formato).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"fecha inválida: '{valor}'")


def limpiar_monto(valor):
    """Convierte textos como '$82,482.90', '60,901.75', '54608,19' o
    '72 760.95' a número. Lanza ValueError si no es un número válido."""
    original = valor
    texto = (valor or "").replace("$", "").replace("\u00a0", "").replace(" ", "")
    if texto.lower() in NULOS:
        raise ValueError(f"monto vacío o nulo: '{original}'")

    if "," in texto and "." in texto:
        # El último separador es el decimal; el otro es de miles.
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")   # 1.250,50
        else:
            texto = texto.replace(",", "")                     # 1,250.50
    elif "," in texto:
        entero, _, decimales = texto.rpartition(",")
        if len(decimales) <= 2:
            texto = entero.replace(",", "") + "." + decimales  # 54608,19
        else:
            texto = texto.replace(",", "")                     # 1,250

    try:
        numero = float(texto)
    except ValueError:
        raise ValueError(f"monto inválido: '{original}'")
    if not math.isfinite(numero):
        raise ValueError(f"monto inválido: '{original}'")
    return numero


def limpiar_estatus(valor):
    clave = (valor or "").strip().lower()
    if clave not in ESTATUS:
        raise ValueError(f"estatus desconocido: '{valor}'")
    return ESTATUS[clave]


def validar_fila(fila):
    """Valida y limpia una fila (dict del CSV). Devuelve un dict limpio o
    lanza ValueError con el motivo del rechazo."""
    # Campos obligatorios
    for campo in ("id_venta", "fecha", "region", "producto", "monto", "estatus"):
        if es_nulo(fila.get(campo)):
            raise ValueError(f"falta {campo}")

    monto = limpiar_monto(fila["monto"])
    if monto <= 0:
        raise ValueError(f"monto debe ser positivo: '{fila['monto']}'")

    return {
        "id_venta": fila["id_venta"].strip().upper(),
        "fecha": limpiar_fecha(fila["fecha"]),
        # solo el vendedor es opcional; sin región la fila se descarta.
        "vendedor": None if es_nulo(fila.get("vendedor")) else limpiar_texto(fila["vendedor"]),
        "region": limpiar_texto(fila["region"]),
        "producto": limpiar_texto(fila["producto"]),
        "monto": round(monto, 2),
        "estatus": limpiar_estatus(fila["estatus"]),
    }