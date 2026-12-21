"""
ZORIA Dashboard - Analizador de Impedancia
Refactorizado 100% según patrón dash-plantilla VOLT Bootstrap 5
"""
from dash import html, Input, Output, State, ctx, register_page, dcc, dash_table
import dash
from dash.exceptions import PreventUpdate
from dash import no_update as NOUPDATE
from dash_spa.components import Alert, SPA_ALERT, Notyf, SPA_NOTIFY
import plotly.graph_objs as go
import numpy as np
from datetime import datetime
import threading
import queue
import time
import serial.tools.list_ports
import logging
import builtins
import base64
import io
import pandas as pd

from zoria.lib import (
    ADMX2001, DisplayMode, SweepType, SweepScale, ImpedanceRange,
    ValidationError, ConnectionError as ADMX2001ConnectionError
)
from zoria.lib.utils import (
    clean_response_line,
    get_preferred_usb_serial_ports,
    is_likely_admx_port,
)
from zoria.lib.design_tokens import get_theme as get_design_theme, create_empty_figure
from zoria.lib.i18n import t as i18n_t, use_lang
from zoria.pages.common.sidebar import status_label

# Importar componentes comunes compartidos
from zoria.pages.common.sidebar import sideBar
from zoria.pages.common.mobile_nav import mobileNavBar
from zoria.pages.common.footer import footer
from zoria.pages.common.floating_terminal_button import floating_terminal_button

# Importar estado global del dispositivo
from zoria.lib.device_state import device_state

# ==================== CONFIGURACIÓN GLOBAL ====================

# Logger
logger = logging.getLogger(__name__)

# Timestamp de inicio de la aplicación (para evitar errores prematuros)
APP_START_TIME = time.time()

# Variables globales para el estado del sistema
# NOTA: 'device' e 'is_connected' locales están obsoletas - usar device_state global
# device = None  # OBSOLETO - usar device_state.device
# is_connected = threading.Event()  # OBSOLETO - usar device_state.is_connected
measurement_thread = None
stop_measurement = threading.Event()
sweep_thread = None
stop_sweep = threading.Event()

# Colas para comunicación entre threads
measurement_queue = queue.Queue()
sweep_queue = queue.Queue()


def _drain_sweep_queue() -> None:
    """Vacía los mensajes pendientes del barrido."""
    while True:
        try:
            sweep_queue.get_nowait()
        except queue.Empty:
            return


# Datos globales
measurement_data = {'timestamp': [], 'value1': [], 'value2': []}
sweep_data = {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': [], 'scale': 'log'}

# Estado del progreso del sweep
sweep_progress = 0
sweep_completed_successfully = False

# Variables para detectar sweeps "abandonados" (sin actualizaciones)
last_sweep_point_count = 0
intervals_without_new_points = 0
MAX_INTERVALS_WITHOUT_DATA = 300  # 30 segundos @ 100ms por interval
last_sweep_plot_time = 0.0
SWEEP_PLOT_MIN_INTERVAL_S = 0.25  # Máx. ~4 fps en streaming (reduce carga I/O)
_sweep_plot_lock = threading.Lock()

# Configuración de medición
measurement_config = {
    'display_mode': 6,
    'frequency': 1000,
    'average': 1,
    'mdelay': -1,
    'tdelay': 0,
    'magnitude': 'auto'
}

# Prints seguros: stdout puede cerrarse con reloader/background (BrokenPipeError)


def _is_broken_pipe(exc):
    """Cliente desconectado (EPIPE), incluyendo excepciones encadenadas."""
    import errno

    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if isinstance(exc, BrokenPipeError):
            return True
        if isinstance(exc, OSError) and getattr(exc, "errno", None) in (errno.EPIPE, 32):
            return True
        exc = getattr(exc, "__cause__", None) or getattr(exc, "__context__", None)
    return False


def _normalize_sweep_data(data):
    """Garantiza estructura de listas para sweep-data-store (session/local)."""
    keys = ('param', 'z_real', 'z_imag', 'z_mag', 'phase')
    empty = {k: [] for k in keys}
    if not isinstance(data, dict):
        return empty.copy()
    out = {}
    for key in keys:
        val = data.get(key)
        if isinstance(val, (list, tuple)):
            out[key] = list(val)
        elif val is None:
            out[key] = []
        else:
            try:
                out[key] = list(val)
            except TypeError:
                out[key] = []
    return out


def _format_frequency_hz(freq):
    """Formatea frecuencia en Hz/kHz/MHz para la UI de barrido."""
    if freq is None:
        return '—'
    try:
        value = float(freq)
    except (TypeError, ValueError):
        return '—'
    if value >= 1_000_000:
        return f'{value / 1_000_000:.3g} MHz'
    if value >= 1_000:
        return f'{value / 1_000:.3g} kHz'
    return f'{value:.4g} Hz'


def _sweep_freq_info(current_data, current_idx=None, total=None):
    """Texto compacto: frecuencia actual · punto n/total."""
    params = (current_data or {}).get('param') or []
    if params:
        freq_str = _format_frequency_hz(params[-1])
        point_n = current_idx if current_idx and current_idx > 0 else len(params)
        if total and total > 0:
            return f'{freq_str} · {point_n}/{total}'
        return f'{freq_str} · {point_n} pts'
    if total and total > 0:
        return i18n_t('dash.status.starting')
    return ''


def _sweep_panel_style(visible):
    return {'display': 'block'} if visible else {'display': 'none'}


def detect_admx2001_ports():
    """Detecta puertos que podrían ser el dispositivo ADMX2001"""
    try:
        return [
            port for port in get_preferred_usb_serial_ports()
            if is_likely_admx_port(port)
        ]
    except Exception as e:
        logger.warning(f"Error detectando puertos ADMX2001: {e}")
        return []

def _build_sweep_figures(dataset, negative_phase, theme):
    """Único punto de creación de figuras Bode/Nyquist (thread-safe)."""
    dataset = _normalize_sweep_data(dataset)
    theme = _resolve_theme_name(theme)
    if not dataset['param']:
        empty = create_empty_figure(theme=theme)
        return empty, empty
    try:
        with _sweep_plot_lock:
            return (
                create_bode_plot_from_dataset(dataset, negative_phase, theme),
                create_nyquist_plot_from_dataset(dataset, theme),
            )
    except (BrokenPipeError, OSError) as exc:
        if not _is_broken_pipe(exc):
            raise
        empty = create_empty_figure(theme=theme)
        return empty, empty


def _is_sweep_streaming_live():
    """True mientras el worker o el buffer de streaming del barrido están activos."""
    return device_state.is_sweep_in_progress() or (sweep_thread and sweep_thread.is_alive())


def _resolve_theme_name(theme):
    """Normaliza theme-store a 'dark' o 'light'."""
    if theme in ('light', 'dark'):
        return theme
    if isinstance(theme, str):
        lowered = theme.strip().lower()
        if lowered in ('light', 'dark'):
            return lowered
    return 'dark'


def _normalize_freq_scale(scale):
    """Normaliza escala de frecuencia del barrido ('linear' | 'log')."""
    if scale in ('linear', 2, '2'):
        return 'linear'
    return 'log'


def _bode_freq_xaxis_config(freq_scale='log', theme='dark', title=None):
    """Configuración del eje X de Bode según escala lineal o logarítmica."""
    theme = _resolve_theme_name(theme)
    t = get_design_theme(theme)
    xtype = 'linear' if _normalize_freq_scale(freq_scale) == 'linear' else 'log'
    cfg = dict(
        title=title or i18n_t('chart.freq_hz'),
        type=xtype,
        autorange=True,
        showgrid=True,
        gridcolor=t['chart_grid'],
        linecolor=t['chart_text'],
        tickcolor=t['chart_text'],
        tickfont=dict(color=t['chart_text']),
        title_font=dict(color=t['chart_text']),
    )
    if xtype == 'log':
        cfg['tickvals'] = [0.2, 1, 10, 100, 1e3, 1e4, 1e5, 1e6, 1e7]
        cfg['ticktext'] = ["0.2", "1", "10", "100", "1k", "10k", "100k", "1M", "10M"]
    return cfg


def create_bode_plot(param, z_mag, phase, negative_phase=False, theme='dark', freq_scale='log'):
    """Crea el diagrama de Bode"""
    theme = _resolve_theme_name(theme)
    t = get_design_theme(theme)
    
    if not param or not z_mag or len(param) == 0 or len(z_mag) == 0:
        return create_empty_figure(i18n_t('dash.empty_bode'), theme)

    fig = go.Figure()

    # Si todos los puntos pertenecen a una misma frecuencia fija, tratarlo como
    # una secuencia de triggers/mediciones repetidas para que el eje X sea útil.
    fixed_frequency_mode = False
    fixed_frequency_hz = None
    x_values = param
    xaxis_title = i18n_t('chart.freq_hz')
    plot_freq_scale = _normalize_freq_scale(freq_scale)

    if len(param) > 1:
        try:
            first_freq = float(param[0])
            fixed_frequency_mode = all(abs(float(p) - first_freq) < 1e-9 for p in param)
            if fixed_frequency_mode:
                fixed_frequency_hz = first_freq
                x_values = list(range(1, len(param) + 1))
                xaxis_title = i18n_t('chart.trigger_num')
                plot_freq_scale = 'linear'
        except Exception:
            fixed_frequency_mode = False

    # Magnitud - asegurar valores positivos para log
    mag_db = [20 * np.log10(max(z, 1e-12)) for z in z_mag]

    _lbl_freq = i18n_t('chart.hover_freq')
    _lbl_zmag = i18n_t('chart.hover_z_mag')
    _lbl_phase = i18n_t('chart.hover_phase')
    _lbl_trig = i18n_t('chart.hover_trigger')
    _lbl_fixed = i18n_t('chart.hover_fixed_freq')
    mag_hover = f'<b>{_lbl_freq}:</b> %{{x:.2f}} Hz<br><b>{_lbl_zmag}:</b> %{{y:.2f}} dB<extra></extra>'
    phase_hover = f'<b>{_lbl_freq}:</b> %{{x:.2f}} Hz<br><b>{_lbl_phase}:</b> %{{y:.2f}}°<extra></extra>'
    if fixed_frequency_mode and fixed_frequency_hz is not None:
        mag_hover = (
            f'<b>{_lbl_trig}:</b> %{{x}}<br><b>{_lbl_fixed}:</b> {fixed_frequency_hz:.2f} Hz'
            f'<br><b>{_lbl_zmag}:</b> %{{y:.2f}} dB<extra></extra>'
        )
        phase_hover = (
            f'<b>{_lbl_trig}:</b> %{{x}}<br><b>{_lbl_fixed}:</b> {fixed_frequency_hz:.2f} Hz'
            f'<br><b>{_lbl_phase}:</b> %{{y:.2f}}°<extra></extra>'
        )

    fig.add_trace(go.Scatter(
        x=x_values,
        y=mag_db,
        mode='lines+markers',
        name=i18n_t('chart.z_mag_db'),
        line=dict(color=t['chart_magnitude'], width=2),
        marker=dict(size=4, color=t['chart_magnitude']),
        yaxis="y1",
        hovertemplate=mag_hover
    ))

    # Fase - aplicar signo según configuración del checkbox
    if phase and len(phase) > 0:
        # Si negative_phase=True, usar fase negativa; si False, usar fase positiva
        phase_deg = [-np.degrees(p) if negative_phase else np.degrees(p) for p in phase]
        fig.add_trace(go.Scatter(
            x=x_values,
            y=phase_deg,
            mode='lines+markers',
            name=i18n_t('chart.phase_deg'),
            line=dict(color=t['chart_phase'], width=2),
            marker=dict(size=4, color=t['chart_phase']),
            yaxis="y2",
            hovertemplate=phase_hover
        ))

    xaxis_cfg = _bode_freq_xaxis_config(plot_freq_scale, theme, title=xaxis_title)

    fig.update_layout(
        title=i18n_t('chart.bode_title'),
        xaxis=xaxis_cfg,
        yaxis=dict(
            title=i18n_t('chart.z_mag_db'),
            color=t['chart_magnitude'],
            autorange=True,
            showgrid=True,
            gridcolor=t['chart_grid'],
            zerolinecolor=t['chart_grid'],
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        yaxis2=dict(
            title=i18n_t('chart.phase_deg'),
            color=t['chart_phase'],
            overlaying="y",
            side="right",
            autorange=True,
            showgrid=False,
            zeroline=False,
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        height=500,
        plot_bgcolor=t['chart_bg'],
        paper_bgcolor=t['chart_bg'],
        font=dict(color=t['text_primary'], size=14, family="Fira Sans, Arial, sans-serif"),
        title_font=dict(color=t['text_primary'], size=18),
        showlegend=True,
        # Abajo: arriba chocaba con el eje de fase, y en móvil con el título
        legend=dict(orientation="h", x=0.5, xanchor="center", yref="container", y=0.01,
                    yanchor="bottom", bgcolor="rgba(0,0,0,0)"),
        margin=dict(b=110),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor=t['chart_bg'],
            bordercolor=t['chart_text'],
            font=dict(color=t['chart_text'])
        )
    )

    return fig

def create_nyquist_plot(z_real, z_imag, freq=None, theme='dark'):
    """Crea el diagrama de Nyquist"""
    theme = _resolve_theme_name(theme)
    t = get_design_theme(theme)
    
    if not z_real or not z_imag or len(z_real) == 0 or len(z_imag) == 0:
        return create_empty_figure(i18n_t('dash.empty_nyquist'), theme)

    fig = go.Figure()

    # Preparar datos para el gráfico - FORMATO ESTÁNDAR DE NYQUIST
    # Eje X = Z' (parte real) - horizontal
    # Eje Y = -Z'' (parte imaginaria negativa) - vertical
    x_data = z_real  # Z' en eje X (horizontal)
    y_data = [-z for z in z_imag]  # -Z'' en eje Y (vertical)

    # Crear colormap basado en frecuencia si está disponible
    if freq and len(freq) == len(z_real):
        # Usar escala logarítmica de frecuencia para el color
        import numpy as np
        freq_log = np.log10(freq)
        
        # Crear texto personalizado para hover
        _lbl_freq = i18n_t('chart.hover_freq')
        _lbl_zr = i18n_t('chart.hover_z_real')
        _lbl_zi = i18n_t('chart.hover_z_imag_neg')
        hover_text = [
            f'{_lbl_freq}: {f:.2f} Hz<br>{_lbl_zr}: {zr:.2f} Ω<br>{_lbl_zi}: {-zi:.2f} Ω'
            for f, zr, zi in zip(freq, z_real, z_imag)
        ]
        
        fig.add_trace(go.Scatter(
            x=x_data,
            y=y_data,
            mode='lines+markers',
            name=i18n_t('chart.impedance'),
            line=dict(width=2),
            marker=dict(
                size=8,
                color=freq_log,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(
                    title=dict(text=i18n_t('chart.log10f_hz'), side='right'),
                    thickness=15,
                    len=0.7
                )
            ),
            text=hover_text,
            hovertemplate='%{text}<extra></extra>'
        ))
    else:
        # Sin información de frecuencia, usar colores fijos
        _lbl_zr = i18n_t('chart.hover_z_real')
        _lbl_zi = i18n_t('chart.hover_z_imag_neg')
        fig.add_trace(go.Scatter(
            x=x_data,
            y=y_data,
            mode='lines+markers',
            name=i18n_t('chart.impedance'),
            line=dict(color=t['chart_nyquist'], width=2),
            marker=dict(size=6, color=t['chart_nyquist']),
            hovertemplate=f'{_lbl_zr}: %{{x:.2f}} Ω<br>{_lbl_zi}: %{{y:.2f}} Ω<extra></extra>'
        ))

    fig.update_layout(
        title=i18n_t('chart.nyquist_title'),
        xaxis=dict(
            title=i18n_t('chart.z_real_ohm'),
            showgrid=True,
            zeroline=True,
            autorange=True,
            gridcolor=t['chart_grid'],
            zerolinecolor=t['chart_grid'],
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        yaxis=dict(
            title=i18n_t('chart.z_imag_neg_ohm'),
            showgrid=True,
            zeroline=True,
            autorange=True,
            gridcolor=t['chart_grid'],
            zerolinecolor=t['chart_grid'],
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        height=500,
        width=None,
        showlegend=True,
        autosize=True,
        margin=dict(l=60, r=60, t=60, b=60),
        plot_bgcolor=t['chart_bg'],
        paper_bgcolor=t['chart_bg'],
        font=dict(color=t['text_primary'], size=14, family="Fira Sans, Arial, sans-serif"),
        title_font=dict(color=t['text_primary'], size=18),
        hovermode="closest",
        hoverlabel=dict(
            bgcolor=t['chart_bg'],
            bordercolor=t['chart_text'],
            font=dict(color=t['chart_text'])
        )
    )

    return fig


def _get_trigger_plot_palette(theme='dark'):
    """Paleta de colores para superponer múltiples barridos trigger."""
    t = get_design_theme(theme)
    return t['chart_trigger_palette']


def create_bode_plot_from_dataset(dataset, negative_phase=False, theme='dark'):
    """Genera Bode desde el store, soportando overlays para Trigger 1..N."""
    theme = _resolve_theme_name(theme)
    if not dataset or len(dataset.get('param', [])) == 0:
        return create_empty_figure(i18n_t('dash.empty_bode'), theme)

    freq_scale = dataset.get('scale', 'log')
    runs = dataset.get('runs') or []
    if len(runs) <= 1:
        return create_bode_plot(
            dataset['param'],
            dataset['z_mag'],
            dataset['phase'],
            negative_phase,
            theme,
            freq_scale=freq_scale,
        )

    t = get_design_theme(theme)
    colors = _get_trigger_plot_palette(theme)
    fig = go.Figure()

    _lbl_freq = i18n_t('chart.hover_freq')
    _lbl_zmag = i18n_t('chart.hover_z_mag')
    _lbl_phase = i18n_t('chart.hover_phase')

    for idx, run in enumerate(runs, start=1):
        freq = run.get('param', [])
        z_mag = run.get('z_mag', [])
        phase = run.get('phase', [])
        if not freq or not z_mag:
            continue

        color = colors[(idx - 1) % len(colors)]
        mag_db = [20 * np.log10(max(z, 1e-12)) for z in z_mag]
        phase_deg = [-np.degrees(p) if negative_phase else np.degrees(p) for p in phase]
        run_label = i18n_t('chart.trigger_label').replace('{n}', str(run.get('run_index', idx)))

        fig.add_trace(go.Scatter(
            x=freq,
            y=mag_db,
            mode='lines+markers',
            name=f"{run_label} |Z|",
            line=dict(color=color, width=2),
            marker=dict(size=4, color=color),
            yaxis='y1',
            legendgroup=run_label,
            hovertemplate=f'<b>{run_label}</b><br><b>{_lbl_freq}:</b> %{{x:.2f}} Hz<br><b>{_lbl_zmag}:</b> %{{y:.2f}} dB<extra></extra>'
        ))

        if phase:
            fig.add_trace(go.Scatter(
                x=freq,
                y=phase_deg,
                mode='lines+markers',
                name=i18n_t('chart.trigger_phase').replace('{n}', str(run.get('run_index', idx))) if phase else '',
                line=dict(color=color, width=1.5, dash='dot'),
                marker=dict(size=3, color=color),
                yaxis='y2',
                legendgroup=run_label,
                hovertemplate=f'<b>{run_label}</b><br><b>{_lbl_freq}:</b> %{{x:.2f}} Hz<br><b>{_lbl_phase}:</b> %{{y:.2f}}°<extra></extra>'
            ))

    fig.update_layout(
        title=i18n_t('chart.bode_title'),
        xaxis=_bode_freq_xaxis_config(freq_scale, theme),
        yaxis=dict(
            title=i18n_t('chart.z_mag_db'),
            autorange=True,
            showgrid=True,
            gridcolor=t['chart_grid'],
            zerolinecolor=t['chart_grid'],
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        yaxis2=dict(
            title=i18n_t('chart.phase_deg'),
            overlaying="y",
            side="right",
            autorange=True,
            showgrid=False,
            zeroline=False,
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        height=500,
        plot_bgcolor=t['chart_bg'],
        paper_bgcolor=t['chart_bg'],
        font=dict(color=t['text_primary'], size=14, family="Fira Sans, Arial, sans-serif"),
        title_font=dict(color=t['text_primary'], size=18),
        showlegend=True,
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor=t['chart_bg'],
            bordercolor=t['chart_text'],
            font=dict(color=t['chart_text'])
        )
    )
    return fig


def create_nyquist_plot_from_dataset(dataset, theme='dark'):
    """Genera Nyquist desde el store, soportando overlays para Trigger 1..N."""
    theme = _resolve_theme_name(theme)
    if not dataset or len(dataset.get('param', [])) == 0:
        return create_empty_figure(i18n_t('dash.empty_nyquist'), theme)

    runs = dataset.get('runs') or []
    if len(runs) <= 1:
        return create_nyquist_plot(dataset['z_real'], dataset['z_imag'], dataset['param'], theme)

    t = get_design_theme(theme)
    colors = _get_trigger_plot_palette(theme)
    fig = go.Figure()

    _lbl_freq = i18n_t('chart.hover_freq')
    _lbl_zr = i18n_t('chart.hover_z_real')
    _lbl_zi = i18n_t('chart.hover_z_imag_neg')

    for idx, run in enumerate(runs, start=1):
        freq = run.get('param', [])
        z_real = run.get('z_real', [])
        z_imag = run.get('z_imag', [])
        if not z_real or not z_imag:
            continue

        color = colors[(idx - 1) % len(colors)]
        run_label = i18n_t('chart.trigger_label').replace('{n}', str(run.get('run_index', idx)))
        hover_text = [
            f'{run_label}<br>{_lbl_freq}: {f:.2f} Hz<br>{_lbl_zr}: {zr:.2f} Ω<br>{_lbl_zi}: {-zi:.2f} Ω'
            for f, zr, zi in zip(freq, z_real, z_imag)
        ]

        fig.add_trace(go.Scatter(
            x=z_real,
            y=[-z for z in z_imag],
            mode='lines+markers',
            name=run_label,
            line=dict(color=color, width=2),
            marker=dict(size=5, color=color),
            text=hover_text,
            hovertemplate='%{text}<extra></extra>'
        ))

    fig.update_layout(
        title=i18n_t('chart.nyquist_title'),
        xaxis=dict(
            title=i18n_t('chart.z_real_ohm'),
            showgrid=True,
            zeroline=True,
            autorange=True,
            gridcolor=t['chart_grid'],
            zerolinecolor=t['chart_grid'],
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        yaxis=dict(
            title=i18n_t('chart.z_imag_neg_ohm'),
            showgrid=True,
            zeroline=True,
            autorange=True,
            gridcolor=t['chart_grid'],
            zerolinecolor=t['chart_grid'],
            linecolor=t['chart_text'],
            tickcolor=t['chart_text'],
            tickfont=dict(color=t['chart_text']),
            title_font=dict(color=t['chart_text'])
        ),
        height=500,
        width=None,
        showlegend=True,
        autosize=True,
        margin=dict(l=60, r=60, t=60, b=60),
        plot_bgcolor=t['chart_bg'],
        paper_bgcolor=t['chart_bg'],
        font=dict(color=t['text_primary'], size=14, family="Fira Sans, Arial, sans-serif"),
        title_font=dict(color=t['text_primary'], size=18),
        hovermode="closest",
        hoverlabel=dict(
            bgcolor=t['chart_bg'],
            bordercolor=t['chart_text'],
            font=dict(color=t['chart_text'])
        )
    )
    return fig

# ==================== WORKERS ====================

def measurement_worker(config):
    """Worker para mediciones continuas"""
    global measurement_data

    try:
        display_mode = config['display_mode']
        frequency = config['frequency']
        mdelay = config['mdelay']
        tdelay = config['tdelay']
        magnitude = config['magnitude']

        while not stop_measurement.is_set():
            if device_state.device and device_state.is_connected:
                if not device_state.is_owner_allowed('dashboard_measurement'):
                    time.sleep(0.25)
                    continue
                if not device_state._operation_lock.acquire(blocking=False):
                    time.sleep(0.15)
                    continue
                device_state._operation_lock_owner = 'dashboard_measurement'
                try:
                    # Configurar medición
                    device_state.device.set_display_mode(display_mode)
                    device_state.device.set_frequency(frequency)
                    if mdelay >= 0:
                        device_state.device.set_mdelay(mdelay)
                    if tdelay >= 0:
                        device_state.device.set_trigger_delay(tdelay)
                    if magnitude and magnitude != 'auto':
                        # Convertir a float si es string
                        mag_value = float(magnitude) if isinstance(magnitude, str) else magnitude
                        device_state.device.set_magnitude(mag_value)

                    # Realizar medición
                    measurement = device_state.device.measure()

                    # Procesar resultado
                    timestamp = datetime.now()
                    value1 = measurement[0] if len(measurement) > 0 else 0
                    value2 = measurement[1] if len(measurement) > 1 else 0

                    # Agregar a datos
                    measurement_data['timestamp'].append(timestamp)
                    measurement_data['value1'].append(value1)
                    measurement_data['value2'].append(value2)

                    # Mantener solo los últimos 100 puntos
                    if len(measurement_data['timestamp']) > 100:
                        measurement_data['timestamp'] = measurement_data['timestamp'][-100:]
                        measurement_data['value1'] = measurement_data['value1'][-100:]
                        measurement_data['value2'] = measurement_data['value2'][-100:]

                    # Enviar actualización
                    measurement_queue.put({
                        'timestamp': timestamp,
                        'value1': value1,
                        'value2': value2
                    })

                except Exception as e:
                    logger.warning(f"Error en medición: {e}")
                    measurement_queue.put({'error': True, 'message': str(e)})
                finally:
                    device_state._operation_lock_owner = None
                    device_state._operation_lock.release()

            time.sleep(0.1)  # 100ms entre mediciones

    except Exception as e:
        logger.warning(f"Error en measurement worker: {e}")
        measurement_queue.put({'error': True, 'message': str(e)})

def _normalize_gain_channel(value, default=0):
    """Normaliza ganancia de canal ADMX2001 (0-3)."""
    try:
        g = int(value)
    except (TypeError, ValueError):
        g = default
    return max(0, min(3, g))


def _apply_sweep_gain_fixed(config):
    """Aplica ganancia manual fija desde la UI; no autorange ni tabla por |Z|."""
    if not device_state.device or not config:
        return
    ch0 = _normalize_gain_channel(config.get('ch0_gain'), 0)
    ch1 = _normalize_gain_channel(config.get('ch1_gain'), 0)
    try:
        device_state.device.set_gain_manual(ch0, ch1)
        logger.debug(f"Ganancia fija aplicada: CH0={ch0}, CH1={ch1} (sin cambios durante el barrido)")
    except Exception as e:
        logger.warning(f"Error aplicando ganancia fija: {e}")


def sweep_worker(config):
    """Worker para barridos de frecuencia"""
    global sweep_data
    sweep_phase = 'init'

    if not device_state.is_owner_allowed('dashboard_sweep'):
        session = device_state.get_exclusive_session() or 'sesión exclusiva'
        sweep_queue.put({
            'error': True,
            'message': f'Barrido cancelado: puerto reservado ({session}).',
            'phase': 'init',
        })
        return

    # Adquirir lock para operaciones exclusivas con el dispositivo
    if not device_state._operation_lock.acquire(timeout=5.0):
        sweep_queue.put({
            'error': True,
            'message': 'No se pudo iniciar el barrido: dispositivo ocupado.',
            'phase': 'init',
        })
        return
    device_state._operation_lock_owner = 'dashboard_sweep'

    try:
        sweep_phase = 'config'
        # Extraer parámetros de la configuración recibida
        start = config['start']
        end = config['end']
        points = config['points']
        scale = config['scale']
        display_mode = config['display_mode']
        trigger_enabled = bool(config.get('trigger_enabled'))
        trigger_count_raw = config.get('trigger_count')
        trigger_count = int(trigger_count_raw) if trigger_count_raw is not None else int(points or 1)
        average = config.get('average', 1)
        mdelay = config['mdelay']
        tdelay = config['tdelay']
        magnitude = config.get('magnitude', 0.2)  # Valor por defecto 0.2V (menor saturación)
        configured_magnitude = None
        total_stream_points = points * trigger_count if trigger_enabled else points

        # OPTIMIZACIÓN: evitar heredar delays lentos de operaciones previas (p.ej. calibración)
        # Si UI envía -1 (auto/no cambiar), usar 0 ms para barridos rápidos.
        effective_mdelay = 0 if mdelay is None or mdelay < 0 else mdelay
        effective_tdelay = 0 if tdelay is None or tdelay < 0 else tdelay
        effective_average = 1 if average is None or average < 1 else int(average)
        
        logger.debug(f"WORKER INICIADO - Configuración recibida:")
        logger.debug(f"   - Start: {start} Hz, End: {end} Hz")
        logger.debug(f"   - Puntos: {points}, Escala: {scale}")
        logger.debug(f"   - Trigger habilitado: {trigger_enabled}")
        logger.debug(f"   - Trigger count: {trigger_count}")
        logger.debug(f"   - Display Mode: {display_mode}, Average: {average} (efectivo {effective_average}), MDelay: {mdelay} (efectivo {effective_mdelay}), TDelay: {tdelay} (efectivo {effective_tdelay})")
        logger.debug(f"   - Magnitud: {magnitude} V")

        # Resetear datos
        global sweep_data
        sweep_data = {
            'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': [],
            'scale': scale,
        }

        # === INICIAR STREAMING DEL SWEEP ===
        # Limpiar buffer de streaming antes de iniciar
        device_state.clear_sweep_buffer()
        device_state.start_sweep_streaming(total_stream_points)
        logger.debug(f"Streaming iniciado para {total_stream_points} puntos - buffer limpio")

        # Configurar dispositivo para barrido
        if device_state.device:
            from zoria.lib.enums import SweepType, SweepScale
            import numpy as np

            # Configurar display mode PRIMERO (modo 6 = R, X coordenadas rectangulares)
            try:
                # Convertir display_mode a entero si viene como string
                display_mode_int = int(display_mode) if isinstance(display_mode, str) else display_mode
                logger.debug(f"Configurando display mode: {display_mode_int} (R-X)")
                device_state.device.set_display_mode(display_mode_int)
            except Exception as e:
                logger.warning(f"Error configurando display mode: {e}")

            _apply_sweep_gain_fixed(config)

            # Configurar average para velocidad de sweep (evita heredar average=200 de calibración)
            try:
                logger.debug(f"Configurando average efectivo: {effective_average}")
                device_state.device.send_command(f"average {effective_average}")
            except Exception as e:
                logger.warning(f"Error configurando average: {e}")

            # Configurar delays ANTES del sweep
            try:
                logger.debug(f"Configurando measurement delay efectivo: {effective_mdelay} ms")
                device_state.device.set_mdelay(effective_mdelay)
                time.sleep(0.0005)  # Esperar 0.5ms para estabilización del delay
                logger.debug(f"Configurando trigger delay efectivo: {effective_tdelay} ms")
                device_state.device.set_trigger_delay(effective_tdelay)
            except Exception as e:
                logger.warning(f"Error configurando delays: {e}")

            # Configurar magnitud ANTES del sweep
            if magnitude and magnitude != 'auto':
                try:
                    configured_magnitude = float(magnitude) if isinstance(magnitude, str) else float(magnitude)
                    logger.debug(f"Configurando magnitud: {configured_magnitude} V")
                    device_state.device.set_magnitude(configured_magnitude)
                except Exception as e:
                    logger.warning(f"Error configurando magnitud: {e}")

            # Convertir escala
            sweep_scale = SweepScale.LOG if scale == 'log' else SweepScale.LINEAR
            def execute_frequency_sweep_once(run_index=1, total_runs=1):
                nonlocal configured_magnitude, sweep_phase

                from zoria.lib.utils import estimate_sweep_time, max_points_per_segment

                # SEGMENTACIÓN DINÁMICA: el tamaño máximo de segmento depende de la
                # frecuencia más baja del rango para evitar timeouts a bajas frecuencias.
                BASE_MAX_SEG = max_points_per_segment(start)

                if points <= BASE_MAX_SEG:
                    logger.debug(f"Barrido simple: {points} puntos")
                    segments = [(start, end, points)]
                else:
                    num_segments = (points + BASE_MAX_SEG - 1) // BASE_MAX_SEG
                    logger.debug(f"Barrido segmentado: {points} pts → {num_segments} segmentos (máx {BASE_MAX_SEG} pts/seg)")

                    if scale == 'log':
                        all_freqs = np.logspace(np.log10(start), np.log10(end), points)
                    else:
                        all_freqs = np.linspace(start, end, points)

                    segments = []
                    for i in range(num_segments):
                        seg_start_idx = i * BASE_MAX_SEG
                        seg_end_idx   = min((i + 1) * BASE_MAX_SEG, points)
                        seg_points    = seg_end_idx - seg_start_idx
                        seg_start_freq = float(all_freqs[seg_start_idx])
                        seg_end_freq   = float(all_freqs[seg_end_idx - 1])

                        # FIX: un segmento de 1 punto tiene start==end → ValidationError.
                        # Fusionarlo con el segmento anterior extendiéndolo 1 punto extra.
                        if seg_points == 1 and segments:
                            prev = segments[-1]
                            segments[-1] = (prev[0], seg_end_freq, prev[2] + 1)
                            logger.debug(f"  Seg {i+1}/{num_segments}: fusionado con seg {i} (1 pto suelto → +1 al anterior)")
                        else:
                            segments.append((seg_start_freq, seg_end_freq, seg_points))
                            logger.debug(f"  Seg {i+1}/{num_segments}: {seg_start_freq:.4g} Hz – {seg_end_freq:.4g} Hz ({seg_points} pts)")

                all_results = []
                for seg_idx, (seg_start, seg_end, seg_points) in enumerate(segments):
                    sweep_phase = 'acquisition'
                    if stop_sweep.is_set():
                        raise RuntimeError("Sweep cancelado por el usuario")

                    if total_runs > 1:
                        logger.debug(f"Trigger barrido {run_index}/{total_runs}")
                    if len(segments) > 1:
                        logger.debug(f"Ejecutando segmento {seg_idx+1}/{len(segments)}: {seg_start:.1f}-{seg_end:.1f} Hz, {seg_points} puntos")

                    logger.debug(f"CONFIGURANDO SWEEP:")
                    logger.debug(f"   Tipo: FREQUENCY")
                    logger.debug(f"   Start: {seg_start:.1f} Hz ({seg_start/1000:.3f} kHz)")
                    logger.debug(f"   End: {seg_end:.1f} Hz ({seg_end/1000:.3f} kHz)")
                    logger.debug(f"   Scale: {sweep_scale}")
                    logger.debug(f"   Count: {seg_points} puntos ← IMPORTANTE")

                    device_state.device.configure_sweep(
                        SweepType.FREQUENCY,
                        seg_start / 1000,
                        seg_end / 1000,
                        sweep_scale,
                        seg_points
                    )

                    logger.debug(f"Sweep configurado - esperando {seg_points} puntos")

                    # Timeout basado en tiempo real de adquisición por frecuencia
                    seg_time = estimate_sweep_time(
                        seg_start, seg_end, seg_points,
                        scale=scale,
                        average=effective_average,
                        mdelay=effective_mdelay,
                        tdelay=effective_tdelay
                    )
                    # Margen de seguridad: 3× el tiempo estimado + 60 s overhead mínimo
                    sweep_timeout = max(120, int(seg_time['total_seconds'] * 3) + 60)
                    logger.debug(f"  Timeout segmento: {sweep_timeout}s  "
                          f"(estimado={seg_time['human_readable']}, "
                          f"cuello botella={seg_time['bottleneck_freq']:.4g} Hz "
                          f"→ {seg_time['bottleneck_ms']:.0f} ms/pto)")

                    segment_start_point = sum(seg[2] for seg in segments[:seg_idx]) + ((run_index - 1) * points)

                    point_counter = [0]
                    last_valid_point = [None]  # Guarda el último punto válido recibido
                    seg_min_z_seen = [float('inf')]  # Mínimo |Z| visto en el segmento
                    partial_points_collected = []  # Puntos medidos antes de un fallo (para recuperación)

                    def process_point_realtime(point):
                        try:
                            freq_hz = point['sweep_value']
                            measurement = point['measurement']

                            if len(measurement) >= 2:
                                z_real = measurement[0]
                                z_imag = measurement[1]
                                z_mag = np.sqrt(z_real**2 + z_imag**2)
                                phase = np.arctan2(z_imag, z_real)
                                device_state.add_sweep_point(freq_hz, z_real, z_imag, z_mag, phase)

                                # Acumular puntos para recuperación parcial
                                partial_points_collected.append(point)

                                # Guardar el último punto válido para posible reintento
                                last_valid_point[0] = {
                                    'freq': freq_hz, 'z_real': z_real, 'z_imag': z_imag,
                                    'z_mag': z_mag, 'phase': phase
                                }

                                # Registrar el mínimo |Z| para ganancia/retry
                                if z_mag < seg_min_z_seen[0]:
                                    seg_min_z_seen[0] = z_mag

                                point_counter[0] += 1
                                if point_counter[0] % 10 == 0 or point_counter[0] == 1:
                                    logger.debug(f"[Real-time Callback] Punto {point_counter[0]} procesado y enviado al buffer")
                        except Exception as e:
                            logger.warning(f"Error procesando punto en tiempo real: {e}")

                    import threading

                    segment_results = None
                    acquisition_complete = threading.Event()
                    segment_exception = [None]

                    def acquire_segment():
                        nonlocal segment_results
                        try:
                            segment_results = device_state.device.perform_sweep(
                                timeout=sweep_timeout,
                                point_callback=process_point_realtime,
                                stop_event=stop_sweep
                            )
                        except Exception as e:
                            segment_exception[0] = e
                        finally:
                            acquisition_complete.set()

                    acq_thread = threading.Thread(target=acquire_segment, daemon=True)
                    acq_thread.start()
                    # Timeout en join para evitar bloqueo infinito si perform_sweep se cuelga
                    join_timeout = sweep_timeout + 30
                    acq_thread.join(timeout=join_timeout)

                    if acq_thread.is_alive():
                        # El thread no terminó en el tiempo esperado — forzar continuación
                        logger.warning(f"⚠️ Seg {seg_idx+1}: timeout de adquisición ({join_timeout}s). Omitiendo segmento.")
                        segment_results = []
                    elif segment_exception[0] is not None:
                        error_text = str(segment_exception[0]).lower()
                        is_saturation_error = ('saturat' in error_text) or ('measurement failed' in error_text)

                        if is_saturation_error:
                            # === RECUPERACIÓN DE PUNTOS FALTANTES ===
                            # Estrategia: conservar los puntos válidos ya medidos (NO rollback)
                            # e intentar recuperar solo los puntos que fallaron con un
                            # micro-sweep focalizado en las frecuencias que faltan.
                            # Doc oficial: el autorange solo aplica al primer punto del sweep;
                            # los N-1 puntos ya obtenidos son tan válidos como el hardware puede
                            # dar con esa configuración de ganancia.
                            completed = point_counter[0]
                            missing = seg_points - completed
                            error_kind = 'Saturación ADC' if 'saturat' in error_text else 'Fallo de medición'
                            logger.warning(
                                f"⚠️ {error_kind} en seg {seg_idx+1}: "
                                f"{completed}/{seg_points} pts obtenidos. "
                                f"Conservando {completed} pt(s) válido(s). "
                                f"Intentando recuperar {missing} pt(s) faltante(s)..."
                            )

                            # NO rollback — los puntos ya emitidos al buffer de streaming son
                            # datos reales del hardware y no deben descartarse.
                            recovered = []

                            if missing > 0:
                                # Calcular las frecuencias exactas que no se midieron
                                if sweep_scale == SweepScale.LOG:
                                    all_freqs_seg = np.logspace(
                                        np.log10(seg_start), np.log10(seg_end), seg_points
                                    )
                                else:
                                    all_freqs_seg = np.linspace(seg_start, seg_end, seg_points)

                                missing_freqs = all_freqs_seg[completed:].tolist()
                                _rch0 = _normalize_gain_channel(config.get('ch0_gain'), 0)
                                _rch1 = _normalize_gain_channel(config.get('ch1_gain'), 0)
                                gain_configs = [('fija', _rch0, _rch1)]

                                def run_recovery_sweep(
                                    window_start_hz,
                                    window_end_hz,
                                    window_points,
                                    gain_name,
                                    gain_ch0,
                                    gain_ch1,
                                    skip_first_point=False
                                ):
                                    if stop_sweep.is_set():
                                        return [], RuntimeError("Sweep cancelado por el usuario")
                                    try:
                                        device_state.device.set_gain_manual(
                                            _normalize_gain_channel(gain_ch0, 0),
                                            _normalize_gain_channel(gain_ch1, 0),
                                        )

                                        device_state.device.configure_sweep(
                                            SweepType.FREQUENCY,
                                            window_start_hz / 1000,
                                            window_end_hz / 1000,
                                            sweep_scale,
                                            window_points
                                        )

                                        _micro_pts = []
                                        _micro_exc = [None]
                                        _skip_first = [skip_first_point]

                                        def micro_cb(
                                            p,
                                            _got=_micro_pts,
                                            _skip=_skip_first
                                        ):
                                            if _skip[0]:
                                                _skip[0] = False
                                                return
                                            m = p.get('measurement', [])
                                            if len(m) >= 2:
                                                _zr, _zi = m[0], m[1]
                                                _zm = np.sqrt(_zr**2 + _zi**2)
                                                _ph = np.arctan2(_zi, _zr)
                                                device_state.add_sweep_point(
                                                    p['sweep_value'], _zr, _zi, _zm, _ph
                                                )
                                                _got.append(p)
                                                logger.debug(
                                                    f"  [Recuperado:{gain_name}] "
                                                    f"{p['sweep_value']/1e6:.3f} MHz "
                                                    f"|Z|={_zm:.1f}Ω  "
                                                    f"ph={np.degrees(_ph):.2f}°"
                                                )

                                        def run_micro_sweep(_exc=_micro_exc, _cb=micro_cb):
                                            try:
                                                device_state.device.perform_sweep(
                                                    timeout=60,
                                                    point_callback=_cb,
                                                    stop_event=stop_sweep
                                                )
                                            except Exception as _me:
                                                _exc[0] = _me

                                        t_micro = threading.Thread(
                                            target=run_micro_sweep, daemon=True
                                        )
                                        t_micro.start()
                                        t_micro.join(timeout=90)
                                        return _micro_pts, _micro_exc[0]
                                    except Exception as _mc_err:
                                        return [], _mc_err

                                def midpoint_frequency(lower_hz, upper_hz):
                                    if sweep_scale == SweepScale.LOG:
                                        return float(np.sqrt(lower_hz * upper_hz))
                                    return float((lower_hz + upper_hz) / 2.0)

                                def gap_too_small(lower_hz, upper_hz):
                                    if lower_hz <= 0 or upper_hz <= 0:
                                        return True
                                    if sweep_scale == SweepScale.LOG:
                                        return (upper_hz / lower_hz) <= 1.0005
                                    return (upper_hz - lower_hz) <= max(1.0, upper_hz * 1e-6)

                                def search_nearest_valid_point(target_hz, anchor_hz):
                                    lower_hz = float(anchor_hz)
                                    upper_hz = float(target_hz)
                                    best_point = None

                                    if lower_hz >= upper_hz:
                                        return None

                                    for attempt_idx in range(6):
                                        if gap_too_small(lower_hz, upper_hz):
                                            break

                                        candidate_hz = midpoint_frequency(lower_hz, upper_hz)
                                        if candidate_hz <= lower_hz or candidate_hz >= upper_hz:
                                            break

                                        point_found = None
                                        last_err = None
                                        for _gname, _gch0, _gch1 in gain_configs:
                                            _pts, _err = run_recovery_sweep(
                                                lower_hz,
                                                candidate_hz,
                                                2,
                                                f"vecino-{_gname}",
                                                _gch0,
                                                _gch1,
                                                skip_first_point=True
                                            )
                                            if _pts:
                                                point_found = _pts[-1]
                                                break
                                            last_err = _err

                                        if point_found is not None:
                                            best_point = point_found
                                            lower_hz = float(point_found['sweep_value'])
                                            logger.debug(
                                                f"  ↳ Aproximación {attempt_idx + 1}/6: "
                                                f"objetivo {target_hz/1e6:.3f} MHz, "
                                                f"válido {lower_hz/1e6:.3f} MHz"
                                            )
                                        else:
                                            upper_hz = candidate_hz
                                            if last_err is not None:
                                                logger.warning(
                                                    f"  ⚠️ Vecino {candidate_hz/1e6:.3f} MHz: "
                                                    f"{last_err}"
                                                )

                                    return best_point

                                remaining_targets = missing_freqs.copy()

                                while remaining_targets:
                                    anchor_for_probe = None
                                    if recovered:
                                        anchor_for_probe = float(recovered[-1]['sweep_value'])
                                    elif partial_points_collected:
                                        anchor_for_probe = float(
                                            partial_points_collected[-1]['sweep_value']
                                        )

                                    micro_start_hz = float(remaining_targets[0])
                                    micro_end_hz = float(remaining_targets[-1])
                                    micro_n = len(remaining_targets)
                                    micro_is_probe = False

                                    if micro_n == 1:
                                        if anchor_for_probe is not None:
                                            micro_start_hz = anchor_for_probe
                                        else:
                                            micro_start_hz = micro_end_hz * 0.97
                                        micro_n = 2
                                        micro_is_probe = True

                                    recovered_now = []
                                    recovered_count = 0
                                    for _gname, _gch0, _gch1 in gain_configs:
                                        _micro_pts, _micro_err = run_recovery_sweep(
                                            micro_start_hz,
                                            micro_end_hz,
                                            micro_n,
                                            _gname,
                                            _gch0,
                                            _gch1,
                                            skip_first_point=micro_is_probe
                                        )
                                        if _micro_pts:
                                            recovered_now = _micro_pts
                                            recovered_count = min(
                                                len(_micro_pts),
                                                len(remaining_targets)
                                            )
                                            logger.debug(
                                                f"  ✅ Micro-sweep '{_gname}': "
                                                f"{recovered_count}/"
                                                f"{len(remaining_targets)} pt(s) exactos"
                                            )
                                            break
                                        if _micro_err is not None:
                                            logger.warning(
                                                f"  ⚠️ Micro-sweep '{_gname}': "
                                                f"{_micro_err}"
                                            )
                                        else:
                                            logger.warning(
                                                f"  ⚠️ Micro-sweep '{_gname}': "
                                                f"sin puntos obtenidos"
                                            )

                                    if recovered_count == 0:
                                        break

                                    recovered.extend(recovered_now[:recovered_count])
                                    remaining_targets = remaining_targets[recovered_count:]

                                substituted = []
                                unresolved_targets = []

                                if remaining_targets:
                                    logger.debug(
                                        f"  Buscando frecuencia vecina real para "
                                        f"{len(remaining_targets)} pt(s) restante(s)..."
                                    )

                                for target_hz in remaining_targets:
                                    anchor_hz = None
                                    if substituted:
                                        anchor_hz = float(substituted[-1]['sweep_value'])
                                    elif recovered:
                                        anchor_hz = float(recovered[-1]['sweep_value'])
                                    elif partial_points_collected:
                                        anchor_hz = float(
                                            partial_points_collected[-1]['sweep_value']
                                        )

                                    if anchor_hz is None:
                                        unresolved_targets.append(target_hz)
                                        continue

                                    neighbor_point = search_nearest_valid_point(
                                        target_hz,
                                        anchor_hz
                                    )

                                    if neighbor_point is not None:
                                        actual_hz = float(neighbor_point['sweep_value'])
                                        delta_pct = abs(actual_hz - target_hz) / target_hz * 100.0
                                        substituted.append(neighbor_point)
                                        logger.debug(
                                            f"  ✅ Sustitución real: "
                                            f"objetivo {target_hz/1e6:.3f} MHz → "
                                            f"{actual_hz/1e6:.3f} MHz "
                                            f"({delta_pct:.3f}% de desvío)"
                                        )
                                    else:
                                        unresolved_targets.append(target_hz)

                                recovered.extend(substituted)

                                if unresolved_targets:
                                    miss_str = ', '.join(
                                        f'{f/1e6:.3f}MHz' for f in unresolved_targets
                                    )
                                    logger.debug(
                                        f"  ✖ Frec. [{miss_str}] sin vecino válido "
                                        f"medible para este DUT"
                                    )

                            # Resultados del segmento: puntos parciales + recuperados
                            segment_results = partial_points_collected + recovered
                            logger.debug(
                                f"  Seg {seg_idx+1} final: "
                                f"{len(segment_results)}/{seg_points} pts "
                                f"({completed} originales + {len(recovered)} recuperados)"
                            )
                        else:
                            raise segment_exception[0]

                    if stop_sweep.is_set():
                        raise RuntimeError("Sweep cancelado por el usuario")

                    if segment_results:
                        all_results.extend(segment_results)
                        n_got = len(segment_results)
                        logger.debug(f"  Segmento completado: {n_got} puntos obtenidos")
                        if n_got != seg_points:
                            logger.warning(f"  ⚠️ Puntos recibidos ({n_got}) ≠ esperados ({seg_points}) en seg {seg_idx+1}")

                        segment_end_point = segment_start_point + n_got
                        final_progress_pct = int((segment_end_point / total_stream_points) * 100)
                        logger.debug(f"  Progreso automático vía streaming: {final_progress_pct}% ({segment_end_point}/{total_stream_points} puntos)")
                    else:
                        logger.debug(f"  Segmento {seg_idx+1} sin resultados (omitido)")

                return all_results

            batch_runs = []
            if trigger_enabled:
                if trigger_count < 1:
                    raise ValueError("El número de triggers debe ser al menos 1")

                logger.debug(f"MODO TRIGGER: {trigger_count} barridos usando Start={start} Hz, End={end} Hz, Points={points}")
                for run_index in range(1, trigger_count + 1):
                    if stop_sweep.is_set():
                        logger.debug("Trigger cancelado por el usuario")
                        device_state.end_sweep_streaming()
                        return

                    run_results = execute_frequency_sweep_once(run_index, trigger_count)
                    run_data = {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': []}
                    for point in run_results:
                        freq_hz = point['sweep_value']
                        measurement = point['measurement']
                        if len(measurement) >= 2:
                            z_real = measurement[0]
                            z_imag = measurement[1]
                            z_mag = np.sqrt(z_real**2 + z_imag**2)
                            phase = np.arctan2(z_imag, z_real)
                            run_data['param'].append(freq_hz)
                            run_data['z_real'].append(z_real)
                            run_data['z_imag'].append(z_imag)
                            run_data['z_mag'].append(z_mag)
                            run_data['phase'].append(phase)

                    batch_runs.append({
                        'run_index': run_index,
                        'param': run_data['param'].copy(),
                        'z_real': run_data['z_real'].copy(),
                        'z_imag': run_data['z_imag'].copy(),
                        'z_mag': run_data['z_mag'].copy(),
                        'phase': run_data['phase'].copy(),
                    })
                    logger.debug(f"[Trigger Sweep] Barrido {run_index}/{trigger_count} guardado con {len(run_data['param'])} puntos")

                results = batch_runs[-1] if batch_runs else {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': []}
                logger.debug(f"Trigger completo: {len(batch_runs)} barridos obtenidos")
            else:
                results = execute_frequency_sweep_once()
                logger.debug(f"Barrido completo: {len(results)} puntos totales obtenidos")

            # Consolidar resultados finales en sweep_data (ya se enviaron al streaming en tiempo real)
            sweep_phase = 'postprocess'
            logger.debug(f"Consolidando {'trigger' if trigger_enabled else 'sweep'} en datos finales...")
            try:
                if trigger_enabled:
                    if batch_runs:
                        last_run = batch_runs[-1]
                        sweep_data = {
                            'param': last_run['param'].copy(),
                            'z_real': last_run['z_real'].copy(),
                            'z_imag': last_run['z_imag'].copy(),
                            'z_mag': last_run['z_mag'].copy(),
                            'phase': last_run['phase'].copy(),
                            'runs': [dict(run) for run in batch_runs],
                            'trigger_enabled': True,
                            'scale': scale,
                        }
                        logger.debug(f"Consolidación trigger completada: {len(batch_runs)} barridos, {len(sweep_data['param'])} puntos en el último barrido")
                    else:
                        sweep_data = {
                            'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': [],
                            'runs': [], 'trigger_enabled': True, 'scale': scale,
                        }
                else:
                    for i, point in enumerate(results):
                        freq_hz = point['sweep_value']
                        measurement = point['measurement']

                        if len(measurement) >= 2:
                            z_real = measurement[0]
                            z_imag = measurement[1]
                            z_mag = np.sqrt(z_real**2 + z_imag**2)
                            phase = np.arctan2(z_imag, z_real)

                            sweep_data['param'].append(freq_hz)
                            sweep_data['z_real'].append(z_real)
                            sweep_data['z_imag'].append(z_imag)
                            sweep_data['z_mag'].append(z_mag)
                            sweep_data['phase'].append(phase)

                    logger.debug(f"Consolidación completada: {len(sweep_data['param'])} puntos finales")

                logger.debug(f"Progreso final confirmado por streaming: 100% ({total_stream_points}/{total_stream_points} puntos)")
                
            except Exception as e:
                logger.warning(f"ERROR en procesamiento: {e}")
                import traceback
                traceback.print_exc()
                sweep_queue.put({'error': True, 'message': f'Error procesando datos: {str(e)}'})
                return        # Barrido completado
        final_points = len(sweep_data['param'])
        logger.debug(f"WORKER: Barrido completado exitosamente con {final_points} puntos - enviando mensaje completed")
        
        # === FINALIZAR STREAMING ===
        device_state.end_sweep_streaming()
        logger.debug(f"Streaming finalizado")
        
        sweep_queue.put({
            'completed': True,
            'points': final_points,
            'mode': 'trigger' if trigger_enabled else 'sweep',
            'runs': trigger_count if trigger_enabled else 1,
        })
        logger.debug(f"WORKER: Mensaje completed enviado a la cola")

    except Exception as e:
        if stop_sweep.is_set():
            # Lo pidió el usuario: la interfaz ya muestra "Barrido cancelado"
            logger.info("Barrido cancelado por el usuario")
            return
        logger.warning(f"WORKER ERROR [{sweep_phase}]: Error en sweep worker: {e}")
        import traceback
        traceback.print_exc()
        sweep_queue.put({'error': True, 'message': str(e), 'phase': sweep_phase})
    
    finally:
        # Garantizar que el streaming quede marcado como terminado en cualquier caso
        device_state.end_sweep_streaming()
        # Liberar lock de operación
        device_state._operation_lock_owner = None
        device_state._operation_lock.release()
        logger.debug("Lock de operación liberado")

# ==================== COMPONENTES DE UI ====================
# NOTA: El terminal CLI ahora es global (ver terminal_component.py)
# Se eliminó command_prompt_modal() para evitar IDs duplicados

def connect_modal():
    """Ventana de conexión arrastrable tipo escritorio para ADMX2001"""
    MODAL_ID = 'connect-modal'
    
    return html.Div([
        # Ventana arrastrable tipo escritorio
        html.Div([
            # Header arrastrable
            html.Div([
                html.Div([
                    html.I(className="fas fa-microchip"),
                ], className="window-title-icon"),
                html.Span('', **{'data-i18n': 'dash.connect_modal_title'}, className="window-title-text"),
                
                html.Div([
                    html.Button(
                        html.I(className="fas fa-minus"),
                        id="connect-modal-minimize",
                        className="window-control-btn window-btn-minimize",
                        title=i18n_t('ui.minimize'),
                        **{'data-i18n-title': 'ui.minimize'}
                    ),
                    html.Button(
                        html.I(className="fas fa-times"),
                        id="connect-modal-close",
                        className="window-control-btn window-btn-close",
                        title=i18n_t('generic.close'),
                        **{'data-i18n-title': 'generic.close'}
                    ),
                ], className="window-controls")
            ], className="window-header", id="connect-modal-header"),
            
            # Body
            html.Div([
                # Estado y progreso
                html.Div([
                    html.Div([
                        html.Div(id="auto-connect-spinner", className="spinner-border spinner-border-sm text-primary me-2", style={'display': 'none'}),
                        html.Span(status_label('dash.searching_device'), id="auto-connect-status", className="fw-semibold text-primary"),
                    ], className="d-flex align-items-center justify-content-center mb-3"),
                    
                    # Barra de progreso
                    html.Div([
                        html.Div(
                            id="auto-connect-progress",
                            className="progress-bar progress-bar-striped progress-bar-animated",
                            style={'width': '0%'}
                        )
                    ], className="progress mb-3", style={'height': '8px'}),
                    
                    # Puerto detectado
                    html.Div([
                        html.Small("", className="text-muted", **{'data-i18n': 'ui.port_prefix'}),
                        html.Code(id="detected-port", className="text-dark ms-1", children="--")
                    ], className="text-center mb-2"),
                    
                    # Resultado del test
                    html.Div(id="connection-test-result", className="text-center small mt-2")
                    
                ], className="p-3 bg-light rounded mb-3"),
                
                # Selector manual
                html.Div([
                    html.Label([html.I(className="fas fa-usb me-2"), html.Span('', **{'data-i18n': 'ui.manual_port'})], className="form-label fw-semibold small"),
                    dcc.Dropdown(
                        id='serial-ports',
                        options=[],
                        value='',
                        placeholder="Seleccionar puerto...",
                        className="mb-2"
                    ),
                    html.Button([
                        html.I(className="fas fa-sync-alt me-1"),
                        html.Span("Actualizar", **{'data-i18n': 'dash.refresh_ports'})
                    ], id="refresh-ports-btn", className="btn btn-sm btn-outline-secondary w-100 mb-3", n_clicks=0)
                ]),
                
                # Botones de acción
                html.Div([
                    html.Button([
                        html.I(className="fas fa-bolt me-2"),
                        status_label('dash.connect_btn')
                    ], id="connect-btn", className="btn btn-success w-100 mb-2"),
                    html.Button([
                        html.I(className="fas fa-power-off me-2"),
                        html.Span("Desconectar", **{'data-i18n': 'dash.disconnect_btn'})
                    ], id="disconnect-modal-btn", className="btn btn-outline-danger w-100 mb-2"),
                ], className='action-buttons')
                
            ], className='window-body p-3')
            
        ], id=MODAL_ID, className='draggable-window connection-window', style={'display': 'none', 'width': '380px', 'height': 'auto'})
    ])

def csv_modal():
    """Modal para cargar archivos CSV"""
    MODAL_ID = 'csv-modal'
    DISMISS = {"data-bs-dismiss": "modal"}
    
    return html.Div([
        html.Div([
            html.Div([
                html.Div([
                    html.Div([
                        # Botón close (esquina superior derecha)
                        html.Button(type='button', id='csv-modal-x-btn', className='btn-close ms-auto'),
                        
                        # Título centrado
                        html.Div([
                            html.H1([
                                html.I(className="fas fa-file-alt me-2"),
                                html.Span("Cargar Datos CSV", **{'data-i18n': 'dash.csv_modal_title'})
                            ], className='mb-0 h4')
                        ], className='text-center mb-4 mt-md-0'),
                        
                        # Contenido del modal
                        html.Div([
                            # Información sobre el formato CSV
                            html.Div([
                                html.H6("", className="fw-bold mb-3", **{'data-i18n': 'dash.csv_format_title'}),
                                html.P([
                                    html.I(className="fas fa-info-circle me-2"),
                                    html.Span("El archivo CSV debe contener las siguientes columnas:", **{'data-i18n': 'dash.csv_format_desc'})
                                ], className="text-muted small mb-2"),
                                html.Ul([
                                    html.Li("", className="small", **{'data-i18n': 'dash.csv_col_freq'}),
                                    html.Li("", className="small", **{'data-i18n': 'dash.csv_col_zreal'}),
                                    html.Li("", className="small", **{'data-i18n': 'dash.csv_col_zimag'}),
                                    html.Li("", className="small", **{'data-i18n': 'dash.csv_col_zmag'}),
                                    html.Li("", className="small", **{'data-i18n': 'dash.csv_col_phase_rad'}),
                                    html.Li("", className="small", **{'data-i18n': 'dash.csv_col_phase_deg'})
                                ], className="text-muted small mb-3")
                            ], className="mb-4"),
                            
                            # Componente de subida de archivos
                            html.Div([
                                html.Label("", className="form-label fw-bold", **{'data-i18n': 'dash.csv_select_file'}),
                                dcc.Upload(
                                    id='upload-csv',
                                    children=html.Div([
                                        html.I(className="fas fa-cloud-upload-alt me-2"),
                                        html.Span('Arrastra y suelta o ', **{'data-i18n': 'dash.csv_upload_hint'}),
                                        html.A(html.Span('selecciona un archivo', **{'data-i18n': 'dash.csv_select_link'}), className="text-primary")
                                    ]),
                                    style={
                                        'width': '100%',
                                        'height': '60px',
                                        'lineHeight': '60px',
                                        'borderWidth': '1px',
                                        'borderStyle': 'dashed',
                                        'borderRadius': '5px',
                                        'textAlign': 'center',
                                        'margin': '10px 0'
                                    },
                                    multiple=False
                                )
                            ], className="mb-4"),
                            
                            # Estado de carga
                            html.Div([
                                html.Span("", id="csv-upload-status", className="text-muted small")
                            ], className="mb-3"),
                            
                            # Lista de archivos CSV disponibles
                            html.Div([
                                html.H6("", className="fw-bold mb-3", **{'data-i18n': 'dash.csv_available'}),
                                html.Div(id="csv-files-list", className="small")
                            ], className="mb-4"),
                            
                            # Botones de acción
                            html.Div([
                                html.Button([
                                    html.I(className="fas fa-times me-2"),
                                    html.Span("Cancelar", **{'data-i18n': 'generic.cancel'})
                                ], id="csv-modal-cancel-btn", type="button", className="btn btn-secondary me-2"),
                                html.Button([
                                    html.I(className="fas fa-upload me-2"),
                                    html.Span("Cargar Datos", **{'data-i18n': 'dash.load_data_btn'})
                                ], id="confirm-load-csv-btn", className="btn btn-primary")
                            ], className='d-flex gap-2 flex-wrap')
                        ])
                    ], className='card p-3 p-lg-4')
                ], className='modal-body p-0')
            ], className='modal-content')
        ], className='modal-dialog modal-dialog-centered modal-lg d-flex align-items-center min-vh-100 w-100 mx-auto', role='document')
    ], className='modal fade', id=MODAL_ID, tabIndex='-1', role='dialog', **{"aria-hidden": "true"})

def sweep_config_card_compact():
    """Tarjeta de configuración de barrido - Layout horizontal compacto"""
    return html.Div([
        html.Div([
            html.Div([
                html.Div([
                    html.H5([
                        html.I(className="fas fa-sliders-h me-2"),
                        html.Span('', **{'data-i18n': 'dash.sweep_config'})
                    ], className="mb-0")
                ], className="card-header border-bottom border-secondary p-3"),
                html.Div([
                    # Primera fila: Frecuencias y puntos
                    html.Div([
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.freq_start'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(id='sweep-start', type='number', value=100, min=0.2, max=10000000, step='any',
                                      placeholder="",
                                      className="form-control form-control-sm"),
                            html.Small("", className="form-text text-muted", **{'data-i18n': 'dash.start_freq_hint'})
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.freq_end'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(id='sweep-end', type='number', value=100000, min=0.2, max=10000000, step='any',
                                      placeholder="",
                                      className="form-control form-control-sm"),
                            html.Small("", className="form-text text-muted", **{'data-i18n': 'dash.end_freq_hint'})
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.points'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(id='sweep-points', type='number', value=50, min=2, step=1,
                                      className="form-control form-control-sm"),
                            html.Small("", className="form-text text-muted", **{'data-i18n': 'dash.points_hint'})
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.scale'}), className="form-label fw-bold small mb-1"),
                            dcc.Dropdown(id="sweep-scale", options=[
                                {'label': i18n_t('dash.scale_log'), 'value': 'log'},
                                {'label': i18n_t('dash.scale_linear'), 'value': 'linear'}
                            ], value="log", clearable=False, className="mb-0")
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.mode'}), className="form-label fw-bold small mb-1"),
                            dcc.Dropdown(id="sweep-display-mode", options=[
                                {'label': 'R-X', 'value': '6'},
                                {'label': 'Z-θ', 'value': '1'},
                                {'label': 'Y-θ', 'value': '2'}
                            ], value="6", clearable=False, className="mb-0")
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.magnitude_v'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(
                                id="sweep-magnitude", 
                                type='number', 
                                value=1.0,
                                min=0.001,
                                max=10,
                                step=0.001,
                                placeholder="",
                                className="form-control form-control-sm"
                            )
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(
                                html.Span(i18n_t('dash.gain_ch0'), **{'data-i18n': 'dash.gain_ch0'}),
                                className="form-label fw-bold small mb-1",
                            ),
                            dcc.Input(
                                id='sweep-gain-ch0',
                                type='number',
                                value=0,
                                min=0,
                                max=3,
                                step=1,
                                className="form-control form-control-sm",
                            ),
                            html.Small(
                                i18n_t('dash.gain_ch0_hint'),
                                className="form-text text-muted",
                                **{'data-i18n': 'dash.gain_ch0_hint'},
                            ),
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(
                                html.Span(i18n_t('dash.gain_ch1'), **{'data-i18n': 'dash.gain_ch1'}),
                                className="form-label fw-bold small mb-1",
                            ),
                            dcc.Input(
                                id='sweep-gain-ch1',
                                type='number',
                                value=0,
                                min=0,
                                max=3,
                                step=1,
                                className="form-control form-control-sm",
                            ),
                            html.Small(
                                i18n_t('dash.gain_ch1_hint'),
                                className="form-text text-muted",
                                **{'data-i18n': 'dash.gain_ch1_hint'},
                            ),
                        ], className="col-6 col-md-2"),
                    ], className="row g-2 mb-2"),

                    # Segunda fila: Delays y botones
                    html.Div([
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.mdelay'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(id='sweep-mdelay', type='number', value=-1, placeholder="Auto", className="form-control form-control-sm")
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.tdelay'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(id='sweep-tdelay', type='number', value=0, className="form-control form-control-sm")
                        ], className="col-6 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.options'}), className="form-label fw-bold small mb-1 d-block"),
                            dcc.Checklist(
                                id='phase-negative-check',
                                options=[{'label': html.Span('', **{'data-i18n': 'dash.phase_neg'}), 'value': 'negative'}],
                                value=[],
                                # El checkbox se recuerda solo; el store se deriva de él
                                # (sincronizar en ambos sentidos creaba un ciclo en Dash)
                                persistence=True,
                                persistence_type='local',
                                className="form-check-inline small",
                                inputClassName="form-check-input",
                                labelClassName="form-check-label"
                            )
                        ], className="col-6 col-md-2"),
                        # Botones de acción — bloque rediseñado con etiquetas visibles
                        html.Div([
                            html.Label(
                                html.Span('Acciones', **{'data-i18n': 'dash.actions'}),
                                className="form-label fw-bold small mb-1 d-block"
                            ),
                            html.Div([
                                # Iniciar barrido
                                html.Button([
                                    html.I(className="fas fa-play"),
                                    html.Span("Iniciar", className="btn-label ms-1", **{'data-i18n': 'dash.btn_start'})
                                ], id="sweep-btn",
                                   className="btn btn-primary sweep-action-btn",
                                   type="button",
                                   n_clicks=0,
                                   title=""),
                                # Detener
                                html.Button([
                                    html.I(className="fas fa-stop"),
                                    html.Span("Detener", className="btn-label ms-1", **{'data-i18n': 'dash.btn_stop'})
                                ], id="cancel-sweep-btn",
                                   className="btn btn-danger sweep-action-btn",
                                   type="button",
                                   n_clicks=0,
                                   title=""),
                                # Guardar CSV
                                html.Button([
                                    html.I(className="fas fa-save"),
                                    html.Span("Guardar", className="btn-label ms-1", **{'data-i18n': 'dash.btn_save'})
                                ], id="save-csv-btn",
                                   className="btn btn-success sweep-action-btn",
                                   title=""),
                                # Importar CSV
                                html.Button([
                                    html.I(className="fas fa-folder-open"),
                                    html.Span("Cargar", className="btn-label ms-1", **{'data-i18n': 'dash.btn_load'})
                                ], id="load-csv-btn",
                                   className="btn btn-outline-info sweep-action-btn",
                                   title=""),
                            ], className="d-flex flex-wrap gap-2 align-items-center")
                        ], className="col-12 col-md-6"),
                    ], className="row g-2"),

                    # Trigger + estado del barrido
                    html.Div([
                        html.Div([
                            html.Label(html.Span('Disparo', **{'data-i18n': 'dash.trigger_label'}), className="form-label fw-bold small mb-1 d-block"),
                            dcc.Checklist(
                                id='sweep-trigger-check',
                                options=[{'label': html.Span('Modo disparo', **{'data-i18n': 'dash.trigger_mode'}), 'value': 'trigger'}],
                                value=[],
                                className="form-check-inline small",
                                inputClassName="form-check-input",
                                labelClassName="form-check-label"
                            )
                        ], className="col-12 col-md-2"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.trigger_range'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(
                                id='sweep-trigger-frequency',
                                type='number',
                                value=1000,
                                min=0.2,
                                max=10000000,
                                disabled=True,
                                className="form-control form-control-sm d-none"
                            )
                        ], className="d-none"),
                        html.Div([
                            html.Label(html.Span('', **{'data-i18n': 'dash.trigger_count_label'}), className="form-label fw-bold small mb-1"),
                            dcc.Input(
                                id='sweep-trigger-count',
                                type='number',
                                value=10,
                                min=1,
                                step=1,
                                disabled=True,
                                className="form-control form-control-sm"
                            )
                        ], className="col-6 col-md-3"),
                    ], className="row g-2 mt-1"),

                    # Progreso del barrido — debajo de "Usa Start / End / Points del barrido actual."
                    html.Div([
                        html.Div([
                            html.Small(
                                "",
                                className="text-muted d-block mb-1 sweep-trigger-hint",
                                **{'data-i18n': 'dash.trigger_hint'}
                            ),
                            html.Div([
                                html.Div([
                                    html.Div(
                                        id='sweep-progress-bar',
                                        className='sweep-progress-fill',
                                        style={'width': '0%'},
                                    ),
                                ], id='sweep-progress-track', className='sweep-progress-track',
                                   role='progressbar', **{'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': 0}),
                                html.Div([
                                    html.Span('0%', id='sweep-progress-label', className='sweep-progress-pct'),
                                    html.Span('', id='sweep-frequency-info', className='sweep-progress-freq text-muted'),
                                ], className='d-flex justify-content-between align-items-center gap-2 mt-1'),
                                html.Div([
                                    html.I(id="sweep-status-icon", className="fas fa-info-circle me-1 text-secondary"),
                                    html.Span("", id="sweep-status", className="small sweep-status-text"),
                                    html.Span(id="sweep-time-estimate", className="small fw-semibold text-muted ms-auto"),
                                ], className="sweep-status-bar d-flex flex-wrap align-items-center gap-2 mt-1",
                                   id="sweep-status-bar"),
                            ], id='sweep-progress-panel', className='sweep-progress-panel', style={'display': 'none'}),
                        ], className="col-12"),
                    ], className="row g-2 mt-2 pt-2 sweep-progress-row"),
                ], className="card-body p-3")
            ], className="card border-0 shadow")
        ], className="col-12")
    ], className="row mb-4")

def _theme_label(key):
    """Texto del botón de tema con su clave i18n, para que el cliente traduzca la correcta."""
    return html.Span(i18n_t(key), key=key, **{'data-i18n': key})


# ==================== LAYOUT ====================

layout = html.Div([
    # Mobile Navbar (solo visible en móvil)
    mobileNavBar(),
    
    # Botón flotante del terminal
    floating_terminal_button(),
    
    # Contenedor flex para sidebar y contenido principal
    html.Div([
        # Sidebar (navegación izquierda)
        sideBar(),
        
        # Contenido principal - aprovecha todo el espacio horizontal disponible
        html.Main([
            
            # Contenedor principal con fondo
            html.Div([
                # Header limpio - controles de conexión movidos al sidebar
                html.Div([
                    html.Div([
                        html.H2(html.Span('', **{'data-i18n': 'dash.title'}), className="h3 mb-0")
                ], className="col-12 col-md-6 mb-2 mb-md-0"),
                html.Div([
                    # Botón de tema: muestra a qué modo se CAMBIARÁ al hacer clic
                    html.Button([
                        html.I(className="fas fa-sun", id="theme-icon"),
                        html.Span(_theme_label('dash.btn_theme_light'), className="btn-label ms-1",
                                  id="theme-toggle-label")
                    ], id="theme-toggle-btn", className="btn btn-outline-secondary",
                       title=i18n_t('ui.change_theme')),
                ], className="col-12 col-md-6 d-flex justify-content-md-end align-items-center")
            ], className="row align-items-center py-4"),

            # Intervalos de actualización y stores (solo específicos del dashboard)
            # ports-interval y connection-monitor-interval están definidos globalmente en app.py
            dcc.Interval(id='measurement-interval', interval=500, n_intervals=0, disabled=True),
            dcc.Interval(id='sweep-interval', interval=1000, n_intervals=0, disabled=True),  # Deshabilitado por defecto - se activa solo durante barrido
            dcc.Interval(id='sweep-streaming-interval', interval=100, n_intervals=0, disabled=True),  # Poll de puntos (100ms)
            dcc.Interval(id='sweep-plot-interval', interval=300, n_intervals=0, disabled=True),  # Redibujado de gráficos (300ms)
            dcc.Interval(id='connection-status-interval', interval=1000, n_intervals=0, disabled=True),  # Deshabilitado por defecto - solo activo cuando el modal está abierto
            dcc.Store(id='sweep-streaming-state', data={'active': False}),  # Estado del streaming de sweep
            # sweep-data-store y phase-negative-store están en app.py (localStorage global)
            dcc.Store(id='sweep-completed-trigger', data=False),  # Store para activar alerta de sweep completado
            dcc.Store(id='ports-cache-store', data=[]),  # Cache de puertos para evitar recargas innecesarias
            # connection-error-trigger y connection-success-trigger están definidos globalmente en app.py
            # theme-store se define globalmente en app.py
            dcc.Download(id='download-csv'),  # Componente para descargar archivos CSV
            dcc.Store(id='csv-upload-store', data=None),  # Store temporal para datos CSV cargados
            # auto-connect-on-start está definido globalmente en app.py
            dcc.Store(id='connect-modal-dummy', data=None),  # Dummy store para callbacks clientside
            dcc.Store(id='chart-modal-dummy', data=None),  # Dummy store para ventana de gráfico

            # PRIORIDAD #1: GRÁFICOS PRIMERO (70% altura visual)
            html.Div([
                # Diagrama de Bode
                html.Div([
                    html.Div([
                        html.Div([
                            html.H5([
                                html.I(className="fas fa-chart-line me-2"),
                                html.Span('', **{'data-i18n': 'dash.bode_title'})
                            ], className="mb-0 chart-title"),
                            html.Button(
                                html.I(className="fas fa-expand"),
                                id='maximize-bode-btn',
                                className='btn btn-outline-secondary btn-sm ms-2',
                                title='',
                                **{'data-i18n-title': 'dash.maximize_bode'}
                            )
                        ], className="d-flex justify-content-between align-items-center card-header border-bottom border-gray-300 p-3"),
                        html.Div([
                            dcc.Graph(id='bode-plot',
                                      figure=create_empty_figure(i18n_t('dash.sweep_empty_title'), 'dark', hint=True),
                                      style={'height': '500px'})
                        ], className="card-body p-2")
                    ], className="card border-0 shadow h-100")
                ], className="col-12 col-lg-6 mb-4"),

                # Diagrama de Nyquist
                html.Div([
                    html.Div([
                        html.Div([
                            html.H5([
                                html.I(className="fas fa-circle-notch me-2"),
                                html.Span('', **{'data-i18n': 'dash.nyquist_title'})
                            ], className="mb-0 chart-title"),
                            html.Button(
                                html.I(className="fas fa-expand"),
                                id='maximize-nyquist-btn',
                                className='btn btn-outline-secondary btn-sm ms-2',
                                title='',
                                **{'data-i18n-title': 'dash.maximize_nyq'}
                            )
                        ], className="d-flex justify-content-between align-items-center card-header border-bottom border-gray-300 p-3"),
                        html.Div([
                            dcc.Graph(id='nyquist-plot',
                                      figure=create_empty_figure(i18n_t('dash.sweep_empty_title'), 'dark', hint=True),
                                      style={'height': '500px'})
                        ], className="card-body p-2")
                    ], className="card border-0 shadow h-100")
                ], className="col-12 col-lg-6 mb-4")
            ], className="row"),
            
            # PRIORIDAD #2: CONFIGURACIÓN COMPACTA (30% altura visual)
            sweep_config_card_compact(),

            # Modales
            connect_modal(),
            csv_modal(),
            # Nota: Terminal CLI es global, no se incluye aquí
            
        ], className="container-fluid py-4")
        ], className="main-content w-100")
    
    ], className="d-flex flex-grow-1"),
    
    # Footer al final, fuera del flex sidebar-content
    footer(),
    
    # Ventana de gráfico maximizado - Estilo ventana arrastrable moderna
    html.Div([
        # Header - estructura estandarizada
        html.Div([
            # Título
            html.Div([
                html.I(className="fas fa-chart-line me-2"),
                html.Span(status_label('dash.chart_maximized'), id="chart-modal-title"),
            ], className="window-title"),
            
            # Controles
            html.Div([
                html.Button(
                    html.I(className="fas fa-minus"),
                    id="modal-minimize-btn",
                    className="window-control-btn window-btn-minimize",
                    title=i18n_t('ui.minimize'),
                        **{'data-i18n-title': 'ui.minimize'}
                ),
                html.Button(
                    html.I(className="fas fa-expand"),
                    id="modal-maximize-btn",
                    className="window-control-btn window-btn-maximize",
                    title=i18n_t('ui.max_restore'),
                        **{'data-i18n-title': 'ui.max_restore'}
                ),
                html.Button(
                    html.I(className="fas fa-times"),
                    id="modal-close-btn",
                    className="window-control-btn window-btn-close",
                    title=i18n_t('ui.close_esc'),
                        **{'data-i18n-title': 'ui.close_esc'}
                )
            ], className="window-controls")
        ], className="window-header", id="chart-modal-header-drag"),
        
        # Body con gráfico
        html.Div([
            dcc.Graph(
                id='modal-chart',
                style={'height': '100%'},
                config={
                    'displayModeBar': True,
                    'displaylogo': False,
                    'scrollZoom': True,
                    'modeBarButtonsToRemove': ['pan2d', 'lasso2d', 'select2d'],
                    'toImageButtonOptions': {
                        'format': 'png',
                        'filename': 'zoria_chart',
                        'height': 800,
                        'width': 1200,
                        'scale': 2
                    }
                }
            )
        ], className="window-body"),
        
        # Info bar en la parte inferior
        html.Div([
            html.Div([
                html.Small([
                    html.I(className="fas fa-info-circle me-1"),
                    " Use la rueda del ratón para zoom • Doble clic para resetear • Arrastre para pan"
                ], className="text-muted")
            ], className="d-flex align-items-center"),
            html.Div([
                html.Button(
                    [html.I(className="fas fa-download me-1"), " PNG"],
                    id="modal-export-png-btn",
                    className="btn btn-sm btn-outline-secondary me-2"
                ),
                html.Button(
                    [html.I(className="fas fa-file-alt me-1"), " CSV"],
                    id="modal-export-csv-btn",
                    className="btn btn-sm btn-outline-secondary"
                )
            ], className="d-flex align-items-center")
        ], className="chart-footer")
    ], 
    id="chart-modal",
    className="draggable-window chart-window",
    style={'display': 'none'}
    )

], className="sc-chart sc-theme-dark d-flex flex-column min-vh-100", id="main-layout")

# ==================== CALLBACKS ====================

def register_callbacks(app):
    # Callback para actualizar puertos seriales (solo si hay cambios)
    @app.callback(
        Output('serial-ports', 'options'),
        Output('serial-ports', 'value', allow_duplicate=True),
        Output('ports-cache-store', 'data'),
        [Input('ports-interval', 'n_intervals'),
         Input('refresh-ports-btn', 'n_clicks')],
        State('serial-ports', 'value'),
        State('ports-cache-store', 'data'),
        State('lang-store', 'data'),
        prevent_initial_call=True
    )
    def update_serial_ports(interval_n, refresh_clicks, current_value, cached_ports, lang):
        """
        Actualiza la lista de puertos seriales disponibles.
        Solo actualiza si detecta cambios reales (puertos conectados/desconectados).
        """
        try:
            # Detectar puertos actuales
            admx_ports = detect_admx2001_ports()
            usb_ports = get_preferred_usb_serial_ports()

            # Crear lista actual de dispositivos
            current_ports = []
            options = []

            # Agregar puertos ADMX2001 primero
            for port in admx_ports:
                port_info = {
                    'device': port.device,
                    'description': port.description[:30] if port.description else '',
                    'is_admx': True
                }
                current_ports.append(port_info)
                options.append({
                    'label': f" {port.device} - {port_info['description']}",
                    'value': port.device
                })

            # Agregar otros puertos USB compatibles, excluyendo ttyS* y similares
            for port in usb_ports:
                if port not in admx_ports:
                    port_info = {
                        'device': port.device,
                        'description': port.description if port.description else '',
                        'is_admx': False
                    }
                    current_ports.append(port_info)
                    options.append({
                        'label': f"{port.device} - {port_info['description']}",
                        'value': port.device
                    })

            # Comparar con caché - solo actualizar si hay cambios
            # Verificar si fue clic en refresh (siempre actualizar)
            triggered = ctx.triggered_id
            force_update = (triggered == 'refresh-ports-btn')
            
            if not force_update and cached_ports:
                # Comparar las listas de dispositivos
                cached_devices = [p['device'] for p in cached_ports]
                current_devices = [p['device'] for p in current_ports]
                
                # Si los dispositivos son los mismos, no actualizar
                if set(cached_devices) == set(current_devices):
                    raise PreventUpdate

            # Si no hay puertos, mostrar mensaje
            if not options:
                options = [{'label': i18n_t('conn.no_ports', lang), 'value': '', 'disabled': True}]
                return options, '', []
            
            # Determinar valor a seleccionar
            available_devices = [p['device'] for p in current_ports]
            
            # Mantener el valor actual si sigue disponible
            if current_value and current_value in available_devices:
                new_value = current_value
            else:
                # Si el valor actual ya no está disponible, seleccionar el primero
                new_value = available_devices[0] if available_devices else ''

            return options, new_value, current_ports

        except PreventUpdate:
            raise
        except Exception as e:
            logger.error(f"Error al detectar puertos seriales: {e}")
            return [{'label': f'Error: {str(e)[:40]}', 'value': '', 'disabled': True}], '', []

    # Callback para sincronizar checkbox de fase negativa con Store
    @app.callback(
        Output('phase-negative-store', 'data'),
        Input('phase-negative-check', 'value'),
        prevent_initial_call=False
    )
    def update_phase_negative_store(checkbox_value):
        """Actualiza el store cuando cambia el checkbox de fase negativa"""
        is_negative = 'negative' in checkbox_value if checkbox_value else False
        logger.debug(f" Fase negativa: {is_negative}")
        return is_negative

    # ── Callback: Estimador de tiempo de barrido en tiempo real ──────────────
    @app.callback(
        Output('sweep-time-estimate', 'children'),
        [Input('sweep-start',  'value'),
         Input('sweep-end',    'value'),
         Input('sweep-points', 'value'),
         Input('sweep-scale',  'value'),
         Input('sweep-mdelay', 'value'),
         Input('sweep-tdelay', 'value')],
        prevent_initial_call=False
    )
    def update_sweep_time_estimate(f_start, f_end, n_pts, scale, mdelay, tdelay):
        """Calcula y muestra el tiempo estimado del barrido en la UI."""
        from zoria.lib.utils import estimate_sweep_time, max_points_per_segment
        try:
            f_start  = float(f_start  or 100)
            f_end    = float(f_end    or 100000)
            n_pts    = int(n_pts      or 50)
            scale    = scale  or 'log'
            mdelay_v = float(mdelay   or 0) if (mdelay is not None and float(mdelay) >= 0) else 0.0
            tdelay_v = float(tdelay   or 0) if tdelay is not None else 0.0

            if f_start <= 0 or f_end <= 0 or f_start >= f_end or n_pts < 2:
                return ""

            info = estimate_sweep_time(f_start, f_end, n_pts,
                                       scale=scale,
                                       mdelay=mdelay_v,
                                       tdelay=tdelay_v)
            seg_rec = info['recommended_segments']
            seg_label = f"{seg_rec} seg." if seg_rec > 1 else "1 seg."

            # Advertencia si el barrido es muy largo
            total_s = info['total_seconds']
            if total_s > 3600:
                color = "text-danger"
                icon  = ""
            elif total_s > 300:
                color = "text-warning"
                icon  = "⏳"
            else:
                color = "text-success"
                icon  = "⏱"

            return html.Span(
                [f"{icon} ~{info['human_readable']}  ({seg_label})"],
                className=color,
                title=(f"Estimación basada en {n_pts} puntos. "
                       f"Punto más lento: {info['bottleneck_freq']:.4g} Hz "
                       f"→ {info['bottleneck_ms']:.0f} ms. "
                       f"Segmentos recomendados: {seg_rec}.")
            )
        except Exception:
            return ""
    # ─────────────────────────────────────────────────────────────────────────
    
    # Callback dedicado para actualizar gráficas cuando cambia la fase negativa
    @app.callback(
        [Output('bode-plot', 'figure', allow_duplicate=True),
         Output('nyquist-plot', 'figure', allow_duplicate=True)],
        Input('phase-negative-store', 'data'),
        State('sweep-data-store', 'data'),
        State('theme-store', 'data'),
        State('lang-store', 'data'),
        prevent_initial_call=True
    )
    def update_graphs_on_phase_change(negative_phase, stored_data, theme, lang):
        """Actualiza SOLO las gráficas cuando cambia el checkbox de fase negativa"""
        use_lang(lang)
        logger.debug(f"Actualizando gráficas por cambio de fase - negativa: {negative_phase}")
        
        if stored_data and len(stored_data.get('param', [])) > 0:
            logger.debug(f"Regenerando gráficas con fase {'negativa' if negative_phase else 'positiva'}")
            bode_fig, nyquist_fig = _build_sweep_figures(stored_data, negative_phase, theme)
            return bode_fig, nyquist_fig
        else:
            logger.debug(f"No hay datos para actualizar gráficas")
            raise PreventUpdate
    
    # Hidratar sweep-data-store desde localStorage antes de que el servidor lea el store vacío
    app.clientside_callback(
        """
        function(n) {
            try {
                var raw = localStorage.getItem('sweep-data-store');
                if (!raw) {
                    return window.dash_clientside.no_update;
                }
                var data = JSON.parse(raw);
                if (data && data.param && data.param.length > 0) {
                    return data;
                }
            } catch (e) {}
            return window.dash_clientside.no_update;
        }
        """,
        Output('sweep-data-store', 'data', allow_duplicate=True),
        Input('spa-bootstrap-interval', 'n_intervals'),
        prevent_initial_call=False,
    )

    # Restaurar gráficas cuando el store se hidrata o cambia (no solo al cambiar URL)
    @app.callback(
        [Output('bode-plot', 'figure', allow_duplicate=True),
         Output('nyquist-plot', 'figure', allow_duplicate=True)],
        [Input('sweep-data-store', 'data'),
         Input('phase-negative-store', 'data'),
         Input('url', 'pathname')],
        State('theme-store', 'data'),
        State('lang-store', 'data'),
        prevent_initial_call=False
    )
    def load_persistent_data(stored_data, phase_negative, pathname, theme, lang):
        """Restaura gráficas desde sweep-data-store tras hidratar localStorage."""
        use_lang(lang)
        if pathname != '/':
            raise PreventUpdate
        if _is_sweep_streaming_live():
            raise PreventUpdate

        stored_data = _normalize_sweep_data(stored_data)
        if stored_data.get('param'):
            logger.debug(f"Restaurando gráficas con {len(stored_data['param'])} puntos del Store")
            return _build_sweep_figures(stored_data, phase_negative, theme)

        # Sin datos persistidos: mantener figuras del layout (evita borrar antes de hidratar)
        logger.debug("Store vacío — esperando hidratación o sin medidas previas")
        raise PreventUpdate

    @app.callback(
        [Output('sweep-start', 'disabled'),
         Output('sweep-end', 'disabled'),
         Output('sweep-points', 'disabled'),
         Output('sweep-scale', 'disabled'),
         Output('sweep-trigger-frequency', 'disabled'),
         Output('sweep-trigger-count', 'disabled')],
        Input('sweep-trigger-check', 'value'),
        prevent_initial_call=False
    )
    def toggle_trigger_mode_controls(trigger_options):
        """Alterna controles entre barrido clásico y trigger de frecuencia fija."""
        trigger_enabled = 'trigger' in (trigger_options or [])
        return (
            False,
            False,
            False,
            False,
            True,
            not trigger_enabled,
        )
    
    # =========================================================================
    # CALLBACKS DE CONEXIÓN DEL SIDEBAR
    # =========================================================================
    # Los callbacks de conexión del sidebar (sidebar_connection_handler,
    # monitor_connection_health, trigger_auto_connect) ahora están registrados
    # globalmente en app.py para estar disponibles en todas las páginas.

    # Callback para ventana de conexión (abrir/cerrar) - solo controles internos del modal
    @app.callback(
        Output('connect-modal', 'style', allow_duplicate=True),
        Input('connect-modal-close', 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_connect_modal(close_clicks):
        """Controla el cierre del modal de conexión ADMX2001"""
        if close_clicks and close_clicks > 0:
            return {'display': 'none'}
        raise PreventUpdate
    
    # Abrir modal desde botón del sidebar (clientside) - CRÍTICO: actualiza el prop de React
    # para que el cierre funcione. La apertura directa con JS baja bypassea React y rompe el close.
    app.clientside_callback(
        """
        function(n) {
            if (!n || n <= 0) return window.dash_clientside.no_update;
            if (window.location.pathname !== '/') return window.dash_clientside.no_update;
            return {'display': 'flex', 'width': '380px', 'height': 'auto'};
        }
        """,
        Output('connect-modal', 'style', allow_duplicate=True),
        Input('sidebar-config-btn', 'n_clicks'),
        prevent_initial_call=True
    )

    # Inicializar ventana arrastrable de conexión (clientside)
    app.clientside_callback(
        """
        function(style) {
            if (style && (style.display === 'flex' || style.display === 'block')) {
                // Dar tiempo a que el DOM se actualice
setTimeout(function() {
                     if (window.DraggableWindows && !window.DraggableWindows.isInitialized('connect-modal')) {
                         window.DraggableWindows.init('connect-modal', 'connect-modal-header', {width: 380, height: 420});
                         window.DraggableWindows.show('connect-modal');
                     } else if (window.DraggableWindows) {
                         window.DraggableWindows.show('connect-modal');
                     }
                     if (typeof enableFocusTrap === 'function') {
                         enableFocusTrap('connect-modal');
                     }
                 }, 100);
            }
            return 1;
        }
        """,
        Output('connect-modal-dummy', 'data'),
        Input('connect-modal', 'style'),
        prevent_initial_call=True
    )
    
    # Callback para conectar desde el modal (solo disponible en Dashboard)
    @app.callback(
        [Output('sidebar-connection-text', 'children', allow_duplicate=True),
         Output('sidebar-connection-dot', 'className', allow_duplicate=True),
         Output('sidebar-device-port', 'children', allow_duplicate=True),
         Output('sidebar-disconnect-btn', 'disabled', allow_duplicate=True),
         Output('connection-error-trigger', 'data', allow_duplicate=True),
         Output('connection-success-trigger', 'data', allow_duplicate=True),
         Output('connect-modal', 'style', allow_duplicate=True)],
        [Input('connect-btn', 'n_clicks'),
         Input('disconnect-modal-btn', 'n_clicks')],
        [State('serial-ports', 'value'),
         State('lang-store', 'data')],
        prevent_initial_call=True
    )
    def modal_connection_handler(connect_clicks, disconnect_clicks, port, lang):
        """
        Callback de conexión desde el modal (solo disponible en Dashboard):
        - Conexión manual desde modal (connect-btn)
        - Desconexión desde modal (disconnect-modal-btn)
        """
        
        triggered = ctx.triggered_id
        logger.info(f"Modal connection handler triggered by: {triggered}")
        
        # Verificar que el trigger sea válido
        if not triggered or triggered not in ['connect-btn', 'disconnect-modal-btn']:
            logger.warning(f"Modal connection handler: trigger inválido {triggered}")
            raise PreventUpdate
        
        # CRÍTICO: Ignorar disparos por re-montaje SPA (n_clicks=0 al navegar a la página).
        # prevent_initial_call=True solo protege el arranque inicial de la app, NO la
        # navegación SPA donde los componentes se remontan con n_clicks=0 pero Dash
        # igual dispara el callback porque los componentes son "nuevos" para React.
        if triggered == 'connect-btn' and (not connect_clicks or connect_clicks <= 0):
            raise PreventUpdate
        if triggered == 'disconnect-modal-btn' and (not disconnect_clicks or disconnect_clicks <= 0):
            raise PreventUpdate
        
        # ===== DESCONEXIÓN =====
        if triggered == 'disconnect-modal-btn':
            try:
                if device_state.device:
                    device_state.device.close()
                device_state.set_device(None, False)
                logger.info("Dispositivo desconectado desde modal")
                return (status_label('conn.disconnected', lang), "connection-pulse disconnected",
                        "ADMX2001", True, False, False, {'display': 'none'})
            except Exception as e:
                logger.error(f"Error desconectando: {e}")
                # NO activar error modal - desconexión fallida no es crítica
                return (status_label('conn.error', lang), "connection-pulse error",
                        "ADMX2001", True, False, False, {'display': 'none'})
        
        # ===== CONEXIÓN MANUAL =====
        if triggered == 'connect-btn':
            if not port or port == '':
                logger.warning("Intento de conexión sin puerto seleccionado")
                # NO activar error modal - solo es una validación de formulario
                return (status_label('conn.select_port', lang), "connection-pulse disconnected",
                        "ADMX2001", True, False, False, {'display': 'flex'})
            
            if not device_state.is_background_io_allowed():
                logger.warning("Sesión exclusiva activa, omitiendo conexión manual")
                return (status_label('conn.busy', lang), "connection-pulse disconnected",
                        "ADMX2001", True, False, False, {'display': 'flex'})

            # Adquirir lock para evitar conexiones simultáneas
            if not device_state._operation_lock.acquire(blocking=False):
                logger.warning("Otra operación en curso, saltando conexión manual")
                return (status_label('conn.busy', lang), "connection-pulse disconnected",
                        "ADMX2001", True, False, False, {'display': 'flex'})
            
            try:
                logger.info(f"Conectando manualmente a {port}...")
                new_device = ADMX2001(port, baudrate=115200, timeout=5.0)
                device_state.set_device(new_device, True)
                new_device.set_mdelay(1)
                new_device.set_tdelay(0)
                logger.info(f"Conectado a {port}")
                return (status_label('conn.connected', lang), "connection-pulse connected",
                    port, False, False, True, {'display': 'none'})
            except Exception as e:
                logger.error(f"Error conectando manualmente: {e}")
                # SÍ activar error modal - falló una conexión manual explícita
                return (status_label('conn.error', lang), "connection-pulse error",
                    "ADMX2001", True, True, False, {'display': 'flex'})
            finally:
                # Liberar lock de operación
                device_state._operation_lock.release()
        
        raise PreventUpdate
    
    # Callback para controlar el interval de autoconexión según visibilidad del modal
    @app.callback(
        Output('connection-status-interval', 'disabled', allow_duplicate=True),
        Input('connect-modal', 'style'),
        State('connection-status-interval', 'disabled'),
        prevent_initial_call=True
    )
    def control_connection_interval(modal_style, current_disabled):
        """
        Controla el interval de autoconexión:
        - Habilitado solo cuando el modal está visible
        - Deshabilitado cuando el modal está cerrado (para evitar bucles)
        """
        if not modal_style:
            return True  # Deshabilitar si no hay estilo
        
        is_visible = modal_style.get('display') != 'none'
        
        # Habilitar interval solo si el modal está visible
        should_be_disabled = not is_visible
        
        # Solo actualizar si cambió el estado
        if should_be_disabled != current_disabled:
            return should_be_disabled
        
        raise PreventUpdate

    # Callback para gestionar barrido y actualizar gráficos
    @app.callback(
        [Output('bode-plot', 'figure'),
         Output('nyquist-plot', 'figure'),
         Output('sweep-progress-panel', 'style'),
         Output('sweep-progress-bar', 'style'),
         Output('sweep-progress-label', 'children'),
         Output('sweep-progress-track', 'aria-valuenow'),
         Output('sweep-status', 'children'),
         Output('sweep-frequency-info', 'children'),
         Output('sweep-data-store', 'data'),
         Output('sweep-completed-trigger', 'data'),
         Output('sweep-interval', 'disabled'),
         Output('sweep-streaming-interval', 'disabled')],
        [Input('sweep-interval', 'n_intervals'),
         Input('sweep-btn', 'n_clicks'),
         Input('cancel-sweep-btn', 'n_clicks')],
        [State('sweep-start', 'value'),
         State('sweep-end', 'value'),
         State('sweep-points', 'value'),
         State('sweep-scale', 'value'),
         State('sweep-display-mode', 'value'),
         State('sweep-mdelay', 'value'),
         State('sweep-tdelay', 'value'),
         State('sweep-magnitude', 'value'),
         State('sweep-gain-ch0', 'value'),
         State('sweep-gain-ch1', 'value'),
         State('sweep-trigger-check', 'value'),
         State('sweep-trigger-frequency', 'value'),
         State('sweep-trigger-count', 'value'),
         State('phase-negative-store', 'data'),
         State('sweep-data-store', 'data'),
         State('theme-store', 'data'),
         State('lang-store', 'data')],
        prevent_initial_call=True
    )
    def manage_sweep(n_intervals, sweep_clicks, cancel_clicks,
                     start, end, points, scale, display_mode, mdelay, tdelay, magnitude,
                     gain_ch0, gain_ch1,
                     trigger_options, trigger_frequency, trigger_count,
                     negative_phase, stored_data, theme, lang):
        """Gestiona el barrido de frecuencia y actualización de gráficos"""
        use_lang(lang)
        global sweep_thread, sweep_data, sweep_progress, sweep_completed_successfully

        # Dash puede unir el clic con un tick del interval en una sola llamada, y
        # triggered_id solo da el primero: buscar antes los botones para no perderlos.
        sources = ctx.triggered_prop_ids.values()
        triggered = next(
            (btn for btn in ('cancel-sweep-btn', 'sweep-btn') if btn in sources),
            ctx.triggered_id,
        )
        theme = _resolve_theme_name(theme)
        stored_data = _normalize_sweep_data(stored_data)
        streaming_live = _is_sweep_streaming_live()

        # Obtener el ID del elemento que disparó el callback
        logger.debug(f"Callback manage_sweep ejecutado - interval: {n_intervals}, triggered: {triggered}, negative_phase: {negative_phase}")

        # Inicializar variables básicas
        sweep_completed_trigger = False
        has_new_data = False
        # Durante streaming en vivo solo poll actualiza el store; las figuras las pinta
        # render_sweep_plots_from_store (un solo callback, sin carrera con manage_sweep).
        if streaming_live:
            bode_fig = dash.no_update
            nyquist_fig = dash.no_update
        elif len(stored_data.get('param', [])) > 0:
            bode_fig, nyquist_fig = _build_sweep_figures(stored_data, negative_phase, theme)
        else:
            bode_fig = create_empty_figure(theme=theme)
            nyquist_fig = create_empty_figure(theme=theme)
        
        total_points = points or 50
        sweep_completed = False
        graphs_updated = False  # Bandera para saber si se actualizaron las gráficas durante procesamiento

        # Estado UI por defecto (evita NameError en returns tempranos)
        progress_value = sweep_progress
        progress_style = {'width': f'{sweep_progress}%'}
        progress_label = f"{sweep_progress}%"
        panel_visible = False
        freq_info = _sweep_freq_info(stored_data)
        status_text = i18n_t('dash.status.ready')
        streaming_interval_disabled = True
        
        # NO sobrescribir progress/status durante procesamiento de cola
        # Esto evita sobrescribir valores actualizados durante el procesamiento de mensajes
        
        # Control del interval: Determinar estado basándose en thread y cola
        # El interval debe estar habilitado si hay un sweep activo O mensajes pendientes
        # Un barrido cancelado puede seguir vivo unos segundos mientras el equipo aborta
        cancelled = stop_sweep.is_set()
        if cancelled:
            status_text = i18n_t('dash.status.cancelled')
            panel_visible = True
        thread_alive = sweep_thread and sweep_thread.is_alive() and not cancelled
        queue_has_messages = not sweep_queue.empty()
        has_active_sweep = thread_alive or queue_has_messages
        interval_disabled = not has_active_sweep  # Disabled = True cuando NO hay sweep activo
        
        logger.debug(f"Estado: Thread alive={thread_alive}, Queue has msgs={queue_has_messages}, Active sweep={has_active_sweep}, Interval disabled={interval_disabled}")

        # CRÍTICO: Mantener panel oculto hasta que haya sweep activo

        # Procesar mensajes de la cola si hay un sweep activo o mensajes pendientes
        if has_active_sweep:
            try:
                panel_visible = True
                progress_style = {'width': f'{sweep_progress}%'}
                progress_label = f"{sweep_progress}%"
                freq_info = _sweep_freq_info(stored_data)
                status_text = i18n_t('dash.status.processing')
                sweep_completed = False  # Flag local para detectar completado en ESTA ejecución
                
                # Usar progreso anterior
                progress_value = sweep_progress
                logger.debug(f"Progreso actual: {progress_value}%")
                logger.debug(f"  Thread alive: {sweep_thread and sweep_thread.is_alive()}, Queue size: {sweep_queue.qsize()}")

                # Procesar cola de sweep para actualizar progreso
                current_point = 0
                has_new_data = False

                # ELIMINADO: Procesamiento de mensajes 'current' - el progreso ahora se maneja 100% por streaming
                # Solo procesamos 'completed' y 'error' de la cola
                if not sweep_queue.empty():
                    try:
                        data = sweep_queue.get_nowait()
                        logger.debug(f"CALLBACK: Recibido mensaje de cola: {list(data.keys())}")
                        has_new_data = True
                        
                        # SOLO procesar 'completed' y 'error', ignorar 'current'
                        if 'current' in data:
                            # IGNORAR - el progreso lo maneja poll_sweep_streaming
                            logger.debug(f"[manage_sweep] Mensaje 'current' ignorado - progreso manejado por streaming")
                            pass

                        elif 'completed' in data:
                            # CRÍTICO: Actualizar TODAS las variables de progreso al 100%
                            progress_value = 100  # aria-valuenow
                            sweep_progress = 100  # variable global
                            progress_style = {'width': '100%'}  # ancho visual
                            progress_label = "100%"
                            
                            if data.get('mode') == 'trigger':
                                status_text = i18n_t('dash.trigger_completed').replace('{n}', str(data.get('runs', 1))).replace('{pts}', str(data['points']))
                            else:
                                status_text = i18n_t('dash.sweep_completed_points').replace('{n}', str(data['points']))
                            sweep_completed = True
                            sweep_completed_successfully = True
                            panel_visible = True
                            
                            device_state.end_sweep_streaming()
                            logger.debug(f"Sweep streaming finalizado desde callback (redundancia)")
                            
                            logger.debug(f"BARRIDO COMPLETADO: 100%")
                            # Forzar actualización inmediata de gráficos cuando se completa el sweep
                            if sweep_data and sweep_data.get('param') and len(sweep_data['param']) > 0:
                                try:
                                    stored_data = {
                                        'param': sweep_data['param'].copy(),
                                        'z_real': sweep_data['z_real'].copy(),
                                        'z_imag': sweep_data['z_imag'].copy(),
                                        'z_mag': sweep_data['z_mag'].copy(),
                                        'phase': sweep_data['phase'].copy(),
                                        'runs': [dict(run) for run in sweep_data.get('runs', [])],
                                        'trigger_enabled': sweep_data.get('trigger_enabled', False),
                                        'scale': sweep_data.get('scale', 'log'),
                                    }
                                    bode_fig, nyquist_fig = _build_sweep_figures(
                                        stored_data, negative_phase, theme,
                                    )
                                    graphs_updated = True
                                    sweep_completed_trigger = True
                                except Exception:
                                    bode_fig = create_empty_figure(i18n_t('dash.empty_bode_error'), theme)
                                    nyquist_fig = create_empty_figure(i18n_t('dash.empty_nyquist_error'), theme)
                                    sweep_completed_trigger = False
                            
                            interval_disabled = True
                            streaming_interval_disabled = True
                            freq_info = _sweep_freq_info(stored_data, len(stored_data.get('param', [])), data.get('points'))
                            logger.debug(f" RETORNANDO: intervals detenidos, {len(stored_data['param'])} puntos guardados")
                            return (
                                bode_fig, nyquist_fig, _sweep_panel_style(True),
                                progress_style, progress_label, str(progress_value),
                                status_text, freq_info, stored_data,
                                sweep_completed_trigger, interval_disabled, streaming_interval_disabled,
                            )

                        elif 'error' in data:
                            error_phase = data.get('phase', 'unknown')
                            if error_phase == 'config':
                                logger.warning(f"Error durante CONFIGURACIÓN de sweep: {data.get('message', '')}")
                            elif error_phase == 'acquisition':
                                logger.warning(f"Error durante ADQUISICIÓN de sweep: {data.get('message', '')}")
                            elif error_phase == 'postprocess':
                                logger.warning(f"Error durante POSTPROCESADO de sweep: {data.get('message', '')}")
                            else:
                                logger.warning(f"Error en sweep (fase no clasificada): {data.get('message', '')}")

                            panel_visible = True
                            sweep_progress = 0
                            progress_value = 0
                            progress_style = {'width': '0%'}
                            progress_label = "0%"
                            freq_info = ''

                            # Traducir errores técnicos a mensajes accionables
                            raw_msg = data.get('message', '')
                            if 'debe ser menor que end' in raw_msg or ('start' in raw_msg and 'end' in raw_msg):
                                status_text = (
                                    "⚠️ Frec. Inicial igual a Frec. Final en un segmento "
                                    "interno. Reduce el número de puntos o amplía el rango de frecuencia."
                                )
                            elif 'saturaci' in raw_msg.lower() or 'saturat' in raw_msg.lower() or 'measurement failed' in raw_msg.lower():
                                status_text = (
                                    "⚠️ Saturación ADC: la señal de excitación es demasiado alta para el DUT. "
                                    "El sistema intentó reducir la magnitud automáticamente sin éxito. "
                                    "Prueba: 1) Ajustar CH0/CH1 en la configuración del barrido (valores 0-3), "
                                    "2) Reducir el campo Magnitud (ej. 0.2 V), "
                                    "3) Verificar que el DUT esté bien conectado. "
                                    "Consulta la tabla de rangos en la documentación (Selección de Rango)."
                                )
                            elif 'ValidationError' in raw_msg or 'rango' in raw_msg.lower():
                                status_text = (
                                    "⚠️ Parámetros fuera del rango del ADMX2001 "
                                    "(0.2 Hz – 10 MHz). Revisa Frec. Inicial, Frec. Final y Puntos."
                                )
                            elif 'timeout' in raw_msg.lower() or 'timed out' in raw_msg.lower():
                                status_text = (
                                    "⏱️ Timeout de adquisición. Prueba reducir el número de puntos "
                                    "o aumentar M.Delay y T.Delay para frecuencias muy bajas."
                                )
                            elif 'not connected' in raw_msg.lower() or 'device' in raw_msg.lower():
                                status_text = (
                                    "⚠️ Dispositivo desconectado durante el barrido. "
                                    "Reconecta el ADMX2001 y repite."
                                )
                            else:
                                status_text = f"❌ Error ({error_phase}): {raw_msg}"

                            interval_disabled = True
                            streaming_interval_disabled = True
                            
                            device_state.end_sweep_streaming()
                            stored_data = {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': []}
                            bode_fig = create_empty_figure(theme=theme)
                            nyquist_fig = create_empty_figure(theme=theme)
                            logger.warning(f"Error en sweep - intervals detenidos, datos parciales limpiados")
                            return (
                                bode_fig, nyquist_fig, _sweep_panel_style(True),
                                progress_style, progress_label, str(progress_value),
                                status_text, freq_info, stored_data,
                                False, interval_disabled, streaming_interval_disabled,
                            )

                    except Exception as e:
                        # Si hay error procesando el mensaje, simplemente mantener estado actual
                        pass

            except (BrokenPipeError, OSError) as exc:
                if not _is_broken_pipe(exc):
                    raise
            except Exception as e:
                if _is_broken_pipe(e):
                    pass
                else:
                    try:
                        logger.warning(f"Error en callback manage_sweep (mantenimiento estado): {e}")
                        import traceback
                        traceback.print_exc()
                    except (BrokenPipeError, OSError):
                        pass  # Ignorar si no se puede imprimir
                    empty_bode = create_empty_figure(i18n_t('dash.empty_bode_error'))
                    empty_nyquist = create_empty_figure(i18n_t('dash.empty_nyquist_error'))
                    return (empty_bode, empty_nyquist, _sweep_panel_style(True), {'width': '0%'}, "0%", "0",
                            f"Error interno: {str(e)}", '', {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': []}, False,
                            True, True)

        try:
            # Iniciar sweep
            if triggered == 'sweep-btn':
                # Usar device_state global en lugar de variables locales
                if not device_state.device or not device_state.is_connected:
                    status_text = i18n_t('dash.err_no_device')
                    progress_style = {'width': '0%'}
                    progress_label = "0%"
                    return (
                        bode_fig, nyquist_fig, _sweep_panel_style(True),
                        progress_style, progress_label, "0", status_text, '',
                        stored_data, False, True, True,
                    )

                try:
                    # Tomar valores ACTUALES de los inputs, con fallback a valores por defecto
                    start = float(start or 100)
                    end = float(end or 100000)
                    points = int(points or 50)
                    scale = scale or 'log'
                    trigger_enabled = 'trigger' in (trigger_options or [])
                    trigger_count = int(trigger_count) if trigger_count is not None else 1
                    
                    # Log de los parámetros que se van a usar
                    logger.debug(f"PARÁMETROS DEL BARRIDO:")
                    logger.debug(f"   - Frecuencia inicial: {start} Hz")
                    logger.debug(f"   - Frecuencia final: {end} Hz")
                    logger.debug(f"   - Número de puntos: {points}")
                    logger.debug(f"   - Escala: {scale}")
                    logger.debug(f"   - Trigger habilitado: {trigger_enabled}")
                    logger.debug(f"   - Conteo trigger: {trigger_count}")
                    logger.debug(f"   - Modo de visualización: {display_mode}")
                    logger.debug(f"   - Magnitud: {magnitude}")
                    logger.debug(f"   - Retardo medición: {mdelay}")
                    logger.debug(f"   - Retardo trigger: {tdelay}")

                    # Validar límites del equipo ADMX2001: 0.2 Hz - 10 MHz
                    min_freq = 0.2
                    max_freq = 10000000

                    if start < min_freq or start > max_freq:
                        status_text = i18n_t('dash.freq_range_error').replace('{which}', i18n_t('dash.freq_start_label')).replace('{min}', str(min_freq)).replace('{max}', str(max_freq/1000000))
                        return (
                            bode_fig, nyquist_fig, _sweep_panel_style(True),
                            {'width': '0%'}, "0%", "0", status_text, '',
                            stored_data, False, True, True,
                        )

                    if end < min_freq or end > max_freq:
                        status_text = i18n_t('dash.freq_range_error').replace('{which}', i18n_t('dash.freq_end_label')).replace('{min}', str(min_freq)).replace('{max}', str(max_freq/1000000))
                        return (
                            bode_fig, nyquist_fig, _sweep_panel_style(True),
                            {'width': '0%'}, "0%", "0", status_text, '',
                            stored_data, False, True, True,
                        )

                    if trigger_enabled:
                        if trigger_count < 1:
                            status_text = i18n_t('dash.err_trigger_count')
                            return (
                                bode_fig, nyquist_fig, _sweep_panel_style(True),
                                {'width': '0%'}, "0%", "0", status_text, '',
                                stored_data, False, True, True,
                            )

                    if start >= end:
                        status_text = (
                            f"\u26a0\ufe0f Frec. Inicial ({start:.4g} Hz) debe ser menor que "
                            f"Frec. Final ({end:.4g} Hz). "
                            "Corrige los campos e inténtalo de nuevo."
                        )
                        return (
                            bode_fig, nyquist_fig, _sweep_panel_style(True),
                            {'width': '0%'}, "0%", "0", status_text, '',
                            stored_data, False, True, True,
                        )

                    if not trigger_enabled and points < 2:
                        status_text = i18n_t('dash.err_invalid_params')
                        return (
                            bode_fig, nyquist_fig, _sweep_panel_style(True),
                            {'width': '0%'}, "0%", "0", status_text, '',
                            stored_data, False, True, True,
                        )

                    # Crear configuración con los valores actuales
                    config = {
                        'start': start,
                        'end': end,
                        'points': points,
                        'scale': scale,
                        'display_mode': display_mode or 6,
                        'average': measurement_config.get('average', 1),
                        'mdelay': mdelay if mdelay is not None else -1,
                        'tdelay': tdelay if tdelay is not None else 0,
                        'magnitude': magnitude or 'auto',
                        'ch0_gain': _normalize_gain_channel(gain_ch0, 0),
                        'ch1_gain': _normalize_gain_channel(gain_ch1, 0),
                        'trigger_enabled': trigger_enabled,
                        'trigger_count': trigger_count,
                    }

                    if not device_state.is_background_io_allowed():
                        session = device_state.get_exclusive_session()
                        label = (
                            'terminal CLI'
                            if session == 'terminal'
                            else 'wizard de calibración'
                        )
                        status_text = (
                            f'Dispositivo reservado ({label}). '
                            'Cierre la sesión activa para barrer.'
                        )
                        return (
                            bode_fig, nyquist_fig, _sweep_panel_style(True),
                            progress_style, progress_label, str(progress_value),
                            status_text, '', stored_data,
                            False, True, True,
                        )

                    if sweep_thread and stop_sweep.is_set():
                        # Barrido recién cancelado: darle tiempo a abortar en el equipo
                        sweep_thread.join(timeout=15.0)

                    if sweep_thread and sweep_thread.is_alive():
                        logger.debug(f"BARRIDO YA EN PROGRESO - Ignorando solicitud duplicada")
                        status_text = i18n_t('dash.status.already_running')
                        return (
                            bode_fig, nyquist_fig, _sweep_panel_style(True),
                            progress_style, progress_label, str(progress_value),
                            status_text, _sweep_freq_info(stored_data),
                            stored_data, False, False, False,
                        )
                    
                    # Pre-iniciar streaming ANTES del thread para que poll_sweep_streaming
                    # no deshabilite el interval mientras el worker adquiere el lock.
                    total_stream_points = (
                        points * trigger_count if trigger_enabled else points
                    )
                    device_state.clear_sweep_buffer()
                    device_state.start_sweep_streaming(total_stream_points)

                    # Descartar mensajes de un barrido anterior (p. ej. el aviso de
                    # cancelación): si no, el nuevo los leería como propios y fallaría.
                    _drain_sweep_queue()

                    # Iniciar nuevo barrido
                    stop_sweep.clear()

                    # Limpiar datos previos para que el nuevo sweep inicie con gráficas vacías
                    stored_data = {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': []}
                    bode_fig = create_empty_figure(theme=theme)
                    nyquist_fig = create_empty_figure(theme=theme)
                    
                    # Mantener stored_data para que los gráficos NO desaparezcan
                    # Los nuevos puntos llegarán vía poll_sweep_streaming
                    logger.debug(f"Iniciando thread de barrido con configuración:")
                    logger.debug(f"   Ganancia fija CH0={config['ch0_gain']}, CH1={config['ch1_gain']}")
                    logger.debug(f"   Config completa: {config}")
                    sweep_thread = threading.Thread(target=sweep_worker, args=(config,), daemon=True)
                    sweep_progress = 0  # Reiniciar progreso solo cuando se inicia un nuevo thread
                    sweep_completed_successfully = False  # Resetear estado de completado
                    sweep_thread.start()
                    logger.debug(f" Thread de barrido iniciado correctamente")

                    progress_value = 0
                    progress_style = {'width': '0%'}
                    progress_label = "0%"
                    freq_info = _sweep_freq_info({}, 0, total_stream_points)
                    if trigger_enabled:
                        status_text = i18n_t('dash.starting_trigger_msg').replace('{n}', str(trigger_count))
                    else:
                        status_text = i18n_t('dash.status.starting')
                    interval_disabled = False
                    streaming_interval_disabled = False

                    return (
                        bode_fig, nyquist_fig, _sweep_panel_style(True),
                        progress_style, progress_label, str(progress_value),
                        status_text, freq_info, stored_data,
                        False, interval_disabled, streaming_interval_disabled,
                    )

                except Exception as e:
                    status_text = i18n_t('dash.error_detail').replace('{err}', str(e))
                    return (
                        bode_fig, nyquist_fig, _sweep_panel_style(True),
                        {'width': '0%'}, "0%", "0", status_text, '',
                        stored_data, False, True, True,
                    )

            elif triggered == 'cancel-sweep-btn':
                stop_sweep.set()
                sweep_progress = 0
                interval_disabled = True
                streaming_interval_disabled = True
                status_text = i18n_t('dash.status.cancelled')
                sweep_completed_successfully = False
                device_state.end_sweep_streaming()

                return (
                    bode_fig, nyquist_fig, _sweep_panel_style(True),
                    {'width': '0%'}, "0%", "0", status_text, '',
                    stored_data, False, interval_disabled, streaming_interval_disabled,
                )

            if has_active_sweep:
                panel_visible = True
                streaming_interval_disabled = False
                interval_disabled = False
                if status_text == i18n_t('dash.status.ready'):
                    status_text = i18n_t('dash.status.processing')
            else:
                if status_text == i18n_t('dash.status.ready'):
                    panel_visible = False
                streaming_interval_disabled = True
                interval_disabled = True

            logger.debug(f" Valores finales - Progress: {progress_value}%, Style width: {progress_style.get('width')}, Label: {progress_label}")
            
            # Actualizar gráficos solo cuando NO hay streaming en vivo (poll lo hace)
            stored_points = len(stored_data.get('param', []))
            sweep_points = len(sweep_data.get('param', [])) if sweep_data else 0
            if (not graphs_updated or not has_active_sweep) and not streaming_live:
                if stored_points > 0:
                    data_source = stored_data
                    source_name = 'stored_data (persistente)'
                elif sweep_points > 0:
                    data_source = sweep_data
                    source_name = 'sweep_data (activo)'
                else:
                    data_source = None
                    source_name = 'ninguna'
                
                if data_source and len(data_source.get('param', [])) > 0:
                    bode_fig, nyquist_fig = _build_sweep_figures(data_source, negative_phase, theme)
            
            # Log de control del interval para debugging
            logger.debug(f"Return interval state - Thread alive: {sweep_thread and sweep_thread.is_alive()}, Queue empty: {sweep_queue.empty()}, Interval disabled: {interval_disabled}")
            
            if not has_new_data and sweep_thread and sweep_thread.is_alive():
                return (
                    dash.no_update, dash.no_update,
                    _sweep_panel_style(True),
                    dash.no_update, dash.no_update, dash.no_update,
                    status_text, dash.no_update,
                    dash.no_update, sweep_completed_trigger,
                    interval_disabled, streaming_interval_disabled,
                )

            return (
                bode_fig, nyquist_fig, _sweep_panel_style(panel_visible),
                progress_style, progress_label, str(progress_value),
                status_text, freq_info, stored_data,
                sweep_completed_trigger, interval_disabled, streaming_interval_disabled,
            )

        except (BrokenPipeError, OSError) as exc:
            if not _is_broken_pipe(exc):
                raise
            return (
                dash.no_update, dash.no_update,
                dash.no_update, dash.no_update, dash.no_update, dash.no_update,
                i18n_t('dash.status.ready'), dash.no_update,
                dash.no_update, False, True, True,
            )
        except Exception as e:
            if _is_broken_pipe(e):
                return (
                    dash.no_update, dash.no_update,
                    dash.no_update, dash.no_update, dash.no_update, dash.no_update,
                    i18n_t('dash.status.ready'), dash.no_update,
                    dash.no_update, False, True, True,
                )
            try:
                logger.error("Error en callback manage_sweep: %s", e)
            except (BrokenPipeError, IOError, OSError):
                pass
            empty_bode = create_empty_figure(i18n_t('dash.empty_bode_error'))
            empty_nyquist = create_empty_figure(i18n_t('dash.empty_nyquist_error'))
            err = i18n_t('dash.internal_error').replace('{err}', str(e))
            return (
                empty_bode, empty_nyquist, _sweep_panel_style(True),
                {'width': '0%'}, "0%", "0", err, '',
                {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': []},
                False, True, True,
            )

    # Callback para alternar tema de gráficos y página completa
    @app.callback(
        [Output('theme-store', 'data'),
         Output('theme-icon', 'className'),
         Output('theme-toggle-label', 'children'),
         Output('bode-plot', 'figure', allow_duplicate=True),
         Output('nyquist-plot', 'figure', allow_duplicate=True)],
        Input('theme-toggle-btn', 'n_clicks'),
        [State('theme-store', 'data'),
         State('sweep-data-store', 'data'),
         State('phase-negative-store', 'data'),
         State('lang-store', 'data')],
        prevent_initial_call=True
    )
    def toggle_chart_theme(n_clicks, current_theme, stored_data, negative_phase, lang):
        """Alterna entre tema oscuro y claro para los gráficos y la UI completa"""
        use_lang(lang)
        if not n_clicks:
            raise PreventUpdate
        if current_theme == 'dark':
            new_theme = 'light'
            # En light mode → el botón mostrará opción de volver a oscuro
            icon_class = 'fas fa-moon'
            label = _theme_label('dash.btn_theme_dark')
        else:
            new_theme = 'dark'
            # En dark mode → el botón mostrará opción de cambiar a claro
            icon_class = 'fas fa-sun'
            label = _theme_label('dash.btn_theme_light')

        logger.info(f"Cambiando tema: {current_theme} → {new_theme}")

        # Actualizar gráficos con el nuevo tema si hay datos
        if stored_data and len(stored_data.get('param', [])) > 0:
            bode_fig, nyquist_fig = _build_sweep_figures(stored_data, negative_phase, new_theme)
        else:
            bode_fig = create_empty_figure(i18n_t('dash.sweep_empty_title'), new_theme, hint=True)
            nyquist_fig = create_empty_figure(i18n_t('dash.sweep_empty_title'), new_theme, hint=True)

        return new_theme, icon_class, label, bode_fig, nyquist_fig

    # Callback para actualizar icono y label del tema al cargar página
    @app.callback(
        [Output('theme-icon', 'className', allow_duplicate=True),
         Output('theme-toggle-label', 'children', allow_duplicate=True)],
        [Input('url', 'pathname'),
         Input('theme-store', 'data')],
        prevent_initial_call=False
    )
    def update_theme_icon_on_load(pathname, theme):
        """Actualiza el icono y label del botón — siempre refleja el estado SIGUIENTE"""
        if theme == 'light':
            # Estamos en modo claro → botón ofrece cambiar a oscuro
            return 'fas fa-moon', _theme_label('dash.btn_theme_dark')
        else:
            # Estamos en modo oscuro (default) → botón ofrece cambiar a claro
            return 'fas fa-sun', _theme_label('dash.btn_theme_light')
    
    # Callback para resetear trigger de conexión exitosa después de mostrar la notificación
    @app.callback(
        Output('connection-success-trigger', 'data', allow_duplicate=True),
        Input('connection-success-trigger', 'data'),
        prevent_initial_call=True
    )
    def reset_connection_success_trigger(trigger):
        """Resetea el trigger después de mostrarse para permitir futuras notificaciones"""
        if trigger is True:
            return False
        raise PreventUpdate

    # Callback para resetear trigger de error de conexión después de mostrar la alerta
    @app.callback(
        Output('connection-error-trigger', 'data', allow_duplicate=True),
        Input('connection-error-trigger', 'data'),
        prevent_initial_call=True
    )
    def reset_connection_error_trigger(trigger):
        """Resetea el trigger después de mostrarse para evitar alertas repetidas."""
        if trigger is True:
            return False
        raise PreventUpdate
    
    # Callback para notificación de conexión exitosa (Toast)
    @SPA_NOTIFY.update(
        Input('connection-success-trigger', 'data'),
        State('lang-store', 'data'),
        prevent_initial_call=True
    )
    def notify_connection_success(trigger, lang, store):
        """Muestra toast de éxito cuando el dispositivo se conecta"""
        logger.debug(f"notify_connection_success ejecutado - trigger: {trigger}")
        # Solo mostrar notificación si el trigger es explícitamente True
        if trigger is True:
            notyf = Notyf(
                message=(f"{i18n_t('dash.alert.connected_title', lang)} - "
                         f"{i18n_t('dash.alert.connected_body', lang)}"),
                type='success'
            )
            logger.debug("Retornando notificación de conexión exitosa")
            return notyf.report()
        return NOUPDATE
    
    # Callback para alerta de error de conexión (SweetAlert)
    @SPA_ALERT.update(Input('connection-error-trigger', 'data'), State('lang-store', 'data'))
    def alert_connection_error(trigger, lang, store):
        """
        Muestra alerta de error cuando falla la conexión.
        Solo se activa si el trigger es True (conexión manual fallida).
        """
        logger.info(f"[DEBUG] alert_connection_error ejecutado con trigger={trigger}, type={type(trigger)}")
        
        # Protección temporal: no mostrar errores en los primeros 3 segundos
        time_since_start = time.time() - APP_START_TIME
        if time_since_start < 3:
            logger.info(f"[DEBUG] Ignorando error - app inicio hace {time_since_start:.1f}s (< 3s)")
            return NOUPDATE
        
        # Solo mostrar alerta si es explícitamente True (no False inicial, no None)
        if trigger is True:
            logger.warning("Mostrando modal de error de conexión")
            alert = Alert(
                i18n_t('dash.alert.error_title', lang),
                i18n_t('dash.alert.error_body', lang),
                icon='error'
            )
            return alert.report()
        
        logger.debug(f"No se muestra alert de error (trigger={trigger})")
        return NOUPDATE
    
    # Callback para alerta de barrido completado (SweetAlert con timer)
    @SPA_ALERT.update(Input('sweep-completed-trigger', 'data'), State('lang-store', 'data'))
    def alert_sweep_completed(trigger, lang, store):
        """Muestra alerta cuando el barrido se completa exitosamente"""
        if trigger:
            alert = Alert(
                i18n_t('dash.alert.sweep_complete_title', lang),
                i18n_t('dash.alert.sweep_complete_body', lang),
                icon='success',
                timer=3000,
                showConfirmButton=False
            )
            return alert.report()
        return NOUPDATE

    # Callbacks para ventana de gráfico maximizado
    @app.callback(
        [Output('chart-modal', 'style', allow_duplicate=True),
         Output('modal-chart', 'figure'),
         Output('chart-modal-title', 'children')],
        [Input('maximize-bode-btn', 'n_clicks'),
         Input('maximize-nyquist-btn', 'n_clicks')],
        [State('sweep-data-store', 'data'),
         State('phase-negative-store', 'data'),
         State('theme-store', 'data'),
         State('lang-store', 'data')],
        prevent_initial_call=True
    )
    def show_chart_modal(bode_clicks, nyquist_clicks, stored_data, negative_phase, theme, lang):
        """Muestra la ventana con el gráfico maximizado"""
        use_lang(lang)
        if not ctx.triggered:
            raise PreventUpdate
        
        triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # Determinar qué gráfico mostrar
        if triggered_id == 'maximize-bode-btn':
            chart_type = 'bode'
            title_key = 'chart.bode_title'
        elif triggered_id == 'maximize-nyquist-btn':
            chart_type = 'nyquist'
            title_key = 'chart.nyquist_title'
        else:
            raise PreventUpdate
        title_text = i18n_t(title_key)
        
        # Crear el gráfico maximizado
        if stored_data and len(stored_data.get('param', [])) > 0:
            if chart_type == 'bode':
                fig = create_bode_plot_from_dataset(stored_data, negative_phase, theme)
            else:  # nyquist
                fig = create_nyquist_plot_from_dataset(stored_data, theme)
            
            # Actualizar el layout para la vista maximizada
            fig.update_layout(
                title=None,  # Sin título interno, usamos el del header
                margin=dict(l=60, r=40, t=40, b=60)
            )
            if chart_type == 'bode':
                # A la izquierda: arriba a la derecha está la barra de herramientas
                fig.update_layout(legend=dict(x=0, xanchor='left', yref='paper', y=1.02))
        else:
            # Gráfico vacío si no hay datos
            fig = create_empty_figure(i18n_t('dash.sweep_maximized_empty').replace('{title}', title_text), theme)
            fig.update_layout(margin=dict(l=60, r=40, t=60, b=60))
        
        return {'display': 'flex'}, fig, status_label(title_key)

    # Callback para cerrar la ventana de gráfico
    @app.callback(
        Output('chart-modal', 'style', allow_duplicate=True),
        Input('modal-close-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def close_chart_modal(close_clicks):
        """Cierra la ventana de gráfico"""
        return {'display': 'none'}

    # Inicializar ventana arrastrable del gráfico (clientside)
    app.clientside_callback(
        """
        function(style) {
            if (!style || style.display !== 'flex') return window.dash_clientside.no_update;
            
            setTimeout(function() {
                if (!window.DraggableWindows) {
                    console.error('[ChartModal] DraggableWindows no disponible');
                    return;
                }
                
                var win = document.getElementById('chart-modal');
                var header = document.getElementById('chart-modal-header-drag');
                
                if (!win || !header) {
                    console.error('[ChartModal] Elementos no encontrados');
                    return;
                }
                
                // Inicializar si no existe
                if (!window.DraggableWindows.isInitialized('chart-modal')) {
                    console.debug('[ChartModal] Inicializando ventana');
                    window.DraggableWindows.init('chart-modal', 'chart-modal-header-drag', {
                        width: 900,
                        height: 650,
                        x: (window.innerWidth - 900) / 2,
                        y: (window.innerHeight - 650) / 2
                    });
                }
                
                // Mostrar ventana
                console.debug('[ChartModal] Mostrando ventana');
                window.DraggableWindows.show('chart-modal');
                // Enable focus trap for accessibility
                if (typeof enableFocusTrap === 'function') {
                    enableFocusTrap('chart-modal');
                }
            }, 300);
            
            return window.dash_clientside.no_update;
        }
        """,
        Output('chart-modal-dummy', 'data', allow_duplicate=True),
        Input('chart-modal', 'style'),
        prevent_initial_call=True
    )

    # =========================================================================
    # AUTOCONEXIÓN INTELIGENTE - Callbacks del modal compacto
    # =========================================================================
    
    # Callback de autoconexión inteligente
    @app.callback(
        Output('serial-ports', 'options', allow_duplicate=True),
        Output('serial-ports', 'value', allow_duplicate=True),
        Output('detected-port', 'children'),
        Output('detected-port', 'className'),
        Output('auto-connect-status', 'children'),
        Output('auto-connect-status', 'className'),
        Output('auto-connect-progress', 'style'),
        Output('auto-connect-spinner', 'style'),
        Output('connection-test-result', 'children'),
        Output('connect-btn', 'disabled'),
        Output('connect-btn', 'children'),
        Output('connection-success-trigger', 'data', allow_duplicate=True),
        Output('connection-status-interval', 'disabled', allow_duplicate=True),
        Input('connect-modal', 'style'),
        Input('refresh-ports-btn', 'n_clicks'),
        Input('connection-status-interval', 'n_intervals'),
        State('serial-ports', 'options'),
        State('lang-store', 'data'),
        prevent_initial_call=True
    )
    def auto_detect_and_connect(modal_style, refresh_clicks, interval_n, current_options, lang):
        """
        Autodetección y AUTOCONEXIÓN inteligente de ADMX2001:
        1. Escanea puertos USB
        2. Identifica candidatos (FTDI, CP210x, etc.)
        3. Testea conexión con *idn
        4. Si responde correctamente, SE CONECTA AUTOMÁTICAMENTE
        """
        use_lang(lang)
        
        if ctx.triggered_id is None:
            raise PreventUpdate
        
        # Solo ejecutar si el modal está visible o si se presionó refresh
        modal_visible = modal_style and modal_style.get('display') != 'none'
        is_refresh = ctx.triggered_id == 'refresh-ports-btn'
        
        if not modal_visible and not is_refresh:
            raise PreventUpdate
        
        # Si ya hay dispositivo conectado, deshabilitar interval y retornar estado actual
        if device_state.is_connected and device_state.device is not None:
            return (
                current_options or [], NOUPDATE,
                i18n_t('conn.already_connected'), 'has-device',
                status_label('conn.connected_check'), "fw-semibold text-success",
                {'width': '100%'}, {'display': 'none'},
                html.Small("", **{'data-i18n': 'dash.device_connected_already'}),
                True, [html.I(className="fas fa-check me-2"), status_label('conn.connected')],
                False,
                True  # Deshabilitar interval
            )
        
        # Un solo intento a la vez: si dos abren el puerto a la vez, uno falla
        if not device_state._operation_lock.acquire(blocking=False):
            raise PreventUpdate

        try:
            if device_state.is_connected and device_state.device is not None:
                raise PreventUpdate  # Conectado mientras tanto: lo refleja el siguiente tick

            # Detectar puertos
            usb_ports = get_preferred_usb_serial_ports()
            
            if not usb_ports:
                return (
                    [{'label': i18n_t('conn.no_ports'), 'value': '', 'disabled': True}], '',
                    i18n_t('conn.none'), '',
                    status_label('conn.no_devices'), "fw-semibold text-danger",
                    {'width': '0%'}, {'display': 'none'},
                    i18n_t('conn.connect_cable'),
                    True, [html.I(className="fas fa-plug me-2"), status_label('dash.connect_btn')],
                    False,
                    False  # Mantener interval activo para detectar cuando conectan
                )
            
            # Crear opciones para dropdown
            options = []
            candidate_ports = []

            for port in usb_ports:
                is_candidate = is_likely_admx_port(port)
                description = (port.description or 'USB Serial')[:40]
                prefix = '' if is_candidate else '○'
                label = f"{prefix} {port.device} - {description}"
                options.append({'label': label, 'value': port.device, 'disabled': False})
                
                if is_candidate:
                    candidate_ports.append(port)

            if not candidate_ports and usb_ports:
                candidate_ports = usb_ports[:1]
            
            # Si las opciones no cambiaron y no es un refresh manual, no actualizar
            if not is_refresh and current_options:
                current_values = {opt.get('value') for opt in current_options if isinstance(opt, dict)}
                new_values = {opt['value'] for opt in options}
                if current_values == new_values:
                    # Opciones no cambiaron, no actualizar
                    options = NOUPDATE
            
            # Probar candidatos y conectar automáticamente al primero válido
            connected_port = None
            test_result = ""
            
            if candidate_ports:
                # Probar primero el TTL esperado; si no aparece exacto, usar el mejor USB disponible.
                for port in candidate_ports[:2]:
                    try:
                        # Intentar conexión
                        test_device = ADMX2001(port.device, baudrate=115200, timeout=0.5)
                        
                        # Test con *idn
                        response = test_device.send_command('*idn')
                        
                        if response and any(x in str(response).upper() for x in ['ADMX', '2001', 'ANALOG']):
                            # ¡ÉXITO! Conectar permanentemente con timeout operacional
                            test_device.timeout = 2.0
                            test_device.serial.timeout = 2.0
                            test_device.set_mdelay(1)
                            test_device.set_tdelay(0)
                            
                            # Registrar en estado global
                            device_state.set_device(test_device, True)
                            
                            connected_port = port.device
                            test_result += f"{port.device}: {i18n_t('conn.connected_check')}"
                            logger.info(f"Auto-conexión exitosa en {port.device}")
                            break
                        else:
                            test_device.close()
                            test_result += f"{port.device}: {i18n_t('conn.no_response')}. "
                            
                    except Exception as e:
                        logger.warning(f"Autodetección: falló {port.device}: {e}")
                        test_result += f"{port.device}: {i18n_t('conn.open_failed')}. "
                        continue
            
            # Si se conectó exitosamente
            if connected_port:
                return (
                    options if options != NOUPDATE else current_options, connected_port,
                    connected_port, 'has-device',
                    status_label('conn.connected_check'), "fw-semibold text-success",
                    {'width': '100%'}, {'display': 'none'},
                    html.Small(test_result, className="text-muted"),
True, [html.I(className="fas fa-check-circle me-2"), status_label('conn.connected')],
                     True,  # Trigger notificación
                     True  # Deshabilitar interval al conectar
                )
            
            # Si no se pudo conectar a ninguno
            return (
                options if options != NOUPDATE else current_options, '',
                i18n_t('conn.no_response'), '',
                status_label('conn.not_detected_warn'), "fw-semibold text-warning",
                {'width': '100%'}, {'display': 'none'},
                html.Small(test_result or i18n_t('conn.no_ttl232r')),
                False, [html.I(className="fas fa-plug me-2"), status_label('conn.manual_connect')],
                False,
                False  # Mantener interval activo para seguir buscando
            )
            
        except PreventUpdate:
            raise
        except Exception as e:
            logger.error(f"Error en autoconexión: {e}")
            return (
                [{'label': i18n_t('dash.error_detail').replace('{err}', str(e)[:20]), 'value': '', 'disabled': True}], '',
                i18n_t('conn.error'), '',
                status_label('conn.scan_error'), "fw-semibold text-danger",
                {'width': '0%'}, {'display': 'none'},
                str(e)[:50],
                False, [html.I(className="fas fa-times me-2"), status_label('conn.retry')],
                False,
                False  # Mantener interval activo
            )
        finally:
            device_state._operation_lock.release()
    
    # =============================================================================
    # NOTA: Callbacks del terminal movidos a app.py (global)
    # =============================================================================
    
    # Callback para abrir modal de CSV
    @app.callback(
        Output('csv-modal', 'style', allow_duplicate=True),
        Output('csv-modal', 'className', allow_duplicate=True),
        Input('load-csv-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def open_csv_modal(n_clicks):
        """Abre el modal para cargar archivos CSV"""
        if not n_clicks:
            raise PreventUpdate
        return {'display': 'block'}, 'modal fade show'

    # Callback para guardar datos del barrido en CSV
    @app.callback(
        Output('download-csv', 'data'),
        Input('save-csv-btn', 'n_clicks'),
        State('sweep-data-store', 'data'),
        prevent_initial_call=True
    )
    def save_csv(n_clicks, stored_data):
        """Guarda los datos del barrido actual en un archivo CSV"""
        if not stored_data or len(stored_data.get('param', [])) == 0:
            # No hay datos para guardar
            raise PreventUpdate
        
        try:
            import csv
            import os
            from io import StringIO

            trigger_runs = stored_data.get('runs') or []

            # Si hay múltiples barridos guardados por trigger, exportar todo en un solo CSV
            if trigger_runs:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"trigger_sweeps_{timestamp}.csv"
                os.makedirs('data', exist_ok=True)
                filepath = os.path.join('data', filename)

                with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                    fieldnames = ['run_index', 'frequency_hz', 'z_real_ohm', 'z_imag_ohm', 'z_magnitude_ohm', 'phase_rad', 'phase_deg']
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()

                    for run in trigger_runs:
                        run_index = run.get('run_index', 1)
                        run_len = len(run.get('param', []))
                        for i in range(run_len):
                            phase_rad = run['phase'][i]
                            writer.writerow({
                                'run_index': run_index,
                                'frequency_hz': run['param'][i],
                                'z_real_ohm': run['z_real'][i],
                                'z_imag_ohm': run['z_imag'][i],
                                'z_magnitude_ohm': run['z_mag'][i],
                                'phase_rad': phase_rad,
                                'phase_deg': np.degrees(phase_rad),
                            })

                with open(filepath, 'r', encoding='utf-8') as f:
                    csv_content = f.read()

                return dict(content=csv_content, filename=filename, type='text/csv')

            # Usar la función de utils para guardar CSV
            from zoria.lib.utils import save_sweep_data_to_csv
            
            # Crear datos en el formato esperado por la función
            sweep_data = {
                'param': stored_data['param'],
                'z_real': stored_data['z_real'],
                'z_imag': stored_data['z_imag'],
                'z_mag': stored_data['z_mag'],
                'phase': stored_data['phase']
            }
            
            # Generar nombre de archivo con timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"sweep_data_{timestamp}.csv"
            
            # Guardar CSV y obtener el nombre del archivo
            saved_filename = save_sweep_data_to_csv(sweep_data, filename)
            
            # Leer el contenido del archivo para la descarga
            filepath = os.path.join('data', saved_filename)
            with open(filepath, 'r', encoding='utf-8') as f:
                csv_content = f.read()
            
            # Retornar datos para descarga
            return dict(content=csv_content, filename=saved_filename, type='text/csv')
            
        except Exception as e:
            logger.warning(f"Error guardando CSV: {e}")
            raise PreventUpdate

    # Callback para actualizar lista de archivos CSV disponibles
    @app.callback(
        Output('csv-files-list', 'children'),
        Input('csv-modal', 'style'),
        prevent_initial_call=True
    )
    def update_csv_files_list(modal_style):
        """Actualiza la lista de archivos CSV disponibles cuando se abre el modal"""
        if modal_style and modal_style.get('display') == 'block':
            try:
                from zoria.lib.utils import list_csv_files
                csv_files = list_csv_files()
                
                if not csv_files:
                    return html.P("", className="text-muted", **{'data-i18n': 'dash.no_csv_files'})
                
                # Crear lista de archivos
                file_list = []
                for filename in csv_files:
                    file_list.append(
                        html.Div([
                            html.I(className="fas fa-file-alt me-2 text-success"),
                            html.Span(filename, className="me-2"),
                            html.Small("", className="text-muted", **{'data-i18n': 'dash.csv_tag'})
                        ], className="d-flex align-items-center mb-1")
                    )
                
                return html.Div(file_list)
                
            except Exception as e:
                return html.P(f"Error al listar archivos CSV: {str(e)}", className="text-danger")
        
        return ""

    # Callback para manejar subida de archivos CSV
    @app.callback(
        [Output('csv-upload-status', 'children'),
         Output('csv-upload-store', 'data')],
        Input('upload-csv', 'contents'),
        State('upload-csv', 'filename'),
        prevent_initial_call=True
    )
    def handle_csv_upload(contents, filename):
        """Maneja la subida de archivos CSV"""
        if contents is None:
            raise PreventUpdate
        
        try:
            # Decodificar contenido del archivo
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            
            # Leer como CSV
            csv_data = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
            
            # Validar columnas requeridas
            required_columns = ['frequency_hz', 'z_real_ohm', 'z_imag_ohm', 'z_magnitude_ohm', 'phase_rad', 'phase_deg']
            missing_columns = [col for col in required_columns if col not in csv_data.columns]
            
            if missing_columns:
                status = f"❌ Columnas faltantes: {', '.join(missing_columns)}"
                return status, None
            
            # Validar que hay datos
            if len(csv_data) == 0:
                status = "❌ El archivo CSV está vacío"
                return status, None
            
            # Convertir a formato interno
            loaded_data = {
                'param': csv_data['frequency_hz'].tolist(),
                'z_real': csv_data['z_real_ohm'].tolist(),
                'z_imag': csv_data['z_imag_ohm'].tolist(),
                'z_mag': csv_data['z_magnitude_ohm'].tolist(),
                'phase': csv_data['phase_rad'].tolist()  # Usar radianes para consistencia interna
            }
            
            status = f"✅ '{filename}' listo ({len(csv_data)} puntos). Pulsa 'Cargar Datos' para mostrar los gráficos."
            return status, loaded_data
            
        except Exception as e:
            status = f"❌ Error al procesar archivo CSV: {str(e)}"
            return status, None

    # Callback para cerrar el modal CSV (botón X o Cancelar)
    @app.callback(
        [Output('csv-modal', 'style', allow_duplicate=True),
         Output('csv-modal', 'className', allow_duplicate=True),
         Output('csv-upload-status', 'children', allow_duplicate=True),
         Output('csv-upload-store', 'data', allow_duplicate=True),
         Output('upload-csv', 'contents', allow_duplicate=True)],
        [Input('csv-modal-cancel-btn', 'n_clicks'),
         Input('csv-modal-x-btn', 'n_clicks')],
        prevent_initial_call=True
    )
    def close_csv_modal(cancel_clicks, x_clicks):
        """Cierra el modal CSV y limpia el estado de carga"""
        if not cancel_clicks and not x_clicks:
            raise PreventUpdate
        return {'display': 'none'}, 'modal fade', '', None, None

    # Callback para confirmar carga de datos CSV
    @app.callback(
        [Output('sweep-data-store', 'data', allow_duplicate=True),
         Output('bode-plot', 'figure', allow_duplicate=True),
         Output('nyquist-plot', 'figure', allow_duplicate=True),
         Output('csv-modal', 'style', allow_duplicate=True),
         Output('csv-modal', 'className', allow_duplicate=True),
         Output('csv-upload-status', 'children', allow_duplicate=True)],
        Input('confirm-load-csv-btn', 'n_clicks'),
        State('csv-upload-store', 'data'),
        State('phase-negative-store', 'data'),
        State('theme-store', 'data'),
        State('lang-store', 'data'),
        prevent_initial_call=True
    )
    def confirm_load_csv(n_clicks, csv_data, negative_phase, theme, lang):
        """Confirma la carga de datos CSV y actualiza las gráficas"""
        use_lang(lang)
        if not n_clicks:
            raise PreventUpdate
        if not csv_data:
            # Dar feedback claro sin bloquear el modal
            return (dash.no_update, dash.no_update, dash.no_update,
                    dash.no_update, dash.no_update,
                    '⚠️ Primero selecciona un archivo CSV válido')
        
        try:
            # Actualizar gráficas con los datos cargados
            bode_fig = create_bode_plot_from_dataset(csv_data, negative_phase, theme)
            nyquist_fig = create_nyquist_plot_from_dataset(csv_data, theme)
            
            # Cerrar modal y limpiar estado
            return csv_data, bode_fig, nyquist_fig, {'display': 'none'}, 'modal fade', ''
            
        except Exception as e:
            logger.warning(f"Error cargando datos CSV: {e}")
            return (dash.no_update, dash.no_update, dash.no_update,
                    dash.no_update, dash.no_update,
                    f'❌ Error al cargar datos: {str(e)[:80]}')

    # ========== RENDER DE GRÁFICOS (interval dedicado, desacoplado del poll/store) ==========
    @app.callback(
        [Output('bode-plot', 'figure', allow_duplicate=True),
         Output('nyquist-plot', 'figure', allow_duplicate=True)],
        Input('sweep-plot-interval', 'n_intervals'),
        [State('sweep-data-store', 'data'),
         State('phase-negative-store', 'data'),
         State('theme-store', 'data'),
         State('lang-store', 'data')],
        prevent_initial_call=True,
    )
    def render_sweep_plots_from_store(_n, stored_data, negative_phase, theme, lang):
        """Redibuja Bode/Nyquist leyendo el store (tick 300ms, no encadenado al poll)."""
        use_lang(lang)
        try:
            if not _is_sweep_streaming_live():
                raise PreventUpdate
            data = _normalize_sweep_data(stored_data)
            if not data['param']:
                raise PreventUpdate
            return _build_sweep_figures(data, negative_phase, theme)
        except (BrokenPipeError, PreventUpdate):
            raise PreventUpdate
        except OSError as exc:
            if _is_broken_pipe(exc):
                raise PreventUpdate
            raise
        except Exception:
            raise PreventUpdate

    app.clientside_callback(
        """
        function(streamingDisabled) {
            return streamingDisabled;
        }
        """,
        Output('sweep-plot-interval', 'disabled'),
        Input('sweep-streaming-interval', 'disabled'),
        prevent_initial_call=True,
    )

    # ========== POLL DE STREAMING (solo datos + progreso, sin figuras) ==========
    @app.callback(
        [Output('sweep-data-store', 'data', allow_duplicate=True),
         Output('sweep-progress-panel', 'style', allow_duplicate=True),
         Output('sweep-progress-bar', 'style', allow_duplicate=True),
         Output('sweep-progress-label', 'children', allow_duplicate=True),
         Output('sweep-progress-track', 'aria-valuenow', allow_duplicate=True),
         Output('sweep-frequency-info', 'children', allow_duplicate=True),
         Output('sweep-streaming-interval', 'disabled', allow_duplicate=True)],
        Input('sweep-streaming-interval', 'n_intervals'),
        [State('sweep-data-store', 'data'),
         State('phase-negative-store', 'data'),
         State('theme-store', 'data'),
         State('lang-store', 'data')],
        prevent_initial_call=True,
    )
    def poll_sweep_streaming(n_intervals, current_data, negative_phase, theme, lang):
        """Acumula puntos del barrido en el store; las figuras las pinta render_sweep_plots_from_store."""
        use_lang(lang)
        try:
            return _poll_sweep_streaming_impl(n_intervals, current_data, negative_phase, theme)
        except (BrokenPipeError, PreventUpdate):
            return (
                dash.no_update, dash.no_update, dash.no_update,
                dash.no_update, dash.no_update, dash.no_update, True,
            )
        except OSError as exc:
            if _is_broken_pipe(exc):
                return (
                    dash.no_update, dash.no_update, dash.no_update,
                    dash.no_update, dash.no_update, dash.no_update, True,
                )
            raise
        except Exception:
            return (
                dash.no_update, dash.no_update, dash.no_update,
                dash.no_update, dash.no_update, dash.no_update, True,
            )

    def _poll_sweep_streaming_impl(n_intervals, current_data, negative_phase, theme):
        global last_sweep_point_count, intervals_without_new_points, sweep_thread

        current_data = _normalize_sweep_data(current_data)
        current_point_count = len(current_data['param'])
        thread_starting = sweep_thread and sweep_thread.is_alive()
        sweep_active = device_state.is_sweep_in_progress()

        if not sweep_active and not thread_starting:
            last_sweep_point_count = 0
            intervals_without_new_points = 0
            return (
                dash.no_update, dash.no_update, dash.no_update,
                dash.no_update, dash.no_update, dash.no_update, True,
            )

        if current_point_count == last_sweep_point_count:
            intervals_without_new_points += 1
            if intervals_without_new_points > MAX_INTERVALS_WITHOUT_DATA:
                _current, _total, pct = device_state.get_sweep_progress()
                if pct >= 90 and current_point_count > 0:
                    device_state.end_sweep_streaming()
                    intervals_without_new_points = 0
                    last_sweep_point_count = 0
                    return (
                        dash.no_update, dash.no_update, dash.no_update,
                        dash.no_update, dash.no_update, dash.no_update, True,
                    )
        else:
            intervals_without_new_points = 0
            last_sweep_point_count = current_point_count

        new_points = device_state.get_sweep_points()
        if not new_points:
            _current, _total, pct = device_state.get_sweep_progress()
            if pct > 0 or sweep_active:
                return (
                    dash.no_update, _sweep_panel_style(True),
                    {'width': f'{pct}%'}, f'{pct}%', str(pct),
                    _sweep_freq_info(current_data, _current, _total), False,
                )
            return (
                dash.no_update, dash.no_update, dash.no_update,
                dash.no_update, dash.no_update, dash.no_update, False,
            )

        first_point_of_new_sweep = any(point.get('index') == 0 for point in new_points)
        if first_point_of_new_sweep:
            current_data = {'param': [], 'z_real': [], 'z_imag': [], 'z_mag': [], 'phase': []}

        for point in new_points:
            current_data['param'].append(point['freq'])
            current_data['z_real'].append(point['z_real'])
            current_data['z_imag'].append(point['z_imag'])
            current_data['z_mag'].append(point['z_mag'])
            current_data['phase'].append(point['phase'])

        if len(current_data['param']) > 1:
            sorted_idx = sorted(range(len(current_data['param'])), key=lambda i: current_data['param'][i])
            for key in current_data:
                current_data[key] = [current_data[key][i] for i in sorted_idx]

        _current, _total, pct = device_state.get_sweep_progress()
        freq_info = _sweep_freq_info(current_data, _current, _total)

        return (
            current_data, _sweep_panel_style(True),
            {'width': f'{pct}%'}, f'{pct}%', str(pct),
            freq_info, False,
        )

    # ── Clientside: actualizar ícono y clase de la barra de estado del sweep ──
    app.clientside_callback(
        """
        function(statusText) {
            if (!statusText) {
                return [
                    'fas fa-info-circle me-1 text-secondary',
                    'sweep-status-bar d-flex flex-wrap align-items-center gap-2'
                ];
            }
            var t = statusText.toString();
            if (t.indexOf('completado') !== -1 || t.indexOf('completed') !== -1) {
                return [
                    'fas fa-check-circle me-1 text-success',
                    'sweep-status-bar completed d-flex flex-wrap align-items-center gap-2'
                ];
            }
            if (t.indexOf('Error') !== -1 || t.indexOf('⚠') !== -1 || t.indexOf('❌') !== -1) {
                return [
                    'fas fa-times-circle me-1 text-danger',
                    'sweep-status-bar error d-flex flex-wrap align-items-center gap-2'
                ];
            }
            if (t.length > 0) {
                return [
                    'fas fa-circle-notch fa-spin me-1 text-primary',
                    'sweep-status-bar running d-flex flex-wrap align-items-center gap-2'
                ];
            }
            return [
                'fas fa-info-circle me-1 text-secondary',
                'sweep-status-bar d-flex flex-wrap align-items-center gap-2'
            ];
        }
        """,
        [Output('sweep-status-icon', 'className'),
         Output('sweep-status-bar', 'className', allow_duplicate=True)],
        Input('sweep-status', 'children'),
        prevent_initial_call=True
    )

# ==================== FUNCIONES AUXILIARES ====================

def create_dashboard_page():
    """Crea la página del dashboard ZORIA"""
    return layout

device_state.register_halt_callback(lambda: stop_sweep.set())


def register_dashboard_page(app):
    """Registra la página del dashboard en la aplicación DashSPA"""
    register_page(
        __name__,
        path="/",
        title="ZORIA Dashboard",
        name="Dashboard",
        layout=layout
    )
    # Registrar los callbacks
    register_callbacks(app)
