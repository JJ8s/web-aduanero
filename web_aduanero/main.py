from __future__ import annotations
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from nicegui import ui, app

from api_client import (
    AduaneroApiError,
    health,
    obtener_en_espera,
    obtener_denegados,
    obtener_historial,
    marcar_paso_pais,
)
from config import API_BASE_URL, APP_HOST, APP_PORT, NICEGUI_RELOAD


CSS = '''
body {
    background: #F3F6FA;
    color: #0F172A;
}
.header-card {
    background: linear-gradient(135deg, #082B57 0%, #0E4A7B 55%, #0EA5E9 100%);
    color: white;
    border-radius: 20px;
    padding: 28px;
    box-shadow: 0 18px 45px rgba(8, 43, 87, .18);
}
.metric-card {
    background: white;
    border: 1px solid #E5E7EB;
    border-radius: 18px;
    padding: 18px;
    box-shadow: 0 10px 25px rgba(15, 23, 42, .06);
}
.tramite-card {
    background: white;
    border: 1px solid #E5E7EB;
    border-radius: 18px;
    padding: 18px;
    box-shadow: 0 8px 20px rgba(15, 23, 42, .05);
}
.badge {
    padding: 6px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: .3px;
}
.badge-ok { background: #DCFCE7; color: #166534; }
.badge-error { background: #FEE2E2; color: #991B1B; }
.badge-history { background: #E0E7FF; color: #3730A3; }
.badge-muted { background: #E5E7EB; color: #374151; }
.field-label {
    color: #64748B;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: .4px;
}
.field-value {
    color: #111827;
    font-size: 14px;
    font-weight: 700;
}
.empty-state {
    background: white;
    border: 1px dashed #CBD5E1;
    border-radius: 18px;
    padding: 32px;
    color: #64748B;
    text-align: center;
}
.error-box {
    background: #FEF2F2;
    border: 1px solid #FECACA;
    color: #991B1B;
    border-radius: 14px;
    padding: 14px;
}
'''


def _valor(item: Dict[str, Any], *keys: str, default: str = 'No informado') -> str:
    for key in keys:
        value = item.get(key)
        if value is not None and str(value).strip() != '':
            return str(value).strip()
    return default


def _codigo(item: Dict[str, Any]) -> str:
    return _valor(item, 'codigo', 'codigo_tramite', 'id', default='SIN-CODIGO')


def _nombre_completo(item: Dict[str, Any]) -> str:
    nombre = _valor(item, 'nombre', default='')
    apellido = _valor(item, 'apellido', default='')
    completo = f'{nombre} {apellido}'.strip()
    return completo or _valor(item, 'nombre_completo', default='No informado')


def _estado(item: Dict[str, Any]) -> str:
    return _valor(item, 'estado_revision', 'estado', default='sin_estado')


def _rechazo_por(item: Dict[str, Any]) -> str:
    valor = _valor(item, 'rechazado_por', 'entidad_rechazo', 'rechazo_por', default='')
    if valor:
        return valor

    estado = _estado(item).lower()
    if 'pdi' in estado and 'sag' in estado:
        return 'PDI y SAG'
    if 'pdi' in estado:
        return 'PDI'
    if 'sag' in estado:
        return 'SAG'

    bienes = item.get('bienes') if isinstance(item.get('bienes'), dict) else {}
    validaciones = bienes.get('validaciones') if isinstance(bienes.get('validaciones'), dict) else {}
    pdi = validaciones.get('pdi') if isinstance(validaciones.get('pdi'), dict) else {}
    sag = validaciones.get('sag') if isinstance(validaciones.get('sag'), dict) else {}

    pdi_aprobado = pdi.get('aprobado')
    sag_aprobado = sag.get('aprobado')

    if pdi_aprobado is False and sag_aprobado is False:
        return 'PDI y SAG'
    if pdi_aprobado is False:
        return 'PDI'
    if sag_aprobado is False:
        return 'SAG'

    return 'No informado'


def _fecha_hora_actual() -> str:
    return datetime.now().strftime('%d/%m/%Y %H:%M')


class AduaneroPanel:
    def __init__(self) -> None:
        self.en_espera: List[Dict[str, Any]] = []
        self.denegados: List[Dict[str, Any]] = []
        self.historial: List[Dict[str, Any]] = []
        self.error_label: Optional[ui.label] = None
        self.status_label: Optional[ui.label] = None
        self.kpi_espera: Optional[ui.label] = None
        self.kpi_denegados: Optional[ui.label] = None
        self.kpi_historial: Optional[ui.label] = None
        self.contenedor_espera: Optional[ui.column] = None
        self.contenedor_denegados: Optional[ui.column] = None
        self.contenedor_historial: Optional[ui.column] = None

    def cargar_datos(self, notify: bool = False) -> None:
        if self.error_label:
            self.error_label.set_text('')
            self.error_label.set_visibility(False)

        try:
            self.en_espera = obtener_en_espera()
            self.denegados = obtener_denegados()
            self.historial = obtener_historial()
        except AduaneroApiError as exc:
            if self.error_label:
                self.error_label.set_text(str(exc))
                self.error_label.set_visibility(True)
            if notify:
                ui.notify(str(exc), color='negative')
            return

        self._actualizar_kpis()
        self._render_listas()

        if self.status_label:
            self.status_label.set_text(f'Última actualización: {_fecha_hora_actual()}')
        if notify:
            ui.notify('Datos actualizados', color='positive')

    def _actualizar_kpis(self) -> None:
        if self.kpi_espera:
            self.kpi_espera.set_text(str(len(self.en_espera)))
        if self.kpi_denegados:
            self.kpi_denegados.set_text(str(len(self.denegados)))
        if self.kpi_historial:
            self.kpi_historial.set_text(str(len(self.historial)))

    def _render_listas(self) -> None:
        if self.contenedor_espera:
            self.contenedor_espera.clear()
            with self.contenedor_espera:
                self._render_tab_en_espera()
        if self.contenedor_denegados:
            self.contenedor_denegados.clear()
            with self.contenedor_denegados:
                self._render_tab_denegados()
        if self.contenedor_historial:
            self.contenedor_historial.clear()
            with self.contenedor_historial:
                self._render_tab_historial()

    def _render_tab_en_espera(self) -> None:
        if not self.en_espera:
            self._empty_state('No hay viajeros aprobados por PDI y SAG esperando paso fronterizo.')
            return

        for item in self.en_espera:
            self._tramite_card(item, tipo='espera')

    def _render_tab_denegados(self) -> None:
        if not self.denegados:
            self._empty_state('No hay trámites denegados por PDI o SAG.')
            return

        for item in self.denegados:
            self._tramite_card(item, tipo='denegado')

    def _render_tab_historial(self) -> None:
        if not self.historial:
            self._empty_state('Aún no hay viajeros marcados como pasados por Aduanas.')
            return

        for item in self.historial:
            self._tramite_card(item, tipo='historial')

    def _empty_state(self, texto: str) -> None:
        with ui.column().classes('empty-state w-full items-center'):
            ui.icon('inventory_2').style('font-size:42px; color:#94A3B8;')
            ui.label(texto).style('font-size:14px; font-weight:700;')

    def _tramite_card(self, item: Dict[str, Any], tipo: str) -> None:
        codigo = _codigo(item)
        nombre = _nombre_completo(item)
        estado = _estado(item)

        if tipo == 'espera':
            badge_class = 'badge-ok'
            badge_text = 'APROBADO PDI + SAG'
            icon = 'verified'
        elif tipo == 'denegado':
            badge_class = 'badge-error'
            badge_text = f'DENEGADO POR {_rechazo_por(item)}'
            icon = 'block'
        else:
            badge_class = 'badge-history'
            badge_text = 'PASÓ EL PAÍS'
            icon = 'history'

        with ui.card().classes('tramite-card w-full'):
            with ui.row().classes('w-full justify-between items-start'):
                with ui.row().classes('items-center gap-3'):
                    ui.icon(icon).style('font-size:28px; color:#082B57;')
                    with ui.column().style('gap:2px;'):
                        ui.label(nombre).style('font-size:18px; font-weight:900; color:#0F172A;')
                        ui.label(f'Código: {codigo}').style('font-size:12px; color:#64748B; font-weight:700;')
                ui.label(badge_text).classes(f'badge {badge_class}')

            ui.separator().style('margin: 12px 0;')

            with ui.grid(columns=2).style('width:100%; gap:12px;'):
                self._field('Documento', _valor(item, 'dni', 'numero_documento'))
                self._field('Tipo documento', _valor(item, 'tipo_documento', default='Cedula de identidad'))
                self._field('País emisor', _valor(item, 'pais', 'pais_emisor'))
                self._field('Nacionalidad', _valor(item, 'nacionalidad'))
                self._field('Fecha nacimiento', _valor(item, 'fecha_nacimiento'))
                self._field('Correo', _valor(item, 'correo'))

            if tipo == 'denegado':
                ui.separator().style('margin: 12px 0;')
                self._field('Entidad que rechazó', _rechazo_por(item))
                motivo = _valor(item, 'motivo_rechazo', 'observacion_rechazo', default='Revisar validación PDI/SAG.')
                self._field('Motivo', motivo)

            if tipo == 'espera':
                with ui.row().classes('w-full justify-end').style('margin-top:14px;'):
                    ui.button(
                        'Marcar como pasó el país',
                        icon='check_circle',
                        on_click=lambda c=codigo: self._marcar_paso(c),
                    ).props('unelevated').style('''
                        background:#059669;
                        color:white;
                        border-radius:10px;
                        font-weight:800;
                    ''')
            else:
                ui.label(f'Estado interno: {estado}').style('font-size:11px; color:#94A3B8; margin-top:10px;')

    def _field(self, label: str, value: str) -> None:
        with ui.column().style('gap:2px;'):
            ui.label(label).classes('field-label')
            ui.label(value).classes('field-value')

    def _marcar_paso(self, codigo: str) -> None:
        try:
            marcar_paso_pais(codigo)
        except AduaneroApiError as exc:
            ui.notify(str(exc), color='negative')
            return
        ui.notify('Trámite marcado como pasó el país', color='positive')
        self.cargar_datos()

    def render(self) -> None:
        ui.add_head_html('<style>' + CSS + '</style>')

        with ui.column().style('width:100%; max-width:1180px; margin:0 auto; padding:28px; gap:20px;'):
            with ui.column().classes('header-card w-full'):
                with ui.row().classes('w-full justify-between items-start'):
                    with ui.column().style('gap:4px;'):
                        ui.label('Panel Web Aduanero').style('font-size:30px; font-weight:900;')
                        ui.label('Control final de viajeros aprobados, denegados e historial del paso fronterizo.').style('font-size:14px; opacity:.9;')
                        ui.label(f'API conectada: {API_BASE_URL}').style('font-size:12px; opacity:.8; margin-top:8px;')
                    ui.button('Actualizar', icon='refresh', on_click=lambda: self.cargar_datos(notify=True)).props('outline color=white')

            self.error_label = ui.label('').classes('error-box w-full')
            self.error_label.set_visibility(False)

            with ui.row().classes('w-full').style('gap:14px;'):
                self.kpi_espera = self._metric('En espera', '0', '#059669')
                self.kpi_denegados = self._metric('Denegados', '0', '#DC2626')
                self.kpi_historial = self._metric('Historial', '0', '#4F46E5')

            self.status_label = ui.label('Última actualización: pendiente').style('font-size:12px; color:#64748B; font-weight:700;')

            with ui.tabs().classes('w-full') as tabs:
                espera_tab = ui.tab('En espera', icon='hourglass_top')
                denegados_tab = ui.tab('Denegados', icon='block')
                historial_tab = ui.tab('Historial', icon='history')

            with ui.tab_panels(tabs, value=espera_tab).classes('w-full'):
                with ui.tab_panel(espera_tab):
                    self.contenedor_espera = ui.column().classes('w-full').style('gap:14px;')
                with ui.tab_panel(denegados_tab):
                    self.contenedor_denegados = ui.column().classes('w-full').style('gap:14px;')
                with ui.tab_panel(historial_tab):
                    self.contenedor_historial = ui.column().classes('w-full').style('gap:14px;')

        ui.timer(0.2, lambda: self.cargar_datos(), once=True)

    def _metric(self, title: str, value: str, color: str) -> ui.label:
        with ui.card().classes('metric-card').style('flex:1; min-width:160px;'):
            ui.label(title).style('font-size:12px; color:#64748B; font-weight:800; text-transform:uppercase;')
            label = ui.label(value).style(f'font-size:32px; color:{color}; font-weight:900;')
        return label


@ui.page('/')
def index():
    panel = AduaneroPanel()
    panel.render()


@ui.page('/health')
def local_health():
    try:
        api_health = health()
        ui.label('Panel web aduanero OK').style('font-weight:900; color:#059669;')
        ui.json_editor({'content': {'json': {'panel': 'ok', 'api': api_health}}})
    except Exception as exc:
        ui.label(f'Panel activo, pero API no responde: {exc}').style('font-weight:900; color:#DC2626;')


if __name__ in {'__main__', '__mp_main__'}:
    ui.run(
        host=os.getenv('APP_HOST', APP_HOST),
        port=int(os.getenv('PORT', APP_PORT)),
        reload=os.getenv('NICEGUI_RELOAD', 'false').lower() == 'true',
        title='Panel Web Aduanero',
    )