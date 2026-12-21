"""
ZORIA Dashboard - Aplicación principal

Dashboard web interactivo para análisis de impedancia y caracterización de circuitos.
Utiliza Dash/Plotly para visualización y se comunica con dispositivos ADMX2001 vía serial.

Author: Mario Ricardo Montero, Juan Carlos Alvarez, Francisco J. Racedo N.
Email: mariomontero942@gmail.com 
License: MIT
"""
from __future__ import annotations


# =============================================================================
# IMPORTS ESTÁNDAR
# =============================================================================
import os
import secrets
import logging
import sys
import signal
from pathlib import Path
from typing import Optional


class _SafeStream:
    """Evita BrokenPipeError cuando stdout/stderr están cerrados (reloader, background)."""

    __slots__ = ("_stream",)

    def __init__(self, stream):
        self._stream = stream

    def write(self, data):
        try:
            return self._stream.write(data)
        except (BrokenPipeError, OSError):
            return 0

    def flush(self):
        try:
            self._stream.flush()
        except (BrokenPipeError, OSError):
            pass

    def __getattr__(self, name):
        return getattr(self._stream, name)


def _patch_std_streams() -> None:
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_IGN)
    # Sin consola (ejecutable de Windows, pythonw) no hay salida estándar
    if sys.stdout is None:
        sys.stdout = open(os.devnull, 'w', encoding='utf-8')
    if sys.stderr is None:
        sys.stderr = open(os.devnull, 'w', encoding='utf-8')
    if os.name == 'nt':
        # Con la salida redirigida, Windows usa cp1252, que no admite Ω, → ni emojis.
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, 'reconfigure'):
                stream.reconfigure(errors='replace')
    if not isinstance(sys.stdout, _SafeStream):
        sys.stdout = _SafeStream(sys.stdout)
    if not isinstance(sys.stderr, _SafeStream):
        sys.stderr = _SafeStream(sys.stderr)


_patch_std_streams()

# =============================================================================
# PARCHE: hash determinista para dash_redux (ReduxStore)
# dash_redux usa Python's hash() en _surrogate_input_store, cuyo valor cambia
# entre reinicios del proceso (hash randomization, PEP 456). Esto provoca que
# los idx de los surrogate stores (spa_alert_ip / spa_notify_ip) cambien cada
# vez que se reinicia el servidor, causando errores 500 cuando el navegador
# todavía tiene el layout anterior cacheado.
# Parcheamos _surrogate_input_store para usar hashlib.md5, que es determinista.
# =============================================================================
def _patch_redux_store_hash():
    import hashlib
    from copy import deepcopy
    from dash import no_update as NOUPDATE, callback, ALL
    from dash_prefix import match

    try:
        import dash_redux.redux_store as _rs

        def _surrogate_input_store_deterministic(self, *_args):
            def unpack(id):
                if isinstance(id, dict):
                    id = [part for part in id.values() if isinstance(part, str)]
                    return '_'.join(id)
                return id

            def input_hash():
                inputs = []
                for inp in _args:
                    id_str = f"{unpack(inp.component_id)}.{inp.component_property}"
                    inputs.append(id_str)
                combined = '|'.join(inputs).encode()
                return hashlib.md5(combined).hexdigest()[:16]

            id = input_hash()

            if id not in self._surrogate_stores:
                match_id = self._surrogate_store_match.idx(id)
                from dash import dcc as _dcc
                store = _dcc.Store(id=match_id, data=self.data, storage_type='memory')
                self._surrogate_stores[id] = store
                self.children.append(store)

            return self._surrogate_stores[id]

        _rs.ReduxStore._surrogate_input_store = _surrogate_input_store_deterministic

    except Exception:
        pass  # Si falla el parche no bloqueamos el arranque


_patch_redux_store_hash()

# =============================================================================
# IMPORTS DE TERCEROS
# =============================================================================
# dash_spa exige un spa_config.ini en el directorio de trabajo actual; si no
# está (p. ej. al ejecutar `zoria` instalado con pip), se importa desde un
# sandbox con la configuración por defecto empaquetada.
from zoria.spa_bootstrap import ensure_dash_spa

ensure_dash_spa()

from dash_spa import DashSPA, page_container
from dash import html, dcc


def _patch_dash_spa_hashes() -> None:
    """Identificadores de dash_spa estables entre arranques.

    dash_spa los crea con hash(), que Python aleatoriza en cada proceso: tras
    reiniciar ZORIA, una pestaña abierta pedía un callback inexistente (KeyError).
    """
    import hashlib
    from dash_spa import spa_context
    from dash_spa.utils import caller

    def stable_hash(value) -> int:
        digest = hashlib.md5(repr(value).encode()).digest()
        return int.from_bytes(digest[:8], "big") >> 2

    # Un global del módulo tiene prioridad sobre la función incorporada
    caller.hash = stable_hash
    spa_context.hash = stable_hash


_patch_dash_spa_hashes()

from dash.dash import _default_index

# Parche clientside: tras registrar funciones inline, envuelve el namespace para
# que hashes obsoletos (p. ej. tras hot-reload) no rompan handleClientside.apply.
ZORIA_CLIENTSIDE_PATCH = """
<script id="zoria-clientside-patch">
(function () {
  'use strict';
  var dc = window.dash_clientside;
  if (!dc || !dc._dashprivate_clientside_funcs) {
    return;
  }
  var target = dc._dashprivate_clientside_funcs;
  if (target.__zoriaPatched) {
    return;
  }
  dc._dashprivate_clientside_funcs = new Proxy(target, {
    get: function (t, prop) {
      if (prop === '__zoriaPatched') {
        return true;
      }
      var fn = t[prop];
      if (typeof fn === 'function') {
        return fn;
      }
      if (typeof prop === 'string' && /^[a-f0-9]{64}$/.test(prop)) {
        return function () {
          return dc.no_update;
        };
      }
      return fn;
    },
    set: function (t, prop, value) {
      t[prop] = value;
      return true;
    },
  });
})();
</script>
"""


def _configure_dash_index(app) -> None:
    app.index_string = _default_index.replace(
        "{%renderer%}",
        ZORIA_CLIENTSIDE_PATCH + "\n            {%renderer%}",
    )


def _is_broken_pipe(exc: BaseException | None) -> bool:
    """True si exc o su cadena __cause__/__context__ es EPIPE (cliente desconectado)."""
    import errno

    seen: set[int] = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if isinstance(exc, BrokenPipeError):
            return True
        if isinstance(exc, OSError) and getattr(exc, "errno", None) in (errno.EPIPE, 32):
            return True
        exc = exc.__cause__ or exc.__context__
    return False


def _patch_dash_callback_invoke() -> None:
    """Evita que BrokenPipeError en callbacks tumbe la UI de Dash."""
    try:
        import functools
        import dash._callback as _cb
        from dash.exceptions import PreventUpdate

        _orig = _cb._invoke_callback

        @functools.wraps(_orig)
        def _safe_invoke(func, *args, **kwargs):
            try:
                return _orig(func, *args, **kwargs)
            except BaseException as exc:
                if _is_broken_pipe(exc):
                    raise PreventUpdate from None
                raise

        _cb._invoke_callback = _safe_invoke
    except Exception:
        pass


def _patch_dash_traceback() -> None:
    """No enviar tracebacks de BrokenPipeError al overlay del navegador."""
    try:
        import dash.dash as _dd

        _orig = _dd._get_traceback

        def _safe_traceback(secret, error):
            if _is_broken_pipe(error):
                return ""
            return _orig(secret, error)

        _dd._get_traceback = _safe_traceback
    except Exception:
        pass


def _zoria_on_callback_error(err):
    """Handler global: BrokenPipeError → no_update silencioso."""
    if _is_broken_pipe(err):
        from dash import no_update
        return no_update
    return None


class _SafeWSGIIterator:
    """Evita BrokenPipeError al escribir el cuerpo de la respuesta WSGI."""

    __slots__ = ("_iter",)

    def __init__(self, iterable):
        self._iter = iter(iterable)

    def __iter__(self):
        return self

    def __next__(self):
        import errno

        try:
            return next(self._iter)
        except BrokenPipeError:
            raise StopIteration from None
        except OSError as exc:
            if getattr(exc, "errno", None) in (errno.EPIPE, 32):
                raise StopIteration from None
            raise

    def close(self):
        closer = getattr(self._iter, "close", None)
        if closer:
            try:
                closer()
            except (BrokenPipeError, OSError):
                pass


def _safe_wsgi_app(wsgi_app):
    """Middleware WSGI: cliente desconectado → respuesta vacía sin debugger."""

    def middleware(environ, start_response):
        import errno

        try:
            result = wsgi_app(environ, start_response)
        except BrokenPipeError:
            try:
                start_response("204 No Content", [("Content-Type", "text/plain")])
            except Exception:
                pass
            return [b""]
        except OSError as exc:
            if getattr(exc, "errno", None) in (errno.EPIPE, 32):
                try:
                    start_response("204 No Content", [("Content-Type", "text/plain")])
                except Exception:
                    pass
                return [b""]
            raise
        if hasattr(result, "__iter__") and not isinstance(result, (bytes, str, bytearray)):
            return _SafeWSGIIterator(result)
        return result

    return middleware


def _configure_flask_safety(app) -> None:
    """Desactiva el debugger de Werkzeug y suprime BrokenPipe en Flask."""
    import errno
    from flask import Response

    app.server.debug = False
    app.server.config["PROPAGATE_EXCEPTIONS"] = False
    app.server.wsgi_app = _safe_wsgi_app(app.server.wsgi_app)

    @app.server.before_request
    def _ignore_unknown_callbacks():
        """Pestaña abierta con otra versión de ZORIA: sin cambios en vez de error 500."""
        from flask import request

        if request.method != "POST" or not request.path.endswith("/_dash-update-component"):
            return None
        output = (request.get_json(silent=True) or {}).get("output")
        if not output or not app.callback_map or output in app.callback_map:
            return None
        logging.getLogger(__name__).warning(
            "Pestaña desactualizada: recarga la página de ZORIA en el navegador (%s)", output
        )
        return Response(status=204)

    @app.server.errorhandler(BrokenPipeError)
    def _handle_broken_pipe(_err):
        return Response(status=204)

    @app.server.errorhandler(OSError)
    def _handle_os_error(err):
        if getattr(err, "errno", None) in (errno.EPIPE, 32):
            return Response(status=204)
        raise err

    @app.server.errorhandler(Exception)
    def _handle_any_exception(err):
        if _is_broken_pipe(err):
            return Response(status=204)
        raise err


_patch_dash_callback_invoke()
_patch_dash_traceback()

# =============================================================================
# IMPORTS LOCALES
# =============================================================================
from zoria.themes import VOLT


# =============================================================================
# CONFIGURACIÓN DE LOGGING
# =============================================================================
class _SafeStreamHandler(logging.StreamHandler):
    def emit(self, record):
        try:
            super().emit(record)
        except (BrokenPipeError, OSError):
            pass


def setup_logging(log_level: Optional[str] = None) -> logging.Logger:
    """
    Configura el sistema de logging de la aplicación.
    
    Args:
        log_level: Nivel de logging (DEBUG, INFO, WARNING, ERROR). 
                  Si es None, usa la variable de entorno LOG_LEVEL o INFO por defecto.
    
    Returns:
        Logger configurado para la aplicación.
    """
    level = (log_level or os.environ.get("LOG_LEVEL", "INFO")).upper()
    
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            _SafeStreamHandler(sys.stdout),
        ]
    )
    
    return logging.getLogger(__name__)


# =============================================================================
# CONFIGURACIÓN DE RECURSOS (SOPORTE OFFLINE)
# =============================================================================
# Estas dependencias están descargadas localmente en assets/vendor/
# para permitir el funcionamiento sin conexión a internet.

EXTERNAL_STYLESHEETS = [
    # Los CSS se sirven automáticamente desde assets/ por Dash.
    # No se duplican aquí para evitar cargas redundantes.
    # El orden de carga es alphabético: vendor/ < css/ (volt → zoria-tokens → resto)
]

EXTERNAL_SCRIPTS = [
    # Bootstrap 5 JS NO va aquí: Dash ya sirve assets/vendor/js/bootstrap.bundle.min.js.
    # Cargarlo dos veces duplica sus manejadores y los toggles se abren y cierran a la vez.
    # SweetAlert2 para modales mejorados (local)
    "/assets/vendor/js/sweetalert2.all.min.js",
    # Notyf para notificaciones (local)
    "/assets/vendor/js/notyf.min.js",
    # Sistema de ventanas arrastrables (local)
    "/assets/js/draggable_windows.js",
    # Atajos de teclado globales (local)
    "/assets/js/keyboard_shortcuts.js",
    # Mermaid.js para diagramas (UMD build local — expone window.mermaid)
    "/assets/vendor/js/mermaid.min.js",
]

# =============================================================================
# CONFIGURACIÓN DE LA APLICACIÓN
# =============================================================================
# Ruta absoluta al paquete: garantiza que los assets se sirvan tanto al
# ejecutar desde el repo como desde una instalación con pip (site-packages),
# sin depender del directorio de trabajo actual.
_PACKAGE_DIR = Path(__file__).resolve().parent

DEFAULT_CONFIG = {
    "title": "ZORIA Dashboard",
    "assets_folder": str(_PACKAGE_DIR / "assets"),
    "favicon": "logo.png",
    "port": 8050,
    "host": "localhost",
    "debug": False,
    "use_reloader": False,
}


def register_global_connection_callbacks(app):
    """
    Registra los callbacks globales de conexión del sidebar.
    Estos callbacks controlan la conexión/desconexión del dispositivo ADMX2001
    desde el sidebar, disponible en todas las páginas.
    """
    from dash import Input, Output, State, ctx, no_update
    from dash.exceptions import PreventUpdate
    import serial.tools.list_ports
    import time
    from zoria.lib.device_state import device_state
    from zoria.pages.common.sidebar import status_label
    from zoria.lib import ADMX2001
    from zoria.lib.utils import get_preferred_usb_serial_ports, is_likely_admx_port
    
    logger = logging.getLogger(__name__)
    
    # Variable para rastrear si ya se intentó la auto-conexión
    auto_connect_attempted = {'flag': False}

    # =========================================================================
    # CALLBACK ÚNICO DE CONEXIÓN - Sidebar (disponible en todas las páginas)
    # =========================================================================
    @app.callback(
        [Output('sidebar-connection-text', 'children', allow_duplicate=True),
         Output('sidebar-connection-dot', 'className', allow_duplicate=True),
         Output('sidebar-device-port', 'children', allow_duplicate=True),
         Output('sidebar-disconnect-btn', 'disabled', allow_duplicate=True),
         Output('connection-error-trigger', 'data', allow_duplicate=True),
         Output('connection-success-trigger', 'data', allow_duplicate=True)],
        [Input('sidebar-quick-connect-btn', 'n_clicks'),
         Input('sidebar-disconnect-btn', 'n_clicks'),
         Input('auto-connect-on-start', 'data')],
        [State('autoconn-store', 'data'),
         State('lang-store', 'data')],
        prevent_initial_call=True
    )
    def sidebar_connection_handler(sidebar_quick_clicks, sidebar_disconnect_clicks, auto_start, autoconn_pref, lang):
        """
        Callback de conexión desde el sidebar (disponible globalmente):
        - Conexión rápida sidebar (sidebar-quick-connect-btn) 
        - Auto-conexión al inicio (auto-connect-on-start)
        - Desconexión (sidebar-disconnect-btn)
        """
        triggered = ctx.triggered_id
        logger.info(f"Sidebar connection handler triggered by: {triggered}, auto_start={auto_start}")
        
        # Dash también dispara este callback al insertar el sidebar en cada página, con
        # n_clicks vacío. Eso no es un clic: solo se refleja el estado, nunca se conecta.
        clicks = {'sidebar-quick-connect-btn': sidebar_quick_clicks,
                  'sidebar-disconnect-btn': sidebar_disconnect_clicks}
        if triggered != 'auto-connect-on-start' and not clicks.get(triggered):
            if device_state.is_connected and device_state.device is not None:
                return (status_label("conn.connected", lang), "connection-pulse connected",
                        device_state.port_info or "ADMX2001", False,
                        no_update, no_update)
            raise PreventUpdate

        # Ignorar auto-connect si ya se intentó anteriormente
        if triggered == 'auto-connect-on-start' and auto_connect_attempted['flag']:
            logger.info("Auto-connect ya fue intentado, ignorando ejecución duplicada")
            raise PreventUpdate
        
        # Respetar preferencia: si autoconn-store es False, no auto-conectar
        if triggered == 'auto-connect-on-start' and autoconn_pref is False:
            logger.info("Auto-connect omitido: preferencia del usuario desactivada")
            raise PreventUpdate

        # No gastar el único intento si hay una sesión exclusiva en curso
        if triggered == 'auto-connect-on-start' and not device_state.is_background_io_allowed():
            raise PreventUpdate

        # Marcar que se intentó auto-connect
        if triggered == 'auto-connect-on-start':
            auto_connect_attempted['flag'] = True
        
        # Si ya está conectado y no es desconexión, mostrar estado
        if triggered != 'sidebar-disconnect-btn':
            if device_state.is_connected and device_state.device is not None:
                if device_state.is_background_io_allowed():
                    is_conn, status_msg, port_info = device_state.verify_connection()
                else:
                    is_conn, status_msg, port_info = (
                        device_state.is_connected,
                        "Conectado",
                        device_state.port_info,
                    )
                if is_conn:
                    return (status_label("conn.connected", lang), "connection-pulse connected",
                            port_info if port_info else "ADMX2001",
                            False, False, False)
        
        # ===== DESCONEXIÓN =====
        if triggered == 'sidebar-disconnect-btn':
            try:
                if device_state.device:
                    device_state.device.close()
                device_state.set_device(None, False)
                logger.info("Dispositivo desconectado")
                return (status_label("conn.disconnected", lang), "connection-pulse disconnected",
                        "ADMX2001", True, False, False)
            except Exception as e:
                logger.error(f"Error desconectando: {e}")
                # NO activar error modal - desconexión fallida no es crítica
                return (status_label("conn.error", lang), "connection-pulse error",
                        "ADMX2001", True, False, False)
        
        # ===== CONEXIÓN RÁPIDA / AUTO =====
        if triggered in ['sidebar-quick-connect-btn', 'auto-connect-on-start']:
            # Mostrar error modal solo si hubo un intento real sobre un adaptador detectado.
            # Si no hay dispositivo/adaptador conectado, solo actualizar el estado visual.
            is_manual_quick_connect = (triggered == 'sidebar-quick-connect-btn')
            logger.info(
                f"Iniciando conexión, is_manual_quick_connect={is_manual_quick_connect}"
            )
            
            if not device_state.is_background_io_allowed():
                logger.warning("Sesión exclusiva activa, omitiendo autoconexión")
                return (status_label("conn.busy", lang), "connection-pulse disconnected",
                        "ADMX2001", True, False, False)

            # Adquirir lock para evitar conexiones simultáneas
            # (la ventana de conexión puede estar probando el puerto: esperarla un poco)
            if not device_state._operation_lock.acquire(timeout=10.0):
                logger.warning("Otra operación en curso, saltando intento de conexión")
                return (status_label("conn.busy", lang), "connection-pulse disconnected",
                        "ADMX2001", True, False, False)
            
            try:
                if device_state.is_connected and device_state.device is not None:
                    return (status_label("conn.connected", lang), "connection-pulse connected",
                            device_state.port_info or "ADMX2001", False, False, False)

                logger.info("Iniciando conexión automática...")
                all_ports = list(serial.tools.list_ports.comports())
                usb_ports = get_preferred_usb_serial_ports(all_ports)
                
                if not usb_ports:
                    logger.warning("No hay puertos USB disponibles")
                    return (status_label("conn.no_ports", lang), "connection-pulse disconnected",
                            "ADMX2001", True, False, False)
                
                logger.info(f"Puertos USB detectados: {[p.device for p in usb_ports]}")
                
                ports_to_try = [p for p in usb_ports if is_likely_admx_port(p)]
                if not ports_to_try and usb_ports:
                    ports_to_try = usb_ports[:1]

                if not ports_to_try:
                    logger.warning("No se encontró adaptador USB TTL232R-3V3")
                    return (status_label("conn.not_detected", lang), "connection-pulse disconnected",
                            "TTL232R-3V3", True, False, False)

                logger.info(
                    f"Probando {len(ports_to_try)} puerto(s) USB TTL232R-3V3: "
                    f"{[p.device for p in ports_to_try[:8]]}"
                )

                attempted_candidate_connection = False

                # Probar primero el adaptador TTL preferido; si no aparece exacto, usar el mejor USB.
                for p in ports_to_try[:2]:
                    attempted_candidate_connection = True
                    try:
                        logger.info(f"Probando {p.device}...")
                        dev = ADMX2001(p.device, baudrate=115200, timeout=1.2)
                        
                        resp = dev.send_command('*idn')
                        logger.info(f"Respuesta: {resp}")
                        
                        if resp and any(x in str(resp).upper() for x in ['ADMX', '2001', 'ANALOG']):
                            dev.timeout = 2.0
                            dev.serial.timeout = 2.0
                            dev.set_mdelay(1)
                            dev.set_tdelay(0)
                            device_state.set_device(dev, True)
                            logger.info(f"Conectado a {p.device}")
                            return (status_label("conn.connected", lang), "connection-pulse connected",
                                    p.device, False, False, True)
                        else:
                            dev.close()
                    except Exception as e:
                        logger.warning(f"Falló {p.device}: {e}")
                        continue
                
                logger.warning("No se encontró dispositivo ADMX2001")
                return (status_label("conn.not_detected", lang), "connection-pulse disconnected",
                        "ADMX2001", True,
                        is_manual_quick_connect and attempted_candidate_connection,
                        False)
                
            except Exception as e:
                logger.error(f"Error autoconnect: {e}")
                return (status_label("conn.error", lang), "connection-pulse error",
                        "ADMX2001", True, False, False)
            
            finally:
                # Liberar lock de operación
                device_state._operation_lock.release()
        
        return (status_label("conn.disconnected", lang), "connection-pulse disconnected",
                "ADMX2001", True, False, False)

    # =========================================================================
    # MONITOR ACTIVO DE CONEXIÓN - Verifica estado real periódicamente
    # =========================================================================
    @app.callback(
        [Output('sidebar-connection-text', 'children', allow_duplicate=True),
         Output('sidebar-connection-dot', 'className', allow_duplicate=True),
         Output('sidebar-device-port', 'children', allow_duplicate=True),
         Output('sidebar-disconnect-btn', 'disabled', allow_duplicate=True)],
        Input('connection-monitor-interval', 'n_intervals'),
        State('lang-store', 'data'),
        prevent_initial_call=True
    )
    def monitor_connection_health(n_intervals, lang):
        """
        Monitorea activamente la salud de la conexión cada 5 segundos.
        Verifica que el dispositivo siga respondiendo y actualiza el badge y sidebar.
        """
        if n_intervals is None or n_intervals == 0:
            raise PreventUpdate

        if not device_state.is_background_io_allowed():
            raise PreventUpdate
        
        try:
            # Verificar estado real del dispositivo
            is_conn, status_msg, port = device_state.verify_connection()
            
            if is_conn:
                # Dispositivo conectado y respondiendo
                return (status_label("conn.connected", lang), "connection-pulse connected",
                        port if port else "ADMX2001", False)
            else:
                # Dispositivo no responde, actualizar estado
                if status_msg == "Puerto cerrado":
                    return (status_label("conn.error", lang), "connection-pulse error",
                            status_label("conn.port_closed", lang), True)
                elif status_msg == "Sin respuesta":
                    return (status_label("conn.no_response", lang), "connection-pulse error",
                            status_label("conn.no_response", lang), True)
                else:
                    return (status_label("conn.disconnected", lang), "connection-pulse disconnected",
                            "ADMX2001", True)
        
        except Exception as e:
            logger.error(f"Error en monitor de conexión: {e}")
            raise PreventUpdate

    # =========================================================================
    # AUTO-CONNECT TRIGGER - Activa auto-conexión al iniciar
    # =========================================================================
    # Los intervals son globales pero el sidebar llega con la página. Si disparan antes,
    # Dash avisa de componentes inexistentes y se pierde la auto-conexión; por eso se
    # espera a que el sidebar exista. Se decide una sola vez por carga del navegador.
    app.clientside_callback(
        """
        function(n, autoconn_pref) {
            var no = window.dash_clientside.no_update;
            if (!n || window._zoriaSidebarReady ||
                !document.getElementById('sidebar-quick-connect-btn')) {
                return [no, no];
            }
            window._zoriaSidebarReady = true;
            return [autoconn_pref === false ? no : true, false];
        }
        """,
        Output('auto-connect-on-start', 'data'),
        Output('connection-monitor-interval', 'disabled'),
        Input('ports-interval', 'n_intervals'),
        State('autoconn-store', 'data'),
        prevent_initial_call=True
    )


def register_global_terminal_callbacks(app):
    """
    Registra los callbacks globales del terminal CLI.
    Estos callbacks están disponibles en todas las páginas.
    """
    from dash import Input, Output, State, ctx, html
    from dash.exceptions import PreventUpdate
    from datetime import datetime
    from zoria.lib.device_state import device_state
    
    # Clientside callback para inicializar terminal (teclado + arrastre)
    app.clientside_callback(
        """
        function(style) {
            console.debug('[Terminal] Callback ejecutado, style:', style);
            
            // Solo ejecutar cuando está visible
            if (!style || style.display !== 'flex') {
                return window.dash_clientside.no_update;
            }
            
            console.debug('[Terminal] Ventana mostrada, inicializando...');
            
            setTimeout(function() {
                var input = document.getElementById('command-input');
                var terminal = document.getElementById('command-modal');
                
                if (!input || !terminal) {
                    console.warn('[Terminal] Elementos no encontrados');
                    return;
                }
                
                // === INICIALIZAR TECLADO ===
                // Dash 3.x almacena dcc.Store(storage_type='session') en sessionStorage directamente
                function readHistory() {
                    try {
                        var raw = sessionStorage.getItem('command-history-store');
                        return raw ? JSON.parse(raw) : {'commands': [], 'index': -1};
                    } catch(err) {
                        return {'commands': [], 'index': -1};
                    }
                }
                function writeHistory(commands, index) {
                    try {
                        sessionStorage.setItem('command-history-store', JSON.stringify({'commands': commands, 'index': index}));
                        sessionStorage.setItem('command-history-store-timestamp', Date.now().toString());
                    } catch(err) {}
                }
                
                // Setear valor en input React (controlled component): requiere el native setter
                // para que React detecte el cambio y el callback n_submit reciba el valor correcto.
                function setReactInputValue(inputEl, val) {
                    var nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                    nativeSetter.call(inputEl, val);
                    inputEl.dispatchEvent(new Event('input', { bubbles: true }));
                }
                
                input.onkeydown = function(e) {
                    var historyData = readHistory();
                    var commands = historyData.commands || [];
                    var currentIndex = historyData.index;
                    if (currentIndex === undefined || currentIndex < 0) currentIndex = commands.length;
                    
                    if (e.key === 'Enter') {
                        return;
                    }
                    
                    if (e.key === 'ArrowUp') {
                        e.preventDefault();
                        if (commands.length > 0 && currentIndex > 0) {
                            currentIndex--;
                            setReactInputValue(input, commands[currentIndex]);
                            writeHistory(commands, currentIndex);
                        }
                        return false;
                    }
                    
                    if (e.key === 'ArrowDown') {
                        e.preventDefault();
                        if (currentIndex < commands.length - 1) {
                            currentIndex++;
                            setReactInputValue(input, commands[currentIndex]);
                            writeHistory(commands, currentIndex);
                        } else if (currentIndex === commands.length - 1) {
                            currentIndex = commands.length;
                            setReactInputValue(input, '');
                            writeHistory(commands, currentIndex);
                        }
                        return false;
                    }
                    
                    if (e.key === 'Escape') {
                        // El botón (y no solo ocultar) libera el equipo en el servidor
                        if (input.value === '') {
                            document.getElementById('terminal-close-btn').click();
                        } else {
                            setReactInputValue(input, '');
                        }
                        return false;
                    }
                    
                    if (e.key === 'l' && e.ctrlKey) {
                        e.preventDefault();
                        var clearBtn = document.getElementById('clear-terminal-btn');
                        if (clearBtn) clearBtn.click();
                        return false;
                    }
                };
                
                // === INICIALIZAR SISTEMA DE ARRASTRE ===
                terminal.classList.remove('terminal-hidden-initial');
                
                if (!window.DraggableWindows) {
                    console.error('[Terminal] DraggableWindows no disponible');
                    return;
                }
                
                if (window.DraggableWindows.isInitialized('command-modal')) {
                    console.debug('[Terminal] Ya inicializado - traer al frente');
                    window.DraggableWindows.bringToFront('command-modal');
                } else {
                    console.debug('[Terminal] Inicializando sistema de arrastre...');
                    var success = window.DraggableWindows.init('command-modal', 'terminal-header-drag', {
                        width: 700,
                        height: 500
                    });
                    
                    if (success) {
                        console.debug('[Terminal] Sistema inicializado');
                    }
                }
                
                // Enfocar input
                setTimeout(function() {
                    if (input) {
                        input.focus();
                    }
                }, 100);
                
            }, 250);
            
            return window.dash_clientside.no_update;
        }
        """,
        Output('terminal-drag-init', 'data'),
        Input('command-modal', 'style')
    )
    
    # Callback para abrir/cerrar terminal desde cualquier página
    @app.callback(
        Output('command-modal', 'style', allow_duplicate=True),
        Output('command-modal', 'className', allow_duplicate=True),
        Input('sidebar-terminal-btn', 'n_clicks'),
        Input('floating-terminal-btn', 'n_clicks'),
        Input('terminal-close-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_terminal_sidebar(sidebar_clicks, floating_clicks, close_clicks):
        """Abre o cierra el terminal desde cualquier botón"""
        if not ctx.triggered:
            raise PreventUpdate
        
        triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # Solo abrir cuando se hace clic específicamente en los botones de abrir
        if triggered_id in ['sidebar-terminal-btn', 'floating-terminal-btn']:
            if (triggered_id == 'sidebar-terminal-btn' and sidebar_clicks and sidebar_clicks > 0) or \
               (triggered_id == 'floating-terminal-btn' and floating_clicks and floating_clicks > 0):
                device_state.force_exclusive_session('terminal')
                return {'display': 'flex'}, 'draggable-window terminal-window'
        # Cerrar por botón de cerrar
        elif triggered_id == 'terminal-close-btn' and close_clicks and close_clicks > 0:
            device_state.release_exclusive_session('terminal')
            return {'display': 'none'}, 'draggable-window terminal-window'
        
        raise PreventUpdate
    
    # Callback clientside para inicializar ventana arrastrable del Terminal cuando se muestra
    app.clientside_callback(
        """
        function(style) {
            if (style && (style.display === 'flex' || style.display === 'block')) {
                // Dar tiempo a que el DOM se actualice
                setTimeout(function() {
                    if (window.DraggableWindows && !window.DraggableWindows.isInitialized('command-modal')) {
                        window.DraggableWindows.init('command-modal', 'terminal-header-drag', {width: 700, height: 500});
                        window.DraggableWindows.show('command-modal');
                    } else if (window.DraggableWindows) {
                        window.DraggableWindows.show('command-modal');
                    }
                }, 100);
            }
            return 1;
        }
        """,
        Output('terminal-initialized', 'data'),
        Input('command-modal', 'style'),
        prevent_initial_call=True
    )
    
    # Clientside callback: sync data-system-state from badge-connection data-state
    app.clientside_callback(
        """
        function(conState) {
            var terminal = document.getElementById('command-modal');
            if (terminal) {
                terminal.setAttribute('data-system-state', conState || 'idle');
            }
            return window.dash_clientside.no_update;
        }
        """,
        Output('terminal-drag-init', 'data', allow_duplicate=True),
        Input('badge-connection', 'data-state'),
        prevent_initial_call=True
    )
    
    # Callback clientside para auto-scroll del terminal cuando se actualiza el output
    app.clientside_callback(
        """
        function(children) {
            if (!children || children.length === 0) {
                return window.dash_clientside.no_update;
            }
            
            // Hacer scroll suave hacia abajo después de un pequeño delay
            setTimeout(function() {
                var terminalScreen = document.querySelector('.terminal-float-screen');
                if (terminalScreen) {
                    terminalScreen.scrollTo({
                        top: terminalScreen.scrollHeight,
                        behavior: 'smooth'
                    });
                }
            }, 50);
            
            return window.dash_clientside.no_update;
        }
        """,
        Output('terminal-scroll-trigger', 'data'),
        Input('command-output', 'children')
    )
    
    # Callback para actualizar indicador de estado del terminal + badges + system-state
    @app.callback(
        [Output('terminal-status-text', 'children'),
         Output('terminal-port-label', 'children'),
         Output('badge-connection-value', 'children'),
         Output('badge-connection', 'data-state'),
         Output('badge-port-value', 'children'),
         Output('badge-port', 'data-state'),
         Output('badge-baud-value', 'children'),
         Output('badge-baud', 'data-state'),
         Output('badge-sweep-value', 'children'),
         Output('badge-sweep', 'data-state')],
        Input('command-modal', 'style'),
        prevent_initial_call=True
    )
    def update_terminal_status(style):
        """Actualiza indicador de conexion, badges de telemetria y system-state"""
        if style and style.get('display') == 'flex':
            is_conn = device_state.is_connected
            port = device_state.port_info
            is_streaming = device_state.is_streaming_in_progress()
            is_sweep = device_state.is_sweep_in_progress()
            
            if is_streaming or is_sweep:
                status_text = "streaming"
                port_text = port or "\u2014"
                con_state = "streaming"
                port_state = "connected" if port else "idle"
                sweep_val = "active" if is_sweep else "\u2014"
                sweep_state = "streaming" if is_sweep else "idle"
                baud_val = "115200" if is_conn else "\u2014"
                baud_state = "connected" if is_conn else "idle"
            elif is_conn:
                status_text = "connected"
                port_text = port or "ADMX2001"
                con_state = "connected"
                port_state = "connected" if port else "idle"
                sweep_val = "\u2014"
                sweep_state = "idle"
                baud_val = "115200"
                baud_state = "connected"
            else:
                status_text = "disconnected"
                port_text = "\u2014"
                con_state = "disconnected"
                port_state = "disconnected"
                sweep_val = "\u2014"
                sweep_state = "disconnected"
                baud_val = "\u2014"
                baud_state = "disconnected"
            
            return (status_text, port_text,
                    status_text, con_state,
                    port_text, port_state,
                    baud_val, baud_state,
                    sweep_val, sweep_state)
        
        return ("", "\u2014",
                "\u2014", "idle",
                "\u2014", "idle",
                "\u2014", "idle",
                "\u2014", "idle")
    
    # Periodic update of terminal status bar badges
    @app.callback(
        [Output('terminal-status-text', 'children', allow_duplicate=True),
         Output('terminal-port-label', 'children', allow_duplicate=True),
         Output('badge-connection-value', 'children', allow_duplicate=True),
         Output('badge-connection', 'data-state', allow_duplicate=True),
         Output('badge-port-value', 'children', allow_duplicate=True),
         Output('badge-port', 'data-state', allow_duplicate=True),
         Output('badge-baud-value', 'children', allow_duplicate=True),
         Output('badge-baud', 'data-state', allow_duplicate=True),
         Output('badge-sweep-value', 'children', allow_duplicate=True),
         Output('badge-sweep', 'data-state', allow_duplicate=True)],
        Input('connection-monitor-interval', 'n_intervals'),
        prevent_initial_call=True
    )
    def update_terminal_badges_periodic(n_intervals):
        """Actualiza badges de telemetria del terminal periodicamente"""
        if not device_state.is_background_io_allowed():
            raise PreventUpdate
        is_conn, status_msg, port = device_state.verify_connection(force=False)
        is_streaming = device_state.is_streaming_in_progress()
        is_sweep = device_state.is_sweep_in_progress()
        
        if is_streaming or is_sweep:
            status_text = "streaming"
            port_text = port or "\u2014"
            con_state = "streaming"
            port_state = "connected" if port else "idle"
            sweep_val = "active" if is_sweep else "\u2014"
            sweep_state = "streaming" if is_sweep else "idle"
            baud_val = "115200" if is_conn else "\u2014"
            baud_state = "connected" if is_conn else "idle"
        elif is_conn:
            status_text = "connected"
            port_text = port or "ADMX2001"
            con_state = "connected"
            port_state = "connected" if port else "idle"
            sweep_val = "\u2014"
            sweep_state = "idle"
            baud_val = "115200"
            baud_state = "connected"
        else:
            status_text = "disconnected"
            port_text = "\u2014"
            con_state = "disconnected"
            port_state = "disconnected"
            sweep_val = "\u2014"
            sweep_state = "disconnected"
            baud_val = "\u2014"
            baud_state = "disconnected"
        
        return (status_text, port_text,
                status_text, con_state,
                port_text, port_state,
                baud_val, baud_state,
                sweep_val, sweep_state)
    
    # Callback de streaming - Poll de nuevas líneas cada 100ms
    @app.callback(
        [Output('command-output', 'children', allow_duplicate=True),
         Output('terminal-streaming-interval', 'disabled'),
         Output('terminal-streaming-state', 'data', allow_duplicate=True)],
        Input('terminal-streaming-interval', 'n_intervals'),
        [State('command-output', 'children'),
         State('terminal-streaming-state', 'data')],
        prevent_initial_call=True
    )
    def poll_streaming_lines(n_intervals, current_output, streaming_state):
        """
        Consulta nuevas líneas del streaming cada 100ms y las agrega al terminal.
        """
        import logging
        logger = logging.getLogger(__name__)
        
        # Log para debugging del polling
        logger.info(f"[Terminal Poll] n_intervals={n_intervals}, streaming_active={streaming_state.get('active') if streaming_state else False}")
        
        if not streaming_state or not streaming_state.get('active'):
            raise PreventUpdate
        
        # Obtener nuevas líneas
        new_lines = device_state.get_streaming_lines()
        logger.info(f"[Terminal Poll] Recibidas {len(new_lines)} líneas nuevas")
        
        if not new_lines and not device_state.is_streaming_complete():
            # No hay nuevas líneas pero el comando sigue en progreso
            raise PreventUpdate
        
        # Normalizar output
        if current_output is None:
            current_output = []
        elif not isinstance(current_output, list):
            current_output = [current_output]
        
        # Procesar nuevas líneas
        appended_count = 0
        for line_data in new_lines:
            line_type = line_data.get('type')
            line_text = line_data.get('line', '')
            
            logger.info(f"[Terminal Poll] Procesando línea tipo={line_type}, texto='{line_text[:60]}'")
            
            if line_type == 'error':
                current_output.append(
                    html.Div([
                        html.Span("", className="terminal-error-icon"),
                        html.Span(f"Error: {line_text}", className="terminal-error-text")
                    ], className="terminal-line terminal-error-line")
                )
                appended_count += 1
            elif line_type == 'data' and line_text:
                # Filtrar eco del comando (doble check por si acaso)
                cmd = streaming_state.get('command', '').strip().lower()
                if line_text.strip().lower() == cmd:
                    logger.info(f"[Terminal Poll] Eco del comando filtrado: '{line_text}'")
                    continue
                
                # Determinar clase CSS
                line_lower = line_text.lower()
                if any(err in line_lower for err in ['error', 'fail', 'invalid', 'unknown']):
                    css_class = "terminal-response-line terminal-response-error"
                    prefix = html.Span("", className="terminal-error-icon")
                elif any(ok in line_lower for ok in ['ok', 'success', 'done', 'ready', 'pass']):
                    css_class = "terminal-response-line terminal-response-success"
                    prefix = html.Span("", className="terminal-success-icon")
                elif any(warn in line_lower for warn in ['warning', 'warn', 'caution']):
                    css_class = "terminal-response-line terminal-response-warning"
                    prefix = html.Span("", className="terminal-warning-icon")
                else:
                    css_class = "terminal-response-line"
                    prefix = html.Span("  ", className="terminal-indent")
                
                current_output.append(
                    html.Div([prefix, html.Span(line_text, className=css_class)], className="terminal-line")
                )
                appended_count += 1

        # Acumular cantidad de líneas realmente mostradas durante el streaming
        streaming_state['received'] = streaming_state.get('received', 0) + appended_count
        
        # Verificar si el comando terminó
        if device_state.is_streaming_complete():
            logger.info("[Terminal] Streaming completado, desactivando polling")

            # Si no se recibió ninguna línea útil, mostrar feedback explícito
            if streaming_state.get('received', 0) == 0:
                current_output.append(
                    html.Div([
                        html.Span("  ", className="terminal-indent"),
                        html.Span("(sin respuesta del dispositivo)", className="terminal-empty-response text-muted")
                    ], className="terminal-line")
                )
                current_output.append(
                    html.Div([
                        html.Span("", className="text-info"),
                        html.Span("Verifique que el comando sea correcto. Use ", className="text-muted"),
                        html.Code("help", className="terminal-code"),
                        html.Span(" para ver comandos disponibles.", className="text-muted")
                    ], className="terminal-line")
                )
            
            # Agregar separador
            current_output.append(html.Div(className="terminal-separator"))
            
            # Limitar output
            if len(current_output) > 500:
                current_output = current_output[-500:]
            
            # Desactivar streaming
            streaming_state['active'] = False
            return current_output, True, streaming_state  # True = deshabilitar Interval
        
        # Limitar output mientras va creciendo
        if len(current_output) > 500:
            current_output = current_output[-500:]
        
        # Continuar polling
        return current_output, False, streaming_state  # False = mantener Interval activo
    
    # Callback principal para manejar comandos del terminal
    @app.callback(
        [Output('command-output', 'children', allow_duplicate=True),
         Output('command-input', 'value', allow_duplicate=True),
         Output('command-history-store', 'data', allow_duplicate=True),
         Output('terminal-streaming-state', 'data', allow_duplicate=True),
         Output('terminal-streaming-interval', 'disabled', allow_duplicate=True),
         Output('terminal-password-state', 'data', allow_duplicate=True)],
        [Input('command-input', 'n_submit'),
         Input('quick-measure-btn', 'n_clicks'),
         Input('quick-help-btn', 'n_clicks'),
         Input('quick-status-btn', 'n_clicks'),
         Input('quick-version-btn', 'n_clicks'),
         Input('clear-terminal-btn', 'n_clicks')],
        [State('command-input', 'value'),
         State('command-output', 'children'),
         State('command-history-store', 'data'),
         State('terminal-password-state', 'data')],
        prevent_initial_call=True
    )
    def handle_terminal_command_global(
        n_submit, measure_clicks, help_clicks, status_clicks, version_clicks,
        clear_clicks, command_text, current_output, history_store, password_state
    ):
        """
        Maneja todos los comandos del terminal CLI globalmente.
        Versión optimizada con procesamiento rápido.
        """
        import logging
        logger = logging.getLogger(__name__)
        
        # Inicializar historial
        if history_store is None:
            history_store = {'commands': [], 'index': -1}
        
        # Inicializar password_state
        if password_state is None:
            password_state = {'waiting': False, 'original_command': ''}
        
        if not ctx.triggered:
            return current_output or [], "", history_store, {'active': False, 'command': ''}, True, password_state
        
        triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # Normalizar output
        if current_output is None:
            current_output = []
        elif not isinstance(current_output, list):
            current_output = [current_output]
        
        # Timestamp para todas las operaciones del terminal
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # ===== LIMPIAR TERMINAL =====
        if triggered_id == 'clear-terminal-btn':
            welcome = html.Div([
                html.Div([
                    html.Span("$ ", className="text-success fw-bold"),
                    html.Span("clear", className="text-light")
                ], className="terminal-line"),
                html.Div([
                    html.Span("→ Terminal limpiada", className="text-muted")
                ], className="terminal-line mb-2")
            ])
            return [welcome], "", history_store, {'active': False, 'command': ''}, True, password_state
        
        # ===== DETERMINAR COMANDO =====
        cmd_normalize_warning = None
        quick_commands = {
            'quick-measure-btn': 'z',
            'quick-help-btn': 'help',
            'quick-status-btn': 'status',
            'quick-version-btn': 'version'
        }
        
        if triggered_id in quick_commands:
            command = quick_commands[triggered_id]
        elif triggered_id == 'command-input' and n_submit and n_submit > 0:
            from zoria.lib.utils import normalize_cli_command
            raw_command = (command_text or "").strip()
            command, cmd_normalize_warning = normalize_cli_command(raw_command)
            if cmd_normalize_warning:
                logger.warning(f"[Terminal] {cmd_normalize_warning}")
            if not command:
                return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
            # Log para debug
            logger.info(f"[Terminal] Comando recibido: '{command}'")
        else:
            return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state

        cmd_lower_early = command.lower()

        # Calibración de medición: nunca interpretar como contraseña interactiva
        if any(
            cmd_lower_early == x or cmd_lower_early.startswith(x + ' ')
            for x in ('calibrate open', 'calibrate short', 'calibrate rt')
        ):
            password_state = {'waiting': False, 'original_command': ''}

        # ===== AUTO-STOP STREAMING SI HAY COMANDO NUEVO =====
        if not password_state.get('waiting', False):
            try:
                if device_state.is_streaming_in_progress() and cmd_lower_early != 'stop':
                    current_output.append(
                        html.Div([
                            html.Span("⏹ ", className="text-warning"),
                            html.Span("Deteniendo streaming activo...", className="text-muted fst-italic")
                        ], className="terminal-line")
                    )
                    device_state.prepare_exclusive_access(stop_streaming_timeout=8.0)
            except Exception as e:
                logger.warning(f"[Terminal] No se pudo detener streaming automáticamente: {e}")
        
        # ===== MANEJO DE PASSWORD: Si estamos esperando una contraseña =====
        if password_state.get('waiting', False):
            logger.info("[Terminal] PASSWORD MODE: enviando contraseña (espera commit flash)")
            
            # El comando actual es la contraseña
            password = command
            if password.lower() == 'analog123':
                password = 'Analog123'
            original_command = password_state.get('original_command', '')
            keep_password_mode = False
            
            # Mostrar en terminal que se envió la contraseña (oculta)
            current_output.append(
                html.Div([
                    html.Span(f"[{timestamp}] ", className="terminal-prompt"),
                    html.Span("*" * len(password), className="text-muted"),  # Ocultar contraseña
                    html.Span(" (password)", className="text-muted fst-italic ms-2")
                ], className="terminal-line")
            )
            
            # Obtener dispositivo
            device = device_state.device
            is_device_connected = device_state.is_connected
            
            if is_device_connected and device is not None:
                try:
                    from zoria.lib.calibration import send_password_and_read

                    device_state.prepare_exclusive_access(stop_streaming_timeout=4.0)
                    if not device_state._operation_lock.acquire(blocking=True, timeout=30.0):
                        raise TimeoutError(
                            "Puerto ocupado; espere a que termine otra operación."
                        )
                    device_state._operation_lock_owner = 'terminal'
                    try:
                        current_output.append(
                            html.Div([
                                html.Span("", className="text-info"),
                                html.Span(
                                    "Guardando en flash (puede tardar ~10 s)...",
                                    className="text-muted fst-italic",
                                ),
                            ], className="terminal-line")
                        )
                        cleaned_lines, need_retry, success = send_password_and_read(
                            device, password, read_timeout=45.0
                        )
                    finally:
                        device_state._operation_lock_owner = None
                        device_state._operation_lock.release()
                    keep_password_mode = need_retry and not success

                    if not cleaned_lines and success:
                        cleaned_lines = ['commit : success']

                    if cleaned_lines:
                        for line in cleaned_lines:
                            # Determinar clase CSS
                            line_lower = line.lower()
                            if success or ('commit' in line_lower and 'success' in line_lower):
                                css_class = "terminal-response-success"
                                prefix = html.Span("", className="terminal-success-icon")
                            elif any(
                                k in line_lower
                                for k in ('invalid', 'incorrect', 'fail', 'error')
                            ):
                                css_class = "terminal-response-error"
                                prefix = html.Span("", className="terminal-error-icon")
                                keep_password_mode = True
                            elif line_lower.startswith('freq :'):
                                css_class = "terminal-response-warning"
                                prefix = html.Span("", className="terminal-warning-icon")
                                line = (
                                    "Respuesta inesperada (¿prompt PASSWORD> expirado?). "
                                    "Vuelva a ejecutar calibrate commit."
                                )
                                keep_password_mode = False
                            elif "command" in line_lower and "not found" in line_lower:
                                css_class = "terminal-response-warning"
                                prefix = html.Span("", className="terminal-warning-icon")
                                line = "Contraseña incorrecta o prompt expirado. Intente nuevamente."
                                keep_password_mode = True
                            elif 'error' in line_lower or 'fail' in line_lower:
                                css_class = "terminal-response-error"
                                prefix = html.Span("", className="terminal-error-icon")
                            else:
                                css_class = "terminal-response-line"
                                prefix = html.Span("  ", className="terminal-indent")
                            
                            current_output.append(
                                html.Div([prefix, html.Span(line, className=css_class)], className="terminal-line")
                            )
                    elif need_retry:
                        keep_password_mode = True
                        current_output.append(
                            html.Div([
                                html.Span("", className="terminal-warning-icon"),
                                html.Span(
                                    "Contraseña incorrecta o prompt expirado.",
                                    className="terminal-response-warning",
                                ),
                            ], className="terminal-line")
                        )
                    else:
                        current_output.append(
                            html.Div([
                                html.Span("", className="text-warning"),
                                html.Span("Sin respuesta del dispositivo", className="text-muted")
                            ], className="terminal-line")
                        )
                    
                except Exception as e:
                    logger.error(f"[Terminal] Error enviando contraseña: {e}")
                    current_output.append(
                        html.Div([
                            html.Span("", className="terminal-error-icon"),
                            html.Span(f"Error: {str(e)}", className="terminal-response-error")
                        ], className="terminal-line")
                    )
            else:
                current_output.append(
                    html.Div([
                        html.Span("", className="terminal-error-icon"),
                        html.Span("Error: Dispositivo no conectado", className="terminal-response-error")
                    ], className="terminal-line")
                )
            
            # Mantener modo password si el dispositivo aún lo requiere
            if keep_password_mode:
                password_state = {'waiting': True, 'original_command': original_command}
                current_output.append(
                    html.Div([
                        html.Span("", className="text-warning"),
                        html.Span("PASSWORD> ", className="terminal-response-warning fw-bold"),
                        html.Span("Reingrese la contraseña.", className="text-muted fst-italic")
                    ], className="terminal-line")
                )
            else:
                password_state = {'waiting': False, 'original_command': ''}
            
            # Agregar separador
            current_output.append(html.Div(className="terminal-separator"))
            if len(current_output) > 500:
                current_output = current_output[-500:]
            
            return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
        
        # ===== AGREGAR AL HISTORIAL =====
        if triggered_id == 'command-input':
            if command and (not history_store['commands'] or history_store['commands'][-1] != command):
                history_store['commands'].append(command)
                if len(history_store['commands']) > 100:
                    history_store['commands'] = history_store['commands'][-100:]
            history_store['index'] = len(history_store['commands'])
        
        # Obtener referencia al dispositivo desde el estado global
        device = device_state.device
        is_device_connected = device_state.is_connected
        
        # ===== PROCESAR COMANDO =====
        # Línea del comando
        cmd_block = html.Div([
            html.Div([
                html.Span(f"[{timestamp}] ", className="terminal-timestamp"),
                html.Span("", className="terminal-prompt-symbol"),
                html.Span(command, className="terminal-cmd-text")
            ], className="terminal-line")
        ])
        current_output.append(cmd_block)

        if cmd_normalize_warning:
            current_output.append(
                html.Div([
                    html.Span("", className="text-warning"),
                    html.Span(cmd_normalize_warning, className="text-muted fst-italic")
                ], className="terminal-line")
            )

        # ===== CORRECCIÓN DE COMANDOS COMUNES =====
        cmd_lower = command.lower()

        import re as _re_cal
        _rt_match = _re_cal.match(
            r'^calibrate\s+rt\s+([-+eE0-9.]+)\s+xt\s+([-+eE0-9.]+)\s*$',
            command.strip(),
            _re_cal.IGNORECASE,
        )
        if _rt_match:
            from zoria.lib.utils import format_calibrate_load_command
            try:
                command = format_calibrate_load_command(
                    float(_rt_match.group(1)),
                    float(_rt_match.group(2)),
                )
                cmd_lower = command.lower()
            except ValueError:
                pass
        
        # Detectar "calibration" y sugerir "calibrate"
        if cmd_lower.startswith('calibration '):
            current_output.append(
                html.Div([
                    html.Span("Warn: ", className="text-warning fw-bold"),
                    html.Span("Command 'calibration' not found", className="terminal-response-line")
                ], className="terminal-line")
            )
            current_output.append(
                html.Div([
                    html.Span("", className="text-info"),
                    html.Span("Did you mean: ", className="text-muted"),
                    html.Code(f"calibrate {' '.join(command.split()[1:])}", className="terminal-code text-info")
                ], className="terminal-line")
            )
            current_output.append(html.Div(className="terminal-separator"))
            if len(current_output) > 500:
                current_output = current_output[-500:]
            return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
        
        # ===== COMANDOS LOCALES (funcionan siempre, con o sin hardware) =====
        
        # Comando debug: cambiar nivel de logging en tiempo de ejecución
        if cmd_lower in ['debug on', 'debug off', 'debug info']:
            if cmd_lower == 'debug on':
                logging.getLogger().setLevel(logging.DEBUG)
                logging.getLogger('lib.admx2001').setLevel(logging.DEBUG)
                logging.getLogger('lib.device_state').setLevel(logging.DEBUG)
                msg = "Logging detallado ACTIVADO (DEBUG)"
                css_class = "terminal-response-success"
            elif cmd_lower == 'debug off':
                logging.getLogger().setLevel(logging.WARNING)
                logging.getLogger('lib.admx2001').setLevel(logging.WARNING)
                logging.getLogger('lib.device_state').setLevel(logging.WARNING)
                msg = "Logging detallado DESACTIVADO (WARNING)"
                css_class = "terminal-response-warning"
            elif cmd_lower == 'debug info':
                logging.getLogger().setLevel(logging.INFO)
                logging.getLogger('lib.admx2001').setLevel(logging.INFO)
                logging.getLogger('lib.device_state').setLevel(logging.INFO)
                msg = "Logging nivel INFO (normal)"
                css_class = "terminal-response-line"
            
            current_output.append(
                html.Div([
                    html.Span("  ", className="terminal-indent"),
                    html.Span(msg, className=css_class)
                ], className="terminal-line")
            )
            current_output.append(
                html.Div([
                    html.Span("", className="text-info"),
                    html.Span("Los logs se muestran en la consola donde se ejecutó app.py", className="text-muted small")
                ], className="terminal-line")
            )
            current_output.append(html.Div(className="terminal-separator"))
            if len(current_output) > 500:
                current_output = current_output[-500:]
            return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
        
        if cmd_lower == 'version':
            # Comando version: mostrar información local y del hardware
            response_children = [
                html.Div([
                    html.Span("  ", className="terminal-indent"),
                    html.Span("SOFTWARE:", className="terminal-response-line text-info fw-bold")
                ], className="terminal-line"),
                html.Div([
                    html.Span("    ", className="terminal-indent"),
                    html.Span("ZORIA Dashboard v1.0.0", className="terminal-response-line terminal-response-success")
                ], className="terminal-line"),
                html.Div([
                    html.Span("    ", className="terminal-indent"),
                    html.Span("Python Dashboard for ADMX2001 Impedance Analyzer", className="terminal-response-line")
                ], className="terminal-line"),
                html.Div([
                    html.Span("    ", className="terminal-indent"),
                    html.Span("Authors: Mario R. Montero, Juan C. Alvarez, Francisco J. Racedo N.", className="terminal-response-line")
                ], className="terminal-line"),
                html.Div([
                    html.Span("  ", className="terminal-indent"),
                    html.Span("", className="terminal-response-line")
                ], className="terminal-line"),
            ]
            
            # Intentar obtener información del hardware
            if is_device_connected and device is not None:
                try:
                    hw_response = device_state.send_command('*idn', owner='terminal')
                    response_children.append(
                        html.Div([
                            html.Span("  ", className="terminal-indent"),
                            html.Span("HARDWARE:", className="terminal-response-line text-warning fw-bold")
                        ], className="terminal-line")
                    )
                    if hw_response:
                        for line in hw_response:
                            if line.strip():
                                response_children.append(
                                    html.Div([
                                        html.Span("    ", className="terminal-indent"),
                                        html.Span(line.strip(), className="terminal-response-line terminal-response-success")
                                    ], className="terminal-line")
                                )
                    else:
                        response_children.append(
                            html.Div([
                                html.Span("    ", className="terminal-indent"),
                                html.Span("(sin respuesta del hardware)", className="terminal-response-line text-muted")
                            ], className="terminal-line")
                        )
                except Exception as e:
                    response_children.append(
                        html.Div([
                            html.Span("  ", className="terminal-indent"),
                            html.Span("HARDWARE:", className="terminal-response-line text-warning fw-bold")
                        ], className="terminal-line")
                    )
                    response_children.append(
                        html.Div([
                            html.Span("    ", className="terminal-indent"),
                            html.Span(f"Error al consultar hardware: {str(e)}", className="terminal-response-line terminal-response-error")
                        ], className="terminal-line")
                    )
            else:
                response_children.append(
                    html.Div([
                        html.Span("  ", className="terminal-indent"),
                        html.Span("HARDWARE:", className="terminal-response-line text-warning fw-bold")
                    ], className="terminal-line")
                )
                response_children.append(
                    html.Div([
                        html.Span("    ", className="terminal-indent"),
                        html.Span("No conectado (modo simulación)", className="terminal-response-line text-muted")
                    ], className="terminal-line")
                )
            
            current_output.append(html.Div(response_children))
            current_output.append(html.Div(className="terminal-separator"))
            if len(current_output) > 500:
                current_output = current_output[-500:]
            return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
        
        # Verificar si hay dispositivo conectado
        if is_device_connected and device is not None:
            # ===== MODO REAL: Usar dispositivo ADMX2001 =====

            # ===== COMANDOS LOCALES EN MODO REAL =====
            if cmd_lower == 'help' or cmd_lower.startswith('help '):
                # Mostrar help formateado localmente (el blob del firmware no es legible en web)
                help_lines = [
                    "════════════════════════════════════════════════════",
                    "ADMX2001B CLI · HELP",
                    "Referencia rápida alineada a DOCUMENTACION_OFICIAL",
                    "════════════════════════════════════════════════════",
                    "",
                    "USO:",
                    "  help                      Lista de comandos",
                    "  help <comando>            Ayuda detallada",
                    "",
                    "MEDICIÓN:",
                    "  z                         Ejecutar medición/sweep",
                    "  frequency <valor_kHz>     Ej: 100 => 100 kHz, 0 => modo DC",
                    "  magnitude <V>             0.01 a 2 V",
                    "  offset <V>                -5 V a +5 V",
                    "  average <1-256>           Promediado de muestras",
                    "  count <n>                 Cantidad de puntos del sweep",
                    "  mdelay <ms>               Retardo previo a medición",
                    "  tdelay <ms>               Retardo post-trigger",
                    "",
                    "DISPLAY:",
                    "  display <0-18>            Modo de salida",
                    "  display 6                 R/X (default)",
                    "  display 7                 |Z|/deg",
                    "  display 15                G/B",
                    "",
                    "GANANCIA / RANGO:",
                    "  setgain                   Ver configuración actual",
                    "  setgain auto              Activar auto-ranging",
                    "  setgain ch0 <0-3>         Ganancia de voltaje",
                    "  setgain ch1 <0-3>         Ganancia de corriente",
                    "",
                    "BARRIDOS:",
                    "  sweep_type frequency <inicio> <fin>",
                    "  sweep_scale <log|linear>",
                    "",
                    "CALIBRACIÓN:",
                    "  calibrate open",
                    "  calibrate short",
                    "  calibrate rt <R> xt <X>",
                    "  calibrate commit <pass> [ts]",
                    "  calibrate list",
                    "",
                    "SISTEMA:",
                    "  *idn | status | reset | version | debug on|off|info",
                    "",
                    "TIP: usa 'help <comando>' para ver sintaxis exacta del firmware.",
                ]
                import re as _re
                response_children = []
                for line in help_lines:
                    if line.startswith('═') or line.startswith('─'):
                        response_children.append(html.Div(html.Span(line, style={'color': 'var(--t-accent)', 'fontWeight': '600'}), className="terminal-line"))
                    elif line and not line.startswith(' ') and line[0].isupper() and ':' in line:
                        response_children.append(html.Div(html.Span(line, style={'color': 'var(--t-text-secondary)', 'fontWeight': '700', 'marginTop': '4px', 'display': 'block'}), className="terminal-line"))
                    elif line == '':
                        response_children.append(html.Div(style={'height': '4px'}, className="terminal-line"))
                    elif line.startswith('  '):
                        m = _re.match(r'^(  \S[^\s]*)(\s{2,})(.*)', line)
                        if m:
                            response_children.append(html.Div([html.Span(m.group(1), style={'color': 'var(--t-text-primary)'}), html.Span(m.group(3), style={'color': 'var(--t-text-muted)', 'marginLeft': '1ch'})], className="terminal-line", style={'paddingLeft': '1rem'}))
                        else:
                            response_children.append(html.Div(html.Span(line, style={'color': 'var(--t-text-primary)'}), className="terminal-line", style={'paddingLeft': '1rem'}))
                    else:
                        response_children.append(html.Div(html.Span(line, style={'color': 'var(--t-text-muted)', 'fontStyle': 'italic'}), className="terminal-line"))
                current_output.append(html.Div(response_children))
                current_output.append(html.Div(className="terminal-separator"))
                if len(current_output) > 500:
                    current_output = current_output[-500:]
                return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state

            if cmd_lower == 'status':
                status_lines = [
                    f"Conexión: {'Conectado' if device_state.is_connected else 'Desconectado'}",
                    f"Puerto: {device_state.port_info or 'N/A'}",
                    f"Streaming activo: {'Sí' if device_state.is_streaming_in_progress() else 'No'}"
                ]
                response_lines = status_lines
                response_children = []
                for line in response_lines:
                    response_children.append(
                        html.Div([
                            html.Span("  ", className="terminal-indent"),
                            html.Span(line, className="terminal-response-line")
                        ], className="terminal-line")
                    )
                current_output.append(html.Div(response_children))
                current_output.append(html.Div(className="terminal-separator"))
                if len(current_output) > 500:
                    current_output = current_output[-500:]
                return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state

            if cmd_lower == 'stop':
                try:
                    device_state.stop_streaming_command(wait_timeout=3.0)
                except Exception as e:
                    logger.warning(f"[Terminal] Error en stop: {e}")

                current_output.append(
                    html.Div([
                        html.Span("", className="terminal-success-icon"),
                        html.Span("Streaming detenido", className="terminal-response-success")
                    ], className="terminal-line")
                )
                current_output.append(html.Div(className="terminal-separator"))
                if len(current_output) > 500:
                    current_output = current_output[-500:]
                return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
            
            # Detectar comandos que deben usar STREAMING (respuestas en tiempo real)
            cmd_lower_check = cmd_lower if 'cmd_lower' in locals() else command.lower()
            use_streaming = cmd_lower_check in ['sweep', 'z']
            
            if use_streaming:
                # ===== MODO STREAMING: Mostrar datos en tiempo real =====
                logger.info(f"[Terminal] Iniciando streaming para: '{command}'")
                
                # Agregar mensaje de ejecución
                current_output.append(
                    html.Div([
                        html.Span("", className="text-warning"),
                        html.Span(f"Ejecutando: {command}...", className="text-muted fst-italic")
                    ], className="terminal-line")
                )
                
                # Iniciar streaming en thread separado
                stream_timeout = 45.0 if cmd_lower_check == 'z' else 30.0
                device_state.start_streaming_command(
                    command, timeout=stream_timeout, owner='terminal_streaming'
                )
                
                # Activar polling interval
                streaming_state = {'active': True, 'command': command, 'received': 0}
                return current_output, "", history_store, streaming_state, False, password_state  # False = activar Interval
            
            # ===== MODO NORMAL: Esperar respuesta completa =====
            try:
                logger.info(f"[Terminal] ▶ Enviando: '{command}'")

                # ===== MANEJO ESPECIAL: calibrate erase (requiere contraseña) =====
                if cmd_lower_check.startswith('calibrate erase'):
                    parts = command.split()
                    erase_password = parts[2] if len(parts) >= 3 else None

                    import time
                    erase_cmd = "calibrate erase"
                    from zoria.lib.utils import clean_response_line

                    try:
                        device = device_state.device
                        device.serial.reset_input_buffer()
                        device.serial.reset_output_buffer()

                        # Enviar comando erase
                        device.serial.write((erase_cmd + '\n').encode('utf-8'))
                        device.serial.flush()

                        # Esperar prompt PASSWORD>
                        first_buffer = bytearray()
                        timeout = 5.0
                        start_time = time.time()
                        password_prompt_received = False

                        while (time.time() - start_time) < timeout:
                            if device.serial.in_waiting:
                                first_buffer.extend(device.serial.read(device.serial.in_waiting))
                                first_text = first_buffer.decode('utf-8', errors='ignore')
                                if 'PASSWORD>' in first_text.upper():
                                    password_prompt_received = True
                                    time.sleep(0.05)
                                    if device.serial.in_waiting:
                                        first_buffer.extend(device.serial.read(device.serial.in_waiting))
                                    break
                            else:
                                time.sleep(0.05)

                        first_text = first_buffer.decode('utf-8', errors='ignore')

                        # Si no vino password inline, entrar a modo interactivo
                        if not erase_password:
                            response = []
                            for line in first_text.split('\n'):
                                clean_line = clean_response_line(line)
                                if clean_line and clean_line.lower() != erase_cmd:
                                    response.append(clean_line)

                            if password_prompt_received:
                                password_state = {'waiting': True, 'original_command': erase_cmd}
                                current_output.append(
                                    html.Div([
                                        html.Span("", className="text-warning"),
                                        html.Span("PASSWORD> ", className="terminal-response-warning fw-bold"),
                                        html.Span("Ingrese la contraseña:", className="text-muted fst-italic")
                                    ], className="terminal-line")
                                )
                                current_output.append(
                                    html.Div([
                                        html.Span("", className="text-info"),
                                        html.Span("Contraseña predeterminada: ", className="text-muted"),
                                        html.Code("Analog123", className="terminal-code text-success")
                                    ], className="terminal-line")
                                )
                                current_output.append(html.Div(className="terminal-separator"))
                                if len(current_output) > 500:
                                    current_output = current_output[-500:]
                                return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state

                            # Si no detecta PASSWORD>, mostrar lo que haya
                            response = response or ["No se recibió prompt PASSWORD> para calibrate erase"]

                        else:
                            # Password inline: enviar contraseña y leer respuesta final
                            device.serial.write((erase_password + '\n').encode('utf-8'))
                            device.serial.flush()

                            final_buffer = bytearray()
                            timeout = 6.0
                            start_time = time.time()
                            while (time.time() - start_time) < timeout:
                                if device.serial.in_waiting:
                                    final_buffer.extend(device.serial.read(device.serial.in_waiting))
                                    final_text = final_buffer.decode('utf-8', errors='ignore')
                                    if 'ADMX2001>' in final_text or 'success' in final_text.lower() or 'invalid' in final_text.lower() or 'done' in final_text.lower():
                                        time.sleep(0.05)
                                        if device.serial.in_waiting:
                                            final_buffer.extend(device.serial.read(device.serial.in_waiting))
                                        break
                                else:
                                    time.sleep(0.05)

                            response = []
                            for line in (first_text + final_buffer.decode('utf-8', errors='ignore')).split('\n'):
                                clean_line = clean_response_line(line)
                                if not clean_line:
                                    continue
                                if clean_line.lower() == erase_cmd:
                                    continue
                                if clean_line == erase_password:
                                    continue
                                response.append(clean_line)

                    except Exception as e:
                        logger.error(f"[Terminal] Error en erase: {e}")
                        import traceback
                        traceback.print_exc()
                        response = [f"Error: {e}"]
                
                # ===== calibrate commit: interactivo o inline =====
                elif cmd_lower_check.startswith('calibrate commit'):
                    from zoria.lib.calibration_parser import parse_calibrate_commit_args
                    from zoria.lib.calibration import (
                        run_calibrate_commit_serial,
                        start_password_prompt_command,
                    )

                    timestamp, inline_password = parse_calibrate_commit_args(command)
                    try:
                        if inline_password:
                            ts = int(float(timestamp)) if timestamp else None
                            response = run_calibrate_commit_serial(
                                device_state.device,
                                password=inline_password,
                                timestamp=ts,
                            )
                            logger.info(
                                f"[Terminal] calibrate commit OK ({len(response)} líneas)"
                            )
                        else:
                            if timestamp:
                                commit_cmd = f"calibrate commit {timestamp}"
                            else:
                                commit_cmd = "calibrate commit"

                            got_prompt = False
                            response = None
                            device_state.prepare_exclusive_access(stop_streaming_timeout=4.0)
                            if not device_state._operation_lock.acquire(
                                blocking=True, timeout=30.0
                            ):
                                response = [
                                    "Puerto ocupado; no se pudo iniciar calibrate commit."
                                ]
                            else:
                                device_state._operation_lock_owner = 'terminal'
                                try:
                                    _, got_prompt = start_password_prompt_command(
                                        device_state.device, commit_cmd
                                    )
                                finally:
                                    device_state._operation_lock_owner = None
                                    device_state._operation_lock.release()

                            if got_prompt:
                                password_state = {
                                    'waiting': True,
                                    'original_command': commit_cmd,
                                }
                                current_output.append(
                                    html.Div([
                                        html.Span("", className="text-warning"),
                                        html.Span(
                                            "PASSWORD> ",
                                            className="terminal-response-warning fw-bold",
                                        ),
                                        html.Span(
                                            "Ingrese la contraseña:",
                                            className="text-muted fst-italic",
                                        ),
                                    ], className="terminal-line")
                                )
                                current_output.append(
                                    html.Div([
                                        html.Span("", className="text-info"),
                                        html.Span(
                                            "Contraseña predeterminada: ",
                                            className="text-muted",
                                        ),
                                        html.Code(
                                            "Analog123",
                                            className="terminal-code text-success",
                                        ),
                                    ], className="terminal-line")
                                )
                                current_output.append(html.Div(className="terminal-separator"))
                                if len(current_output) > 500:
                                    current_output = current_output[-500:]
                                return (
                                    current_output,
                                    "",
                                    history_store,
                                    {'active': False, 'command': ''},
                                    True,
                                    password_state,
                                )
                            if response is None:
                                response = [
                                    f"No se recibió PASSWORD> tras '{commit_cmd}'"
                                ]
                    except Exception as e:
                        logger.error(f"[Terminal] calibrate commit falló: {e}")
                        response = [f"Error: {e}"]
                
                # Determinar timeout según el comando
                elif cmd_lower_check.startswith('calibrate') or cmd_lower_check == '*idn' or cmd_lower_check == 'z':
                    is_cal_measurement = any(
                        x in cmd_lower_check
                        for x in ('calibrate open', 'calibrate short', 'calibrate rt')
                    )
                    timeout = 120.0 if is_cal_measurement else 30.0
                    lock_timeout = 90.0

                    if is_cal_measurement:
                        device_state.prepare_exclusive_access(stop_streaming_timeout=8.0)
                        current_output.append(
                            html.Div([
                                html.Span("", className="text-info"),
                                html.Span(
                                    "Enviando al ADMX2001 (puede tardar con frecuencia baja)...",
                                    className="text-muted fst-italic"
                                )
                            ], className="terminal-line")
                        )

                    logger.info(
                        f"[Terminal] ⏱ timeout={timeout}s lock_timeout={lock_timeout}s"
                    )
                    response = device_state.send_command(
                        command,
                        timeout=timeout,
                        lock_timeout=lock_timeout,
                        preempt_streaming=is_cal_measurement,
                        owner='terminal',
                    )
                else:
                    # Comandos rápidos, usar timeout default
                    response = device_state.send_command(
                        command, lock_timeout=15.0, owner='terminal'
                    )
                
                logger.info(f"[Terminal] ◀ Recibido: {len(response) if response else 0} líneas")

                # Calibración vacía: no reenviar aquí (bloquea el lock si otro callback sigue activo).
                # admx2001 ya espera más allá del eco VT100 y reintenta en send_command.
                if (not response) and any(
                    x in cmd_lower_check
                    for x in ('calibrate open', 'calibrate short', 'calibrate rt')
                ):
                    current_output.append(
                        html.Div([
                            html.Span("⚠ ", className="text-warning"),
                            html.Span(
                                "Sin datos de medición (solo eco del terminal). "
                                "Espere 1–2 min y no pulse el comando varias veces. "
                                "Configure frequency/magnitude/average antes de calibrate.",
                                className="text-muted fst-italic"
                            )
                        ], className="terminal-line")
                    )
                
                # Log completo de la respuesta para comandos de calibración
                if cmd_lower_check.startswith('calibrate'):
                    logger.info(f"[Terminal] DEBUG CALIBRATE - Command: '{command}'")
                    logger.info(f"[Terminal] DEBUG CALIBRATE - Response type: {type(response)}")
                    logger.info(f"[Terminal] DEBUG CALIBRATE - Response is None: {response is None}")
                    if response:
                        logger.info(f"[Terminal] DEBUG CALIBRATE - Response length: {len(response)}")
                        logger.info(f"[Terminal] DEBUG CALIBRATE - Todas las líneas:")
                        for idx, line in enumerate(response):
                            logger.info(f"[Terminal]    [{idx}] {repr(line)}")
                    else:
                        logger.error(f"[Terminal] DEBUG CALIBRATE - Respuesta es None o vacía!")
                        logger.error(f"[Terminal] DEBUG - Probablemente el dispositivo tardó mucho en responder")
                
                # Log de respuesta cruda para debug (primeras 10 líneas)
                if response:
                    for idx, line in enumerate(response[:10]):
                        logger.info(f"[Terminal] RAW[{idx}]: '{line}'")
                    if len(response) > 10:
                        logger.info(f"[Terminal] ... y {len(response)-10} líneas más")
                
                if response:
                    # Procesar líneas de respuesta de forma optimizada
                    # Para comandos de calibración, usar filtrado menos agresivo
                    is_calibrate_cmd = cmd_lower_check.startswith('calibrate')
                    
                    # Detectar si hay prompt de PASSWORD (indica que necesita contraseña)
                    has_password_prompt = any('PASSWORD>' in line or 'password>' in line.lower() for line in response)
                    
                    if has_password_prompt:
                        logger.warning(f"[Terminal] PASSWORD> detectado - esperando contraseña del usuario")
                        
                        # Establecer estado: esperando contraseña
                        password_state = {'waiting': True, 'original_command': command}
                        
                        # Mostrar prompt de contraseña al usuario
                        current_output.append(
                            html.Div([
                                html.Span("", className="text-warning"),
                                html.Span("PASSWORD> ", className="terminal-response-warning fw-bold"),
                                html.Span("Ingrese la contraseña:", className="text-muted fst-italic")
                            ], className="terminal-line")
                        )
                        current_output.append(
                            html.Div([
                                html.Span("", className="text-info"),
                                html.Span("Contraseña predeterminada: ", className="text-muted"),
                                html.Code("Analog123", className="terminal-code text-success")
                            ], className="terminal-line")
                        )
                        current_output.append( html.Div(className="terminal-separator"))
                        if len(current_output) > 500:
                            current_output = current_output[-500:]
                        
                        # NO limpiar el input, retornar con password_state activo
                        return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
                    
                    # Filtrar eco del comando que puede aparecer al inicio O al final
                    cleaned_lines = []
                    
                    for idx, line in enumerate(response):
                        line_stripped = line.strip()
                        
                        # Saltar líneas completamente vacías
                        if not line_stripped:
                            # Para comandos de calibración, mantener como separadores si ya hay contenido
                            if is_calibrate_cmd and cleaned_lines:
                                cleaned_lines.append("")
                            continue
                        
                        # Filtrar eco: SOLO si es exactamente igual al comando
                        # Para comandos de calibración, ser muy estricto ya que la salida es importante
                        is_first_line = idx == 0
                        is_last_line = idx == len(response) - 1
                        
                        # Filtrar eco solo si es la primera o última línea Y es exactamente igual (case-insensitive)
                        is_echo = line_stripped.lower() == command.lower()
                        if is_echo and (is_first_line or is_last_line):
                            logger.info(f"[Terminal]  Filtrando eco en línea {idx}: '{line_stripped}'")
                            continue
                        
                        # Para calibración, ser más permisivo - agregar casi todo
                        if is_calibrate_cmd:
                            logger.info(f"[Terminal] [CALIBRATE] Agregando línea {idx}: '{line_stripped}'")
                            cleaned_lines.append(line_stripped)
                        else:
                            # Para otros comandos, filtrado normal
                            logger.info(f"[Terminal] Agregando línea {idx}: '{line_stripped}'")
                            cleaned_lines.append(line_stripped)
                    
                    logger.info(f"[Terminal]  Líneas procesadas: {len(cleaned_lines)} (de {len(response)} originales)")
                    
                    # FILTRADO ESPECIAL: Para comando 'z', mostrar solo la última línea de medición
                    if cmd_lower_check == 'z' and len(cleaned_lines) > 0:
                        # Buscar la última línea que parece una medición (empieza con número)
                        measurement_lines = [line for line in cleaned_lines if line and line[0].isdigit()]
                        if measurement_lines:
                            logger.info(f"[Terminal]  Comando 'z': Filtrando {len(measurement_lines)} mediciones, mostrando solo la última")
                            # Mantener la última medición y cualquier mensaje/advertencia
                            last_measurement = measurement_lines[-1]
                            warnings = [line for line in cleaned_lines if not (line and line[0].isdigit())]
                            cleaned_lines = [last_measurement] + warnings
                    
                    # FILTRADO ESPECIAL: Para comando 'display', no debería haber mediciones
                    if cmd_lower_check.startswith('display') and len(cleaned_lines) > 0:
                        # Filtrar líneas que parecen mediciones (empiezan con número)
                        non_measurement_lines = [line for line in cleaned_lines if not (line and line[0].isdigit())]
                        if len(non_measurement_lines) < len(cleaned_lines):
                            logger.warning(f"[Terminal]  Comando 'display': Filtrando {len(cleaned_lines) - len(non_measurement_lines)} líneas de medición no deseadas")
                            cleaned_lines = non_measurement_lines if non_measurement_lines else cleaned_lines[:1]
                    
                    if cleaned_lines:
                        response_children = []
                        for line in cleaned_lines:
                            # Mantener líneas vacías como separadores visuales
                            if not line:
                                response_children.append(html.Div(style={'height': '0.5em'}))
                                continue
                            
                            line_lower = line.lower()
                            
                            # Determinar clase CSS basada en contenido
                            if any(err in line_lower for err in ['error', 'fail', 'invalid', 'unknown']):
                                css_class = "terminal-response-line terminal-response-error"
                                prefix = html.Span("", className="terminal-error-icon")
                            elif any(ok in line_lower for ok in ['ok', 'success', 'done', 'ready', 'pass']):
                                css_class = "terminal-response-line terminal-response-success"
                                prefix = html.Span("", className="terminal-success-icon")
                            elif any(warn in line_lower for warn in ['warning', 'warn', 'caution']):
                                css_class = "terminal-response-line terminal-response-warning"
                                prefix = html.Span("", className="terminal-warning-icon")
                            # Detectar líneas de calibración (empiezan con números o contienen "ch0" "ch1")
                            elif cmd_lower_check.startswith('calibrate') and (line[0].isdigit() or 'ch0' in line_lower or 'ch1' in line_lower or 'gain' in line_lower):
                                css_class = "terminal-response-line text-info"
                                prefix = html.Span("  ", className="terminal-indent")
                            else:
                                css_class = "terminal-response-line"
                                prefix = html.Span("  ", className="terminal-indent")
                            
                            response_children.append(
                                html.Div([prefix, html.Span(line, className=css_class)], className="terminal-line")
                            )
                        current_output.append(html.Div(response_children))
                    else:
                        # No hay líneas después del filtrado - mostrar info de debug
                        logger.warning(f"[Terminal] Sin líneas después de filtrar - respuesta original tenía {len(response)} líneas")
                        
                        # Para comandos de calibración, mostrar las líneas sin filtrar directamente
                        if cmd_lower_check.startswith('calibrate'):
                            logger.info(f"[Terminal]  Comando de calibración - mostrando respuesta sin filtrar")
                            current_output.append(
                                html.Div([
                                    html.Span("", className="text-warning"),
                                    html.Span("Respuesta sin formato (debug):", className="text-warning fst-italic")
                                ], className="terminal-line")
                            )
                            
                            response_children = []
                            for idx, line in enumerate(response):
                                line_stripped = line.strip()
                                if line_stripped:
                                    # Mostrar todas las líneas sin filtrar para calibración
                                    response_children.append(
                                        html.Div([
                                            html.Span(f"[{idx}] ", className="text-muted small"),
                                            html.Span(line_stripped, className="terminal-response-line")
                                        ], className="terminal-line")
                                    )
                            
                            if response_children:
                                current_output.append(html.Div(response_children))
                            else:
                                current_output.append(
                                    html.Div([
                                        html.Span("  ", className="terminal-indent"),
                                        html.Span("(todas las líneas están vacías)", className="terminal-empty-response text-muted")
                                    ], className="terminal-line")
                                )
                        else:
                            # Para otros comandos, mostrar mensaje estándar
                            current_output.append(
                                html.Div([
                                    html.Span("  ", className="terminal-indent"),
                                    html.Span("(sin salida del comando)", className="terminal-empty-response text-muted")
                                ], className="terminal-line")
                            )
                        
                        # Mostrar detalles de debug expandibles con las líneas originales
                        raw_lines_preview = []
                        for idx, line in enumerate(response[:10]):
                            raw_lines_preview.append(
                                html.Div([
                                    html.Span(f"    [{idx}] ", className="text-muted small"),
                                    html.Code(repr(line), className="text-warning small")
                                ], className="terminal-line")
                            )
                        
                        if len(response) > 10:
                            raw_lines_preview.append(
                                html.Div([
                                    html.Span(f"    ... y {len(response)-10} líneas más", className="text-muted small fst-italic")
                                ], className="terminal-line")
                            )
                        
                        current_output.append(
                            html.Details([
                                html.Summary([
                                    html.Span(" ", className="text-warning"),
                                    html.Span(f"Debug: Ver {len(response)} líneas originales", className="text-muted small")
                                ], style={'cursor': 'pointer', 'userSelect': 'none'}),
                                html.Div(raw_lines_preview, className="ms-3 mt-2")
                            ], className="terminal-debug-details")
                        )
                else:
                    # Respuesta None o vacía desde el dispositivo
                    logger.warning(f"[Terminal] Dispositivo retornó respuesta vacía o None para comando: '{command}'")
                    if cmd_lower_check == 'calibrate list':
                        current_output.append(
                            html.Div([
                                html.Span("  ", className="terminal-indent"),
                                html.Span(
                                    "No hay calibraciones almacenadas en el dispositivo.",
                                    className="terminal-response-line text-muted"
                                )
                            ], className="terminal-line")
                        )
                        current_output.append(html.Div(className="terminal-separator"))
                        if len(current_output) > 500:
                            current_output = current_output[-500:]
                        return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state

                    current_output.append(
                        html.Div([
                            html.Span("  ", className="terminal-indent"),
                            html.Span("(sin respuesta del dispositivo)", className="terminal-empty-response text-muted")
                        ], className="terminal-line")
                    )
                    if 'calibrate rt' in cmd_lower_check:
                        current_output.append(
                            html.Div([
                                html.Span("", className="text-warning"),
                                html.Span(
                                    "LOAD tarda con average/tdelay altos o frecuencia baja. "
                                    "Ejecute antes calibrate open y calibrate short. "
                                    "Espere hasta 2 minutos.",
                                    className="text-muted fst-italic"
                                )
                            ], className="terminal-line")
                        )
                    current_output.append(
                        html.Div([
                            html.Span("", className="text-info"),
                            html.Span("Verifique que el comando sea correcto. Use ", className="text-muted"),
                            html.Code("help", className="terminal-code"),
                            html.Span(" para ver comandos disponibles.", className="text-muted")
                        ], className="terminal-line")
                    )
                
                # Agregar separador
                current_output.append(html.Div(className="terminal-separator"))
                
                # Limitar output
                if len(current_output) > 500:
                    current_output = current_output[-500:]
                
                return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
                    
            except Exception as e:
                error_msg = str(e)
                # Mensaje más amigable si es error de conexión
                if "not connected" in error_msg.lower() or "no conectado" in error_msg.lower():
                    error_msg = "Dispositivo desconectado. Reconecte desde el Dashboard."
                elif "ocupado" in error_msg.lower():
                    busy_parts = []
                    if device_state.is_streaming_in_progress():
                        busy_parts.append("streaming CLI activo")
                    if device_state.is_sweep_in_progress():
                        busy_parts.append("barrido en curso")
                    hint = (
                        " Detenga el barrido/streaming o espere a que termine el wizard de calibración."
                        if busy_parts
                        else " Espere unos segundos y reintente; otro hilo está usando el puerto serie."
                    )
                    error_msg = f"{error_msg}.{hint}"
                current_output.append(
                    html.Div([
                        html.Span("", className="terminal-error-icon"),
                        html.Span(f"Error: {error_msg}", className="terminal-error-text")
                    ], className="terminal-line terminal-error-line")
                )
                
                # Agregar separador
                current_output.append(html.Div(className="terminal-separator"))
                
                # Limitar output  
                if len(current_output) > 500:
                    current_output = current_output[-500:]
                
                return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state
        
        # ===== MODO SIMULACIÓN: Respuestas simuladas =====
        cmd_lower = command.lower()
        
        if cmd_lower == 'help':
            response_lines = [
                "════════════════════════════════════════════════════",
                "ADMX2001B CLI · HELP",
                "Referencia rápida alineada a DOCUMENTACION_OFICIAL",
                "════════════════════════════════════════════════════",
                "",
                "USO:",
                "  help                      Lista de comandos",
                "  help <comando>            Ayuda detallada",
                "",
                "MEDICIÓN:",
                "  z                         Ejecutar medición/sweep",
                "  frequency <valor_kHz>     Ej: 100 => 100 kHz, 0 => modo DC",
                "  magnitude <V>             0.01 a 2 V",
                "  offset <V>                -5 V a +5 V",
                "  average <1-256>           Promediado de muestras",
                "  count <n>                 Cantidad de puntos del sweep",
                "  mdelay <ms>               Retardo previo a medición",
                "  tdelay <ms>               Retardo post-trigger",
                "",
                "DISPLAY:",
                "  display <0-18>            Modo de salida",
                "  display 6                 R/X (default)",
                "  display 7                 |Z|/deg",
                "  display 15                G/B",
                "",
                "GANANCIA / RANGO:",
                "  setgain                   Ver configuración actual",
                "  setgain auto              Activar auto-ranging",
                "  setgain ch0 <0-3>         Ganancia de voltaje",
                "  setgain ch1 <0-3>         Ganancia de corriente",
                "",
                "BARRIDOS:",
                "  sweep_type frequency <inicio> <fin>",
                "  sweep_scale <log|linear>",
                "",
                "CALIBRACIÓN:",
                "  calibrate open",
                "  calibrate short",
                "  calibrate rt <R> xt <X>",
                "  calibrate commit <pass> [ts]",
                "  calibrate list",
                "",
                "SISTEMA:",
                "  *idn | status | reset | version | debug on|off|info",
                "",
                "TIP: usa 'help <comando>' para ver sintaxis exacta del firmware.",
                "Modo SIMULACIÓN: conecta hardware desde Dashboard para ejecutar."
            ]
        elif cmd_lower == 'z':
            response_lines = [
                "0,1.000021e+03,8.220137e-01",
                "[SIMULADO] Z = 1.000kΩ + 0.822jΩ"
            ]
        elif cmd_lower == '*idn':
            response_lines = [
                "ADMX2001B,FW=1.3.2,HW=Rev.A (SIMULADO)",
            ]
        elif cmd_lower == 'status':
            response_lines = [
                "Sistema: Listo (modo simulación)",
                "Conexión: No conectado a hardware",
                "Para conectar: vaya al Dashboard principal"
            ]
        elif cmd_lower.startswith('frequency'):
            parts = command.split()
            freq_val = parts[1] if len(parts) > 1 else '1000'
            response_lines = [f"frequency = {freq_val}.0000Hz"]
        elif cmd_lower.startswith('setgain'):
            response_lines = ["setgain: configuración actualizada (simulado)"]
        elif cmd_lower.startswith('display'):
            response_lines = ["display: modo actualizado (simulado)"]
        elif cmd_lower.startswith('average'):
            response_lines = [f"average = {command.split()[1] if len(command.split()) > 1 else '1'}"]
        elif cmd_lower.startswith('calibrate'):
            # Detectar subcomandos específicos de calibración
            parts = command.split()
            if len(parts) > 1:
                subcmd = parts[1].lower()
                if subcmd == 'list':
                    response_lines = [
                        "═══════════════════════════════════════",
                        "CALIBRACIONES (Modo Simulación)",
                        "═══════════════════════════════════════",
                        "No hay calibraciones disponibles en modo simulación.",
                        "",
                        "Conecte el dispositivo para:",
                        "  • Ver calibraciones guardadas",
                        "  • Ejecutar wizard de calibración",
                        "  • Gestionar calibraciones existentes"
                    ]
                elif subcmd in ['open', 'short', 'load']:
                    response_lines = [
                        f"calibrate {subcmd}: requiere hardware conectado",
                        "",
                        "Use el Wizard de Calibración en la interfaz:",
                        "   Dashboard > Calibración > Iniciar Wizard"
                    ]
                else:
                    response_lines = [
                        "calibrate: use el Dashboard para calibración completa",
                        "Wizard disponible en: Calibración > Iniciar Wizard",
                        "",
                        "Comandos de calibración disponibles:",
                        "  • calibrate list - Listar calibraciones",
                        "  • calibrate open - Medición open",
                        "  • calibrate short - Medición short",
                        "  • calibrate load - Medición con carga conocida"
                    ]
            else:
                response_lines = [
                    "calibrate: use el Dashboard para calibración completa",
                    "Wizard disponible en: Calibración > Iniciar Wizard"
                ]
        else:
            response_lines = [
                f"Comando: {command}",
                "",
                "Nota: Conecte el dispositivo en el Dashboard",
                "para obtener respuestas reales del hardware."
            ]
        
        # Renderizar respuesta simulada
        response_children = []
        is_help_cmd = (cmd_lower == 'help' or cmd_lower.startswith('help '))
        for line in response_lines:
            if is_help_cmd:
                # Cabecera separadora (═══)
                if line.startswith('═') or line.startswith('─'):
                    response_children.append(
                        html.Div(
                            html.Span(line, style={'color': 'var(--t-accent)', 'fontWeight': '600', 'letterSpacing': '0'}),
                            className="terminal-line"
                        )
                    )
                # Título de sección (mayúsculas, sin indentación)
                elif line and not line.startswith(' ') and line[0].isupper() and ':' in line:
                    response_children.append(
                        html.Div(
                            html.Span(line, style={'color': 'var(--t-text-secondary)', 'fontWeight': '700', 'marginTop': '4px', 'display': 'block'}),
                            className="terminal-line"
                        )
                    )
                # Línea vacía
                elif line == '':
                    response_children.append(html.Div(style={'height': '4px'}, className="terminal-line"))
                # Línea de comando (indentada con dos espacios)
                elif line.startswith('  '):
                    # Separar comando de descripción por espacios múltiples
                    import re as _re
                    m = _re.match(r'^(  \S[^\s]*)(\s{2,})(.*)', line)
                    if m:
                        response_children.append(
                            html.Div([
                                html.Span(m.group(1), style={'color': 'var(--t-text-primary)', 'fontFamily': 'inherit'}),
                                html.Span(m.group(3), style={'color': 'var(--t-text-muted)', 'marginLeft': '1ch'}),
                            ], className="terminal-line", style={'paddingLeft': '1rem'})
                        )
                    else:
                        response_children.append(
                            html.Div(
                                html.Span(line, style={'color': 'var(--t-text-primary)'}),
                                className="terminal-line", style={'paddingLeft': '1rem'}
                            )
                        )
                # Línea de tip/nota
                else:
                    response_children.append(
                        html.Div(
                            html.Span(line, style={'color': 'var(--t-text-muted)', 'fontStyle': 'italic'}),
                            className="terminal-line"
                        )
                    )
            else:
                response_children.append(
                    html.Div([
                        html.Span("  ", className="terminal-indent"),
                        html.Span(line, className="terminal-response-line")
                    ], className="terminal-line")
                )
        current_output.append(html.Div(response_children))
        
        # Línea separadora
        current_output.append(html.Div(className="terminal-separator"))
        
        # Limitar output
        if len(current_output) > 500:
            current_output = current_output[-500:]
        
        return current_output, "", history_store, {'active': False, 'command': ''}, True, password_state



# =============================================================================
# CALLBACKS GLOBALES DE INTERNACIONALIZACIÓN (i18n)
# =============================================================================

def register_global_i18n_callbacks(app):
    """
    Registra los callbacks de internacionalización.

    Flujo:
      1. El usuario hace clic en un botón del language_picker → actualiza 'lang-store'.
      2. El callback server-side 'serve_translations' convierte el código de idioma
         en el diccionario completo y lo guarda en 'lang-translations-store'.
      3. El clientside_callback 'apply_i18n' invoca window.ZORIA_I18N.apply()
         con el dict, que actualiza todos los [data-i18n] en el DOM.
    """
    from dash import Input, Output, ALL, ctx
    from dash.exceptions import PreventUpdate
    from zoria.lib.i18n import get_all_for_lang, LANGUAGES, DEFAULT_LANG

    # ── 1. Botones de idioma → actualizar lang-store ────────────────────────────
    @app.callback(
        Output('lang-store', 'data'),
        Input({'type': 'lang-btn', 'index': ALL}, 'n_clicks'),
        prevent_initial_call=True,
    )
    def update_lang_store(n_clicks_list):
        if not ctx.triggered or not ctx.triggered_id:
            raise PreventUpdate
        triggered = ctx.triggered_id
        if isinstance(triggered, dict) and triggered.get('type') == 'lang-btn':
            lang = triggered['index']
            if lang in LANGUAGES:
                return lang
        raise PreventUpdate

    # ── 2. lang-store → construir dict de traducciones (server-side) ────────────
    # El idioma se incluye como '_lang' dentro del propio dict para que el clientside
    # callback nunca tenga un lang desincronizado de sus traducciones.
    @app.callback(
        Output('lang-translations-store', 'data'),
        Input('lang-store', 'data'),
    )
    def serve_translations(lang):
        lang = lang or DEFAULT_LANG
        result = get_all_for_lang(lang)
        result['_lang'] = lang   # paquete atómico: traducciones + su idioma juntos
        return result

    # ── 3. Translations store → aplicar en el DOM (clientside) ─────────────────
    # Inline (no ClientsideFunction): dash_renderer reinicializa window.dash_clientside
    # después de i18n_client.js y borraría window.dash_clientside.zoria.*.
    app.clientside_callback(
        """
        function(payload) {
            if (!payload || !payload['_lang']) {
                return window.dash_clientside.no_update;
            }
            try {
                if (window.ZORIA_I18N && typeof window.ZORIA_I18N.apply === 'function') {
                    window.ZORIA_I18N.apply(payload['_lang'], payload);
                }
            } catch (e) {
                console.error('[i18n] applyI18n failed:', e);
            }
            return window.dash_clientside.no_update;
        }
        """,
        Output('lang-apply-done', 'data'),
        Input('lang-translations-store', 'data'),
        prevent_initial_call=True,
    )

    # ── 4. Theme store → aplicar data-theme en <html> (clientside) ─────────────
    app.clientside_callback(
        """
        function(theme) {
            var newTheme = (theme === 'light') ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', newTheme);
            return newTheme;
        }
        """,
        Output('theme-dom-sync', 'data'),
        Input('theme-store', 'data'),
        prevent_initial_call=False,
    )


def _resolve_registered_page_layout(path_id: str = ""):
    """Resuelve layout y título de una página registrada en Dash Pages."""
    from dash._pages import _path_to_page

    page, path_variables = _path_to_page(path_id.strip("/") or "")
    if page == {}:
        return html.H1("404 - Page not found"), DEFAULT_CONFIG["title"]

    layout = page.get("layout", "")
    title = page.get("title", DEFAULT_CONFIG["title"])
    if callable(layout):
        layout = layout(**(path_variables or {}))
    if callable(title):
        title = title(**(path_variables or {}))
    return layout, title


def register_spa_bootstrap_callback(app):
    """
    Carga la página SPA según la URL actual al arrancar.

    Con prevent_initial_callbacks=True el router interno de Dash Pages no
    ejecuta la carga inicial. Este bootstrap (allow_duplicate) rellena
    _pages_content una vez; la navegación posterior la gestiona Pages.
    """
    from dash import Input, Output
    from dash.exceptions import PreventUpdate

    app.clientside_callback(
        """
        function(n) {
            if (n === undefined || n === null) {
                return window.dash_clientside.no_update;
            }
            return {
                pathname: window.location.pathname || '/',
                search: window.location.search || ''
            };
        }
        """,
        Output('spa-bootstrap-route', 'data'),
        Input('spa-bootstrap-interval', 'n_intervals'),
        prevent_initial_call=True,
    )

    @app.callback(
        Output('_pages_content', 'children', allow_duplicate=True),
        Output('_pages_store', 'data', allow_duplicate=True),
        Input('spa-bootstrap-route', 'data'),
        prevent_initial_call=False,
    )
    def bootstrap_spa_page(route):
        if not route:
            raise PreventUpdate

        # Una página recién cargada no tiene el terminal abierto: si quedó abierto
        # al recargar, liberar el equipo (salvo que haya un comando suyo en curso).
        from zoria.lib.device_state import device_state
        if not str(device_state._operation_lock_owner or '').startswith('terminal'):
            device_state.release_exclusive_session('terminal')

        from dash._pages import _parse_query_string

        path_id = (route.get('pathname') or '/').strip('/') or ''
        query_parameters = _parse_query_string(route.get('search') or '')
        layout, title = _resolve_registered_page_layout(path_id)
        return layout, {'title': title}


def set_global_device(device, is_connected=False):
    """
    Establece el dispositivo global para el terminal CLI.
    Llamado desde dashboard_page cuando se conecta/desconecta.
    """
    from zoria.lib.device_state import device_state
    device_state.set_device(device, is_connected)


def get_secret_key() -> str:
    """
    Obtiene la SECRET_KEY para Flask.
    
    Prioridad:
    1. Variable de entorno SECRET_KEY
    2. Variable de entorno FLASK_SECRET_KEY
    3. Clave aleatoria generada en cada arranque
    
    Returns:
        String con la secret key.
    """
    secret = os.environ.get("SECRET_KEY") or os.environ.get("FLASK_SECRET_KEY")

    if not secret:
        # Nunca una clave fija en el código: el repositorio es público.
        # Una aleatoria por arranque basta, la app no guarda sesiones firmadas.
        secret = secrets.token_hex(32)

    return secret


def get_app_config() -> dict:
    """
    Obtiene la configuración de la aplicación desde variables de entorno.
    
    Returns:
        Diccionario con la configuración completa.
    """
    return {
        "title": os.environ.get("APP_TITLE", DEFAULT_CONFIG["title"]),
        "port": int(os.environ.get("PORT", DEFAULT_CONFIG["port"])),
        "host": os.environ.get("ZORIA_HOST", DEFAULT_CONFIG["host"]),
        "debug": os.environ.get("ZORIA_DEBUG", "false").lower() == "true",
        "use_reloader": os.environ.get("USE_RELOADER", "false").lower() == "true",
        "secret_key": get_secret_key(),
    }


# =============================================================================
# CREACIÓN DE LA APLICACIÓN
# =============================================================================
def create_app() -> DashSPA:
    """
    Crea y configura la aplicación DashSPA.
    
    Esta función inicializa la aplicación Dash con todas las configuraciones
    necesarias, registra las páginas y configura el servidor Flask subyacente.
    
    Returns:
        Instancia configurada de DashSPA.
    
    Raises:
        RuntimeError: Si hay un error crítico en la creación de la app.
    """
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(" Inicializando ZORIA Dashboard...")
        
        # Crear instancia de DashSPA
        # IMPORTANTE: el name debe ser "zoria" (el paquete), no __name__
        # ("zoria.app"). Dash infiere el nombre de los módulos de pages a
        # partir del name de la app: con "zoria" registra zoria.pages.*, que
        # coincide con los imports explícitos; con "zoria.app" registraría
        # pages.* y las páginas se duplicarían (error 500 por rutas repetidas).
        app = DashSPA(
            "zoria",
            prevent_initial_callbacks=True,
            suppress_callback_exceptions=True,
            external_scripts=EXTERNAL_SCRIPTS,
            external_stylesheets=EXTERNAL_STYLESHEETS,
            url_base_pathname="/",
            assets_folder=DEFAULT_CONFIG["assets_folder"],
            title=DEFAULT_CONFIG["title"],
            update_title=None,
            on_error=_zoria_on_callback_error,
        )
        _configure_dash_index(app)
        config = get_app_config()
        app.enable_dev_tools(
            debug=config["debug"],
            dev_tools_ui=False,
            # Evita @errorhandler(Exception) de Dash → HTML del debugger Werkzeug en el overlay
            dev_tools_prune_errors=False,
        )
        
        # Configurar favicon
        app._favicon = DEFAULT_CONFIG["favicon"]
        
        # Obtener configuración
        config = get_app_config()
        
        # Configurar servidor Flask
        app.server.config["SECRET_KEY"] = config["secret_key"]
        _configure_flask_safety(app)

        # Dash dev tools (props_check, etc.) — sin debugger HTML de Werkzeug
        if config["debug"]:
            logger.info(" Modo DEBUG Dash activado (Werkzeug debugger desactivado)")
        
        logger.info(" Registrando páginas...")
        
        # Importar y registrar páginas
        # Nota: Los imports se hacen aquí para evitar problemas de circular import
        try:
            from zoria.pages.dashboard.dashboard_page import register_dashboard_page
            from zoria.pages.simulator.simulator_page import register_simulator_page
            from zoria.pages.calibration.calibration_page import register_calibration_page
            from zoria.pages.about.about_page import register_about_page
            from zoria.pages.config.config_page import register_config_page
            from zoria.pages.documentation.documentation_page import register_documentation_page
            from zoria.pages.common.terminal_component import global_terminal_component
            from dash import html
            
            register_dashboard_page(app)
            logger.info("  Dashboard registrado")
            
            register_simulator_page(app)
            logger.info("  Simulator registrado")
            
            register_calibration_page(app)
            logger.info("  Calibration registrado")
            
            register_about_page(app)
            logger.info("  About registrado")
            
            register_config_page(app)
            logger.info("  Config registrado")

            register_documentation_page(app)
            logger.info("  Documentación registrada")
            
            # Registrar callbacks globales de conexión
            register_global_connection_callbacks(app)
            logger.info("  Conexión sidebar global registrada")
            
            # Registrar callbacks globales del terminal
            register_global_terminal_callbacks(app)
            logger.info("  Terminal global registrado")

            # Registrar callbacks globales de i18n (multilenguaje)
            register_global_i18n_callbacks(app)
            logger.info("  i18n multilenguaje registrado")

            register_spa_bootstrap_callback(app)
            logger.info("  Bootstrap SPA por URL registrado")
            
        except ImportError as e:
            logger.error(f"Error registrando páginas: {e}")
            raise RuntimeError(f"No se pudieron registrar las páginas: {e}") from e
        
        # Establecer layout principal con terminal global
        # El terminal se inyecta en el layout para estar disponible en todas las páginas
        # NOTA: page_container de DashSPA ya incluye SPA_ALERT y SPA_NOTIFY internamente
        original_layout = page_container
        app.layout = html.Div([
            # Stores globales
            dcc.Store(id='auto-connect-on-start', data=False),  # Trigger para auto-conexión al iniciar
            dcc.Store(id='connection-error-trigger', data=False),  # Store para activar alerta de error de conexión
            dcc.Store(id='connection-success-trigger', data=False),  # Store para activar notificación de conexión exitosa
            # i18n stores
            dcc.Store(id='lang-store', storage_type='local', data='es'),          # Idioma activo (persiste en localStorage)
            dcc.Store(id='lang-translations-store', storage_type='memory', data={}),  # Dict de traducciones listo para el cliente
            dcc.Store(id='lang-apply-done', data=0),  # Output dummy del clientside i18n callback
            # Theme store (global – usado por dashboard, config y simulador)
            dcc.Store(id='theme-store', storage_type='local', data='dark'),
            dcc.Store(id='theme-dom-sync', data='dark'),  # Output del callback que sincroniza data-theme al <html>
            # Config preferences (persisten en localStorage)
            dcc.Store(id='autoconn-store', storage_type='local', data=True),
            # Medidas de barrido (persisten en localStorage entre recargas y páginas)
            dcc.Store(id='sweep-data-store', storage_type='local', data=None),
            dcc.Store(id='phase-negative-store', storage_type='local', data=False),
            # Intervals globales
            dcc.Store(id='spa-bootstrap-route'),
            dcc.Interval(id='spa-bootstrap-interval', interval=50, max_intervals=1, n_intervals=0),
            dcc.Interval(id='ports-interval', interval=2000, n_intervals=0),  # Detección de puertos
            dcc.Interval(id='connection-monitor-interval', interval=5000, n_intervals=0, disabled=True),  # Monitor activo de conexión (cada 5s)
            # Terminal global
            global_terminal_component(),
            original_layout
        ])
        
        logger.info("Aplicación inicializada correctamente")
        return app
        
    except Exception as e:
        logger.error(f"Error crítico al crear la aplicación: {e}")
        raise RuntimeError(f"Error al inicializar la aplicación: {e}") from e


# =============================================================================
# PUNTO DE ENTRADA
# =============================================================================
def main():
    """
    Punto de entrada principal de la aplicación.
    
    Configura logging, crea la aplicación y la ejecuta.
    """
    # Configurar logging primero
    logger = setup_logging()
    
    try:
        # Reusar la instancia global ya creada al importar el módulo.
        # No llamar create_app() de nuevo: registraría callbacks duplicados
        # lo que provoca KeyError en SPA_NOTIFY (callback_map del 2.º app vacío).
        global app
        if app is None:
            app = create_app()
        
        # Obtener configuración
        config = get_app_config()
        
        logger.info(f" Iniciando servidor en http://{config['host']}:{config['port']}")
        logger.info(f"⏹  Para detener presione Ctrl+C")
        
        if config["use_reloader"]:
            # Solo desarrollo: servidor de Flask con recarga automática
            app.run(host=config["host"], port=config["port"],
                    debug=False, use_reloader=True)
        else:
            # Un único proceso: el puerto serie no se puede compartir.
            # Varios hilos: conectar o barrer no debe congelar la interfaz.
            from waitress import serve
            print(f"ZORIA en http://{config['host']}:{config['port']}  (Ctrl+C para detener)", flush=True)
            serve(app.server, host=config["host"], port=config["port"],
                  threads=16, ident="ZORIA")
        
    except KeyboardInterrupt:
        logger.info("\n Servidor detenido por el usuario")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Error fatal: {e}")
        sys.exit(1)


# =============================================================================
# INSTANCIA GLOBAL (para compatibilidad con server.py y despliegues)
# =============================================================================
# Configurar logging básico para imports
logger = setup_logging()

# Crear instancia global
try:
    app = create_app()
except Exception as e:
    logger.error(f"No se pudo crear la aplicación global: {e}")
    app = None  # type: ignore

# =============================================================================
# EJECUCIÓN DIRECTA
# =============================================================================
if __name__ == "__main__":
    main()
