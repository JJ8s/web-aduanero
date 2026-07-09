# Panel Web Aduanero

Reemplazo temporal de la app móvil del aduanero por una web simple en NiceGUI.

## Qué muestra

- **En espera**: trámites aprobados por PDI y SAG (`aprobado_entidades`).
- **Denegados**: trámites rechazados por PDI o SAG (`rechazado_pdi`, `rechazado_sag`).
- **Historial**: trámites que ya pasaron el país (`paso_pais`).

La web muestra solo datos personales y del documento:

- Código de trámite
- Nombre completo
- Correo
- Nacionalidad
- Fecha de nacimiento
- Tipo de documento
- País emisor
- Número de documento
- Entidad que rechazó, solo en denegados

## Configuración local

Copia `.env.example` como `.env`:

```env
API_BASE_URL=http://127.0.0.1:8090
REQUEST_TIMEOUT=20
APP_HOST=0.0.0.0
APP_PORT=8070
NICEGUI_RELOAD=true
```

## Ejecutar

```bash
pip install -r requirements_web_aduanero.txt
python web_aduanero/main.py
```

Abre:

```text
http://localhost:8070
```

## Producción / Render

Si las APIs están en Render, usa:

```env
API_BASE_URL=https://tu-api-pdi-sag.onrender.com
REQUEST_TIMEOUT=30
APP_HOST=0.0.0.0
APP_PORT=8070
NICEGUI_RELOAD=false
```

En Render:

```text
Build Command: pip install -r requirements_web_aduanero.txt
Start Command: python web_aduanero/main.py
```

## Endpoints que consume

```text
GET  /api/app/aduanero/health
GET  /api/app/aduanero/espera
GET  /api/app/aduanero/denegados
GET  /api/app/aduanero/historial
POST /api/app/aduanero/tramites/{codigo}/marcar-paso
```
