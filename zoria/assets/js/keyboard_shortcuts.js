/**
 * Keyboard Shortcuts Handler
 * 
 * Maneja atajos de teclado globales para la aplicación ZORIA.
 * Incluye Alt+T para abrir/cerrar terminal y otros atajos futuros.
 * 
 * @author Mario Ricardo Montero
 * @license MIT
 */

(function() {
    'use strict';
    
    // Bandera para evitar múltiples inicializaciones
    let initialized = false;
    
    /**
     * Toggle del terminal CLI
     */
    function toggleTerminal() {
        const terminal = document.getElementById('command-modal');
        const floatingBtn = document.getElementById('floating-terminal-btn');
        const sidebarBtn = document.getElementById('sidebar-terminal-btn');
        
        if (!terminal) {
            console.warn('[KeyboardShortcuts] Terminal modal no encontrado');
            return;
        }
        
        const isVisible = terminal.style.display === 'flex';
        
        if (isVisible) {
            // Cerrar con su botón: así el servidor también libera el equipo
            document.getElementById('terminal-close-btn').click();
            console.debug('[KeyboardShortcuts] Terminal cerrado con Alt+T');
        } else {
            // Abrir terminal - simular clic en el botón flotante para activar callbacks de Dash
            if (floatingBtn) {
                floatingBtn.click();
                console.debug('[KeyboardShortcuts] Terminal abierto con Alt+T (vía floating button)');
            } else if (sidebarBtn) {
                sidebarBtn.click();
                console.debug('[KeyboardShortcuts] Terminal abierto con Alt+T (vía sidebar button)');
            } else {
                // Fallback: abrir directamente
                terminal.style.display = 'flex';
                console.debug('[KeyboardShortcuts] Terminal abierto con Alt+T (directo)');
                
                // Enfocar input si existe
                setTimeout(() => {
                    const input = document.getElementById('command-input');
                    if (input) {
                        input.focus();
                    }
                }, 100);
            }
        }
    }
    
    /**
     * Manejador principal de eventos de teclado
     */
    function handleKeydown(event) {
        // Alt+T: Toggle Terminal
        if (event.altKey && (event.key === 't' || event.key === 'T')) {
            // Prevenir comportamientos por defecto
            event.preventDefault();
            event.stopPropagation();
            
            toggleTerminal();
            return false;
        }
        
        // Aquí se pueden agregar más atajos en el futuro
        // Ejemplo: Ctrl+K para búsqueda, Ctrl+B para sidebar, etc.
    }
    
    // Ventanas que cierra Esc y su botón de cierre. El asistente de calibración
    // queda fuera a propósito: una pulsación accidental perdería la secuencia.
    const ESC_WINDOWS = {
        'chart-modal': 'modal-close-btn',
        'connect-modal': 'connect-modal-close',
        'csv-modal': 'csv-modal-x-btn',
        'command-modal': 'terminal-close-btn'
    };

    /**
     * Esc: cierra la ventana visible que esté más al frente
     */
    function handleEscape(event) {
        if (event.key !== 'Escape' || event.defaultPrevented) return;
        const open = Object.keys(ESC_WINDOWS)
            .map(id => document.getElementById(id))
            .filter(el => el && getComputedStyle(el).display !== 'none')
            .sort((a, b) => (parseInt(getComputedStyle(b).zIndex) || 0) - (parseInt(getComputedStyle(a).zIndex) || 0));
        if (open.length === 0) return;
        const button = document.getElementById(ESC_WINDOWS[open[0].id]);
        if (button) {
            event.preventDefault();
            button.click();
        }
    }

    /**
     * Función de inicialización
     */
    function init() {
        if (initialized) {
            console.debug('[KeyboardShortcuts] Ya inicializado - skipping');
            return;
        }
        
        console.debug('[KeyboardShortcuts] Inicializando atajos de teclado...');
        
        // Registrar event listener global
        document.addEventListener('keydown', handleKeydown, true);
        document.addEventListener('keydown', handleEscape);
        
        initialized = true;
        console.debug('[KeyboardShortcuts]  Atajos de teclado inicializados');
        console.debug('[KeyboardShortcuts] Disponibles:');
        console.debug('  - Alt+T: Abrir/Cerrar Terminal CLI');
    }
    
    /**
     * Función de limpieza (por si se necesita desregistrar)
     */
    function cleanup() {
        if (!initialized) {
            return;
        }
        
        document.removeEventListener('keydown', handleKeydown, true);
        document.removeEventListener('keydown', handleEscape);
        initialized = false;
        console.debug('[KeyboardShortcuts]  Atajos de teclado desregistrados');
    }
    
    // Exportar a window para acceso global
    window.KeyboardShortcuts = {
        init: init,
        cleanup: cleanup,
        toggleTerminal: toggleTerminal
    };
    
    // Auto-inicializar cuando el DOM esté listo
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        // DOM ya está listo
        init();
    }
    
    // Reinicializar en cada carga (útil para Dash SPA con navegación)
    window.addEventListener('load', () => {
        if (!initialized) {
            setTimeout(init, 500);
        }
    });
    
})();
