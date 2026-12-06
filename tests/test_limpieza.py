import pytest
from app.limpieza import limpiar_monto, limpiar_fecha, limpiar_estatus, limpiar_texto, validar_fila


@pytest.mark.parametrize("texto,esperado", [
    ("$82,482.90", 82482.90), ("60,901.75", 60901.75), ("54608,19", 54608.19),
    ("72 760.95", 72760.95), (" 36010.45 ", 36010.45), ("1.250,50", 1250.50),
])
def test_montos_validos(texto, esperado):
    assert limpiar_monto(texto) == esperado


@pytest.mark.parametrize("texto", ["abc", "", "N/A", "nan"])
def test_montos_invalidos(texto):
    with pytest.raises(ValueError):
        limpiar_monto(texto)


@pytest.mark.parametrize("texto", ["2026-04-05", "2026-04-05 00:00:00", "05-04-2026", "05/04/2026", "2026/04/05"])
def test_fechas_validas(texto):
    assert limpiar_fecha(texto) == "2026-04-05"


def test_fecha_invalida():
    with pytest.raises(ValueError):
        limpiar_fecha("2026-13-45")


def test_estatus_y_texto():
    assert limpiar_estatus("  Cerrado ") == "cerrada"
    assert limpiar_texto(" BAJÍO ") == "Bajío"
    with pytest.raises(ValueError):
        limpiar_estatus("pendiente")


def test_fila_sin_vendedor_se_acepta():
    f = validar_fila({"id_venta": "v1", "fecha": "2026-01-01", "vendedor": "",
                      "region": "sur", "producto": "x", "monto": "10", "estatus": "abierto"})
    assert f["vendedor"] is None and f["id_venta"] == "V1"


def test_monto_negativo_rechazado():
    with pytest.raises(ValueError):
        validar_fila({"id_venta": "v1", "fecha": "2026-01-01", "producto": "x",
                      "monto": "-5", "estatus": "abierto"})
