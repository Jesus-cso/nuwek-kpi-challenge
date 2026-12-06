# nuwek-kpi-challenge

API REST que lee `ventas.csv`, limpia los datos, los guarda en SQLite y permite consultar KPIs de ventas.

## 1. Tecnologías utilizadas

- Python 3.12
- FastAPI + Uvicorn (API REST y documentación Swagger)
- SQLite (módulo `sqlite3` de la biblioteca estándar, sin servidor aparte)
- pytest (pruebas automáticas, opcional)
- Visual Studio Code (editor de código usado para el desarrollo)
- Git y GitHub (control de versiones)

## 2. Cómo instalar el proyecto

```bash
git clone https://github.com/Jesus-cso/nuwek-kpi-challenge.git
cd nuwek-kpi-challenge
git checkout feature/kpi-api   # la rama con la solución (ver nota al final)
python -m venv .venv
```

Activar el entorno:

- Windows (PowerShell):
  ```powershell
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
  .venv\Scripts\Activate.ps1
  ```
- Linux / macOS: `source .venv/bin/activate`

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## 3. Cómo configurar la base de datos

No hay nada que configurar. La base es un archivo SQLite (`data/ventas.db`) que se crea sola al importar el CSV (paso siguiente). No se sube al repositorio porque se genera con un comando.

Tabla `ventas`:

| Campo | Tipo | Nota |
|---|---|---|
| `id_venta` | TEXT, clave primaria | en mayúsculas y sin espacios |
| `fecha` | TEXT, `AAAA-MM-DD` | obligatoria |
| `vendedor` | TEXT | puede ser NULL |
| `region` | TEXT | obligatoria |
| `producto` | TEXT | obligatorio |
| `monto` | REAL | mayor que 0 |
| `estatus` | TEXT | `abierta`, `cerrada` o `cancelada` |

## 4. Cómo importar y procesar `ventas.csv`

Desde la raíz del proyecto:

```bash
python -m app.cargar
```

Lee `data/ventas.csv`, limpia cada fila, guarda las válidas en `data/ventas.db` y escribe las descartadas, con su motivo, en `data/rechazados.csv`. Al terminar imprime un reporte. Con el archivo del reto:

```
Filas leídas:  218
Guardadas:     185
Rechazadas:    33
  - duplicado exacto: 18
  - fecha inválida: 5
  - falta region: 4
  - falta monto: 3
  - monto inválido: 1
  - monto debe ser positivo: 1
  - falta fecha: 1
```

También acepta otro archivo: `python -m app.cargar ruta/otro.csv`. Volver a ejecutarlo recrea la tabla desde cero, así que es seguro repetirlo.

## 5. Cómo ejecutar la aplicación

```bash
python -m uvicorn app.api:app --reload
```

La API queda en `http://127.0.0.1:8000`. La documentación Swagger está en `http://127.0.0.1:8000/docs`.

## 6. Cómo probar el endpoint

`GET /api/ventas/resumen` considera **solo ventas con estatus `cerrada`**. Parámetros opcionales: `fecha_inicio` y `fecha_fin` (`YYYY-MM-DD`, rango inclusivo).

```bash
# Todo el histórico
curl "http://127.0.0.1:8000/api/ventas/resumen"

# Con periodo
curl "http://127.0.0.1:8000/api/ventas/resumen?fecha_inicio=2026-01-01&fecha_fin=2026-03-31"
```

En PowerShell usa `curl.exe` (en lugar de `curl`) o abre las URLs en el navegador.

Respuesta con todo el histórico:

```json
{
  "total_ventas": 4757842.1,
  "numero_ventas": 106,
  "por_region": [
    {"region": "Centro", "total": 1036102.99},
    {"region": "Sur", "total": 1024346.66},
    {"region": "Norte", "total": 916965.85},
    {"region": "Occidente", "total": 914494.32},
    {"region": "Bajío", "total": 865932.28}
  ]
}
```

Casos especiales:

| Petición | Respuesta |
|---|---|
| Periodo sin ventas (`?fecha_inicio=2030-01-01`) | `200` con `{"total_ventas": 0, "numero_ventas": 0, "por_region": []}` |
| Fecha mal escrita (`?fecha_inicio=hola`) | `400` con mensaje claro |
| Fecha inexistente (`?fecha_fin=2026-02-30`) | `400` |
| `fecha_inicio` posterior a `fecha_fin` | `400` |
| Error interno | `500` con mensaje genérico, sin trazas ni datos internos |

Pruebas automáticas de la limpieza de datos:

```bash
pip install pytest
python -m pytest
```

### Extras (no pedidos por el reto)

Además del endpoint pedido, la API incluye `/ventas` (con filtros y paginación), `/ventas/{id}`, `/kpis/resumen`, `/kpis/{producto|region|vendedor|mes}` y una página web sencilla en `http://127.0.0.1:8000/`.

## 7. Problemas encontrados en los datos y decisiones tomadas

El CSV trae 218 filas; 185 son válidas y 33 se descartan (detalle en `data/rechazados.csv`).

| Problema | Decisión |
|---|---|
| Fechas en varios formatos (`2026-03-04`, `2026-03-04 00:00:00`, `04-03-2026`, `04/03/2026`) | Año-mes-día para los dos primeros; **día-mes-año** para los otros (`04-03-2026` es 4 de marzo). Se ignora la hora. Todo se guarda como `AAAA-MM-DD`. |
| Fechas vacías o inexistentes (`2026-13-45`) | La fila se descarta (6 filas). |
| Montos con `$`, espacios y comas en dos papeles (`$82,482.90`, `54608,19`, `72 760.95`) | Se quita `$` y espacios. Con punto y coma, la coma es de miles; con solo coma, la coma es el decimal. |
| Monto vacío, no numérico (`abc`) o negativo | La fila se descarta. El cero también se descarta (el enunciado solo menciona negativos; con estos datos no cambia el resultado). |
| Región vacía | La fila se descarta (4 filas). |
| Vendedor vacío | La fila se conserva con `vendedor` en NULL (3 filas). |
| Estatus y región con mayúsculas y espacios distintos (`Cerrado`, `  cerrada  `, ` Bajío `, `sur`, `SUR`) | Se normalizan: estatus a `abierta`/`cerrada`/`cancelada` y región con espacios limpios y primera letra en mayúscula. |
| Registros duplicados con distinto formato (18) | Se limpian primero y luego se compara por `id_venta`; se conserva la primera aparición. Ninguna pareja traía datos contradictorios. |

Orden de las operaciones: se normaliza, se descartan las filas inválidas y al final se deduplica.

## 8. Cómo manejaría una API Key

**Dónde sí:** en una variable de entorno o en un archivo `.env` que esté en el `.gitignore` y no se suba al repositorio. En producción, en un gestor de secretos (por ejemplo los secretos de GitHub Actions o los del proveedor de nube). El código la lee con `os.environ["API_KEY"]`, y en el repo se deja un `.env.example` sin valores reales.

**Dónde no:** escrita en el código, en el repositorio (ni en el historial de git), en el frontend o en una página web, en los logs, ni en los mensajes de error que ve el cliente. Si una llave llegara a subirse por error, se revoca y se genera una nueva; borrar el commit no basta.

## 9. Cómo integraría la solución con un SaaS

Sin tocar su base de datos:
1. Usaría solo los canales oficiales del SaaS: su API REST o sus webhooks.
2. Mi API se queda de solo lectura, con su propia base de datos aparte.
3. Un proceso intermedio (ETL) tomaría los datos del SaaS por su API y los cargaría en mi base.
4. La conexión sería por HTTPS, con una API Key de permisos mínimos guardada como secreto.
5. Se probaría primero en un ambiente de pruebas (sandbox), nunca directo en producción.
6. Se respetarían los límites de peticiones del SaaS, con reintentos y registro de errores.
7. Si hace falta que el SaaS consulte mis KPIs, él llama a mi API y yo no escribo en su sistema.

## 10. Herramientas de IA utilizadas

Usé Claude (Anthropic) como apoyo para revisar mi solución frente al enunciado, sugerir correcciones y redactar partes del código y de este README. Revisé y probé el resultado: ejecuté la carga, las pruebas automáticas y los `curl` de la sección 6.

---

**Nota sobre las ramas:** `main` contiene la base del proyecto y la mayor parte del código; este README y la solución final se entregan en el Pull Request de `feature/kpi-api`. Para ejecutar el proyecto sigue los pasos de este documento desde esa rama.