from __future__ import annotations

import requests
from typing import Any, Dict, List, Optional

from config import API_BASE_URL, REQUEST_TIMEOUT


class AduaneroApiError(Exception):
    pass


def _normalizar_payload(payload: Any) -> List[Dict[str, Any]]:
    """Acepta distintas formas de respuesta de las APIs.

    Compatible con:
    - [ {...}, {...} ]
    - {"data": [ ... ]}
    - {"tramites": [ ... ]}
    - {"resultado": [ ... ]}
    - {"ok": true, "data": [ ... ]}
    """
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]

    if not isinstance(payload, dict):
        return []

    for key in ('data', 'tramites', 'resultados', 'resultado'):
        value = payload.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]

    # Algunos endpoints podrían envolver un único trámite.
    tramite = payload.get('tramite')
    if isinstance(tramite, dict):
        return [tramite]

    return []


def _request_json(method: str, path: str, **kwargs) -> Any:
    url = f'{API_BASE_URL}{path}'
    try:
        response = requests.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
    except requests.RequestException as exc:
        raise AduaneroApiError(f'No se pudo conectar con la API: {exc}') from exc

    try:
        payload = response.json()
    except ValueError:
        payload = {'message': response.text[:300]}

    if response.status_code >= 400:
        if isinstance(payload, dict):
            message = payload.get('detail') or payload.get('message') or payload
        else:
            message = payload
        raise AduaneroApiError(f'API respondió HTTP {response.status_code}: {message}')

    return payload


def health() -> Dict[str, Any]:
    payload = _request_json('GET', '/api/app/aduanero/health')
    return payload if isinstance(payload, dict) else {'ok': True, 'data': payload}


def obtener_en_espera() -> List[Dict[str, Any]]:
    return _normalizar_payload(_request_json('GET', '/api/app/aduanero/espera'))


def obtener_denegados() -> List[Dict[str, Any]]:
    return _normalizar_payload(_request_json('GET', '/api/app/aduanero/denegados'))


def obtener_historial() -> List[Dict[str, Any]]:
    return _normalizar_payload(_request_json('GET', '/api/app/aduanero/historial'))


def marcar_paso_pais(codigo_tramite: str) -> Dict[str, Any]:
    codigo = (codigo_tramite or '').strip()
    if not codigo:
        raise AduaneroApiError('Código de trámite vacío.')
    payload = _request_json('POST', f'/api/app/aduanero/tramites/{codigo}/marcar-paso')
    return payload if isinstance(payload, dict) else {'ok': True, 'data': payload}
