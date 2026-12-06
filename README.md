# Ventas y KPIs

CSV sucio -> limpieza -> SQLite -> API (FastAPI) -> página web.

## Puesta en marcha (PowerShell, desde esta carpeta)
```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.cargar                    # limpia data/ventas.csv -> data/ventas.db
python -m uvicorn app.api:app --reload  # abrir http://127.0.0.1:8000/
```
Documentación de la API: http://127.0.0.1:8000/docs

## Pruebas
```powershell
pip install pytest
python -m pytest
```

## Criterios
- "Vendido" = ventas con estatus `cerrada`; `abierta` es oportunidad y `cancelada` no cuenta.
- Fechas ambiguas (`04-03-2026`) se leen DÍA primero (hay fechas como 26-05-2026).
- Duplicado = mismo `id_venta`; se conserva la primera aparición.
- Vendedor y región son opcionales; sin ellos la venta se guarda igual.
- Filas rechazadas (con motivo) en `data/rechazados.csv`.
