"""
lib/i18n.py  –  ZORIA Internationalization (i18n)
Sistema de traducciones para ES, EN, PT, ZH, RU, DE.

Uso:
    from zoria.lib.i18n import t, LANGUAGES, DEFAULT_LANG
    label = t('nav.dashboard', lang)
"""

from typing import Dict

from flask import g, has_app_context

DEFAULT_LANG = 'es'

# ── Metadatos de los idiomas disponibles ──────────────────────────────────────
LANGUAGES: Dict[str, dict] = {
    'es': {'label': 'Español',    'flag': '🇪🇸', 'dir': 'ltr'},
    'en': {'label': 'English',    'flag': '🇬🇧', 'dir': 'ltr'},
    'pt': {'label': 'Português',  'flag': '🇧🇷', 'dir': 'ltr'},
    'zh': {'label': '中文',        'flag': '🇨🇳', 'dir': 'ltr'},
    'ru': {'label': 'Русский',    'flag': '🇷🇺', 'dir': 'ltr'},
    'de': {'label': 'Deutsch',    'flag': '🇩🇪', 'dir': 'ltr'},
}

# ── Diccionario principal de traducciones ─────────────────────────────────────
TRANSLATIONS: Dict[str, Dict[str, str]] = {

    # ── Navegación sidebar ──────────────────────────────────────────────────────
    'nav.dashboard':     {'es': 'Dashboard',      'en': 'Dashboard',     'pt': 'Painel',          'zh': '仪表盘',     'ru': 'Панель',        'de': 'Dashboard'},
    'nav.calibration':   {'es': 'Calibración',    'en': 'Calibration',   'pt': 'Calibração',      'zh': '校准',       'ru': 'Калибровка',    'de': 'Kalibrierung'},
    'nav.simulator':     {'es': 'Simulador RLC',  'en': 'RLC Simulator', 'pt': 'Simulador RLC',   'zh': 'RLC模拟器',  'ru': 'Симулятор RLC', 'de': 'RLC-Simulator'},
    'nav.documentation': {'es': 'Documentación',  'en': 'Documentation', 'pt': 'Documentação',    'zh': '文档',       'ru': 'Документация',  'de': 'Dokumentation'},
    'nav.about':         {'es': 'Acerca de',      'en': 'About',         'pt': 'Sobre',            'zh': '关于',       'ru': 'О нас',         'de': 'Über uns'},
    'nav.config':        {'es': 'Configuración',  'en': 'Settings',      'pt': 'Configuração',    'zh': '设置',       'ru': 'Настройки',    'de': 'Einstellungen'},
    'nav.terminal':      {'es': 'Terminal CLI',   'en': 'CLI Terminal',  'pt': 'Terminal CLI',    'zh': '命令终端',   'ru': 'Терминал',      'de': 'CLI-Terminal'},

    # ── Panel de conexión sidebar ────────────────────────────────────────────────
    'conn.section_label':  {'es': 'DISPOSITIVO',      'en': 'DEVICE',        'pt': 'DISPOSITIVO',    'zh': '设备',       'ru': 'УСТРОЙСТВО',    'de': 'GERÄT'},
    'conn.disconnected':   {'es': 'Desconectado',     'en': 'Disconnected',  'pt': 'Desconectado',   'zh': '未连接',     'ru': 'Отключено',     'de': 'Getrennt'},
    'conn.connected':      {'es': 'Conectado',        'en': 'Connected',     'pt': 'Conectado',      'zh': '已连接',     'ru': 'Подключено',    'de': 'Verbunden'},
    'conn.searching':      {'es': 'Buscando...',      'en': 'Searching...',  'pt': 'Buscando...',    'zh': '搜索中...',  'ru': 'Поиск...',      'de': 'Suche...'},
    'conn.quick_connect':  {'es': 'Conexión Rápida',  'en': 'Quick Connect', 'pt': 'Conexão Rápida', 'zh': '快速连接',   'ru': 'Быстрое подкл.','de': 'Schnellverbindung'},
    'conn.quick_connect_short': {'es': 'Conectar',   'en': 'Connect',       'pt': 'Conectar',       'zh': '连接',       'ru': 'Подкл.',        'de': 'Verbinden'},
    'conn.configure':      {'es': 'Configurar',       'en': 'Configure',     'pt': 'Configurar',     'zh': '配置',       'ru': 'Настройка',     'de': 'Konfigurieren'},
    'conn.configure_short':{'es': 'Config.',           'en': 'Config.',       'pt': 'Config.',        'zh': '配置',       'ru': 'Нстр.',         'de': 'Konfig.'},
    'conn.disconnect':     {'es': 'Desconectar',      'en': 'Disconnect',    'pt': 'Desconectar',    'zh': '断开连接',   'ru': 'Отключить',     'de': 'Trennen'},
    'conn.disconnect_short':{'es': 'Apagar',           'en': 'Off',           'pt': 'Desligar',       'zh': '关闭',       'ru': 'Откл.',         'de': 'Trennen'},
    'conn.no_ports':       {'es': 'Sin puertos USB',  'en': 'No USB ports',  'pt': 'Sem portas USB', 'zh': '无USB端口',  'ru': 'Нет USB-портов','de': 'Keine USB-Anschlüsse'},
    'conn.not_detected':   {'es': 'No detectado',     'en': 'Not detected',  'pt': 'Não detectado',  'zh': '未检测到',   'ru': 'Не обнаружен', 'de': 'Nicht erkannt'},
    'conn.error':          {'es': 'Error',             'en': 'Error',         'pt': 'Erro',            'zh': '错误',       'ru': 'Ошибка',        'de': 'Fehler'},
    'conn.no_response':    {'es': 'Sin respuesta',    'en': 'No response',   'pt': 'Sem resposta',   'zh': '无响应',     'ru': 'Нет ответа',    'de': 'Keine Antwort'},
    'conn.busy':           {'es': 'Ocupado',          'en': 'Busy',          'pt': 'Ocupado',        'zh': '忙碌',       'ru': 'Занято',        'de': 'Belegt'},
    'conn.port_closed':    {'es': 'Puerto cerrado',   'en': 'Port closed',   'pt': 'Porta fechada',  'zh': '端口已关闭',  'ru': 'Порт закрыт',   'de': 'Port geschlossen'},

    # ── Selector de idioma ───────────────────────────────────────────────────────
    'lang.label':          {'es': 'Idioma',            'en': 'Language',      'pt': 'Idioma',          'zh': '语言',       'ru': 'Язык',          'de': 'Sprache'},

    # ── Terminal CLI ─────────────────────────────────────────────────────────────
    'terminal.title':      {'es': 'Terminal CLI',      'en': 'CLI Terminal',  'pt': 'Terminal CLI',    'zh': '命令终端',   'ru': 'Терминал CLI',  'de': 'CLI-Terminal'},
    'terminal.placeholder':{'es': 'Escribe un comando y pulsa Enter...',
                            'en': 'Type a command and press Enter...',
                            'pt': 'Digite um comando e pressione Enter...',
                            'zh': '输入命令并按Enter键...',
                            'ru': 'Введите команду и нажмите Enter...',
                            'de': 'Befehl eingeben und Enter drücken...'},
    'terminal.status_conn':{'es': 'conectado',         'en': 'connected',     'pt': 'conectado',       'zh': '已连接',     'ru': 'подключено',    'de': 'verbunden'},
    'terminal.status_disc':{'es': 'desconectado',      'en': 'disconnected',  'pt': 'desconectado',    'zh': '未连接',     'ru': 'отключено',     'de': 'getrennt'},
    'terminal.clear':      {'es': 'Limpiar',           'en': 'Clear',         'pt': 'Limpar',          'zh': '清除',       'ru': 'Очистить',      'de': 'Löschen'},
    'terminal.send':       {'es': 'Enviar',            'en': 'Send',          'pt': 'Enviar',          'zh': '发送',       'ru': 'Отправить',     'de': 'Senden'},
    'terminal.no_response':{'es': '(sin respuesta del dispositivo)',
                            'en': '(no device response)',
                            'pt': '(sem resposta do dispositivo)',
                            'zh': '(设备无响应)',
                            'ru': '(нет ответа устройства)',
                            'de': '(keine Geräteantwort)'},
    'terminal.stop_active':{'es': 'Deteniendo streaming activo...',
                            'en': 'Stopping active streaming...',
                            'pt': 'Parando streaming ativo...',
                            'zh': '停止流传输中...',
                            'ru': 'Остановка потока...',
                            'de': 'Aktives Streaming stoppen...'},

    # ── Dashboard ────────────────────────────────────────────────────────────────
    'dash.title':          {'es': 'ZORIA Dashboard',   'en': 'ZORIA Dashboard','pt': 'ZORIA Painel',   'zh': 'ZORIA仪表盘', 'ru': 'ZORIA Панель', 'de': 'ZORIA Dashboard'},
    'dash.measurement':    {'es': 'Medición',           'en': 'Measurement',   'pt': 'Medição',         'zh': '测量',       'ru': 'Измерение',     'de': 'Messung'},
    'dash.sweep':          {'es': 'Barrido de Frecuencia','en': 'Frequency Sweep','pt': 'Varredura de Frequência','zh': '频率扫描','ru': 'Частотная развёртка','de': 'Frequenz-Sweep'},
    'dash.start_sweep':    {'es': 'Iniciar Barrido',   'en': 'Start Sweep',   'pt': 'Iniciar Varredura','zh': '开始扫描',  'ru': 'Начать развёртку','de': 'Sweep starten'},
    'dash.stop_sweep':     {'es': 'Detener Barrido',   'en': 'Stop Sweep',    'pt': 'Parar Varredura', 'zh': '停止扫描',  'ru': 'Остановить',    'de': 'Sweep stoppen'},
    'dash.start_measure':  {'es': 'Iniciar Medición',  'en': 'Start Measuring','pt': 'Iniciar Medição', 'zh': '开始测量',  'ru': 'Начать измерение','de': 'Messung starten'},
    'dash.stop_measure':   {'es': 'Detener Medición',  'en': 'Stop Measuring', 'pt': 'Parar Medição',  'zh': '停止测量',  'ru': 'Остановить',    'de': 'Messung stoppen'},
    'dash.bode':           {'es': 'Diagrama de Bode',  'en': 'Bode Plot',     'pt': 'Diagrama de Bode','zh': '波特图',     'ru': 'Диаграмма Боде','de': 'Bode-Diagramm'},
    'dash.nyquist':        {'es': 'Diagrama de Nyquist','en': 'Nyquist Plot', 'pt': 'Diagrama de Nyquist','zh': '奈奎斯特图','ru': 'График Найквиста','de': 'Nyquist-Diagramm'},
    'dash.frequency':      {'es': 'Frecuencia',        'en': 'Frequency',     'pt': 'Frequência',      'zh': '频率',       'ru': 'Частота',       'de': 'Frequenz'},
    'dash.magnitude':      {'es': 'Magnitud',          'en': 'Magnitude',     'pt': 'Magnitude',       'zh': '幅度',       'ru': 'Амплитуда',     'de': 'Betrag'},
    'dash.phase':          {'es': 'Fase',              'en': 'Phase',         'pt': 'Fase',            'zh': '相位',       'ru': 'Фаза',          'de': 'Phase'},
    'dash.impedance':      {'es': 'Impedancia',        'en': 'Impedance',     'pt': 'Impedância',      'zh': '阻抗',       'ru': 'Импеданс',      'de': 'Impedanz'},
    'dash.resistance':     {'es': 'Resistencia',       'en': 'Resistance',    'pt': 'Resistência',     'zh': '电阻',       'ru': 'Сопротивление', 'de': 'Widerstand'},
    'dash.reactance':      {'es': 'Reactancia',        'en': 'Reactance',     'pt': 'Reatância',       'zh': '电抗',       'ru': 'Реактанс',      'de': 'Reaktanz'},
    'dash.export':         {'es': 'Exportar CSV',      'en': 'Export CSV',    'pt': 'Exportar CSV',    'zh': '导出CSV',    'ru': 'Экспорт CSV',   'de': 'CSV exportieren'},
    'dash.import':         {'es': 'Importar CSV',      'en': 'Import CSV',    'pt': 'Importar CSV',    'zh': '导入CSV',    'ru': 'Импорт CSV',    'de': 'CSV importieren'},
    'dash.config':         {'es': 'Configuración',     'en': 'Configuration', 'pt': 'Configuração',    'zh': '配置',       'ru': 'Настройки',     'de': 'Konfiguration'},
    'dash.gain':           {'es': 'Ganancia',          'en': 'Gain',          'pt': 'Ganho',           'zh': '增益',       'ru': 'Усиление',      'de': 'Verstärkung'},
    'dash.gain_ch0':       {'es': 'Ganancia CH0 (V)',  'en': 'Gain CH0 (V)',  'pt': 'Ganho CH0 (V)',   'zh': '增益 CH0 (V)', 'ru': 'Усиление CH0 (V)', 'de': 'Verstärkung CH0 (V)'},
    'dash.gain_ch1':       {'es': 'Ganancia CH1 (I)',  'en': 'Gain CH1 (I)',  'pt': 'Ganho CH1 (I)',   'zh': '增益 CH1 (I)', 'ru': 'Усиление CH1 (I)', 'de': 'Verstärkung CH1 (I)'},
    'dash.gain_ch0_hint':  {'es': 'Voltaje, 0-3, fijo', 'en': 'Voltage, 0-3, fixed', 'pt': 'Tensão, 0-3, fixo', 'zh': '电压，0-3，固定', 'ru': 'Напряжение, 0-3, фикс.', 'de': 'Spannung, 0-3, fest'},
    'dash.gain_ch1_hint':  {'es': 'Corriente, 0-3, fijo', 'en': 'Current, 0-3, fixed', 'pt': 'Corrente, 0-3, fixo', 'zh': '电流，0-3，固定', 'ru': 'Ток, 0-3, фикс.', 'de': 'Strom, 0-3, fest'},
    'dash.gain_fixed_note': {'es': 'La ganancia no cambia durante el barrido.', 'en': 'Gain does not change during the sweep.', 'pt': 'O ganho não muda durante a varredura.', 'zh': '扫描期间增益不变。', 'ru': 'Усиление не меняется во время развёртки.', 'de': 'Verstärkung ändert sich während des Sweeps nicht.'},
    'dash.average':        {'es': 'Promedio',          'en': 'Average',       'pt': 'Média',           'zh': '平均',       'ru': 'Среднее',       'de': 'Mittelwert'},
    'dash.points':         {'es': 'Puntos',            'en': 'Points',        'pt': 'Pontos',          'zh': '点数',       'ru': 'Точки',         'de': 'Punkte'},
    'dash.running_sweep':  {'es': 'Ejecutando barrido de frecuencia...',
                            'en': 'Running frequency sweep...',
                            'pt': 'Executando varredura de frequência...',
                            'zh': '正在执行频率扫描...',
                            'ru': 'Выполняется частотная развёртка...',
                            'de': 'Frequenz-Sweep läuft...'},
    'dash.no_device':      {'es': 'Sin dispositivo conectado',
                            'en': 'No device connected',
                            'pt': 'Sem dispositivo conectado',
                            'zh': '未连接设备',
                            'ru': 'Устройство не подключено',
                            'de': 'Kein Gerät verbunden'},
    'dash.connect_modal_title': {'es': 'Conexión ADMX2001',
                                  'en': 'ADMX2001 Connection',
                                  'pt': 'Conexão ADMX2001',
                                  'zh': 'ADMX2001连接',
                                  'ru': 'Подключение ADMX2001',
                                  'de': 'ADMX2001-Verbindung'},
    # ── Dashboard sweep panel ────────────────────────────────────────────────────
    'dash.sweep_config':   {'es': 'Configuración de Barrido', 'en': 'Sweep Configuration', 'pt': 'Configuração de Varredura', 'zh': '扫频配置',    'ru': 'Конфигурация развёртки',  'de': 'Sweep-Konfiguration'},
    'dash.freq_start':     {'es': 'Frec. Inicial (Hz)',       'en': 'Start Freq. (Hz)',     'pt': 'Freq. Inicial (Hz)',       'zh': '起始频率 (Hz)', 'ru': 'Нач. частота (Гц)',       'de': 'Startfreq. (Hz)'},
    'dash.freq_end':       {'es': 'Frec. Final (Hz)',         'en': 'End Freq. (Hz)',       'pt': 'Freq. Final (Hz)',         'zh': '终止频率 (Hz)', 'ru': 'Кон. частота (Гц)',       'de': 'Endfreq. (Hz)'},
    'dash.scale':          {'es': 'Escala',                   'en': 'Scale',                'pt': 'Escala',                   'zh': '刻度',          'ru': 'Шкала',                   'de': 'Skala'},
    'dash.mode':           {'es': 'Modo',                     'en': 'Mode',                 'pt': 'Modo',                     'zh': '模式',          'ru': 'Режим',                   'de': 'Modus'},
    'dash.magnitude_v':    {'es': 'Magnitud (V)',             'en': 'Magnitude (V)',        'pt': 'Magnitude (V)',            'zh': '幅度 (V)',      'ru': 'Амплитуда (В)',           'de': 'Betrag (V)'},
    'dash.mdelay':         {'es': 'M.Delay (ms)',             'en': 'M.Delay (ms)',         'pt': 'M.Delay (ms)',             'zh': 'M延迟 (ms)',    'ru': 'Задержка M (мс)',         'de': 'M.Delay (ms)'},
    'dash.tdelay':         {'es': 'T.Delay (ms)',             'en': 'T.Delay (ms)',         'pt': 'T.Delay (ms)',             'zh': 'T延迟 (ms)',    'ru': 'Задержка T (мс)',         'de': 'T.Delay (ms)'},
    'dash.options':        {'es': 'Opciones',                 'en': 'Options',              'pt': 'Opções',                   'zh': '选项',          'ru': 'Параметры',               'de': 'Optionen'},
    'dash.phase_neg':      {'es': ' Fase negativa',           'en': ' Negative phase',      'pt': ' Fase negativa',           'zh': ' 反相',         'ru': ' Инверсия фазы',          'de': ' Negative Phase'},
    'dash.actions':        {'es': 'Acciones',                 'en': 'Actions',              'pt': 'Ações',                    'zh': '操作',          'ru': 'Действия',                'de': 'Aktionen'},
    'dash.bode_title':     {'es': 'Diagrama de Bode',         'en': 'Bode Plot',             'pt': 'Diagrama de Bode',         'zh': '波特图',        'ru': 'Диаграмма Боде',          'de': 'Bode-Diagramm'},
    'dash.nyquist_title':  {'es': 'Diagrama de Nyquist',      'en': 'Nyquist Plot',          'pt': 'Diagrama de Nyquist',      'zh': '奈奎斯特图',    'ru': 'График Найквиста',        'de': 'Nyquist-Diagramm'},
    'dash.maximize_bode':  {'es': 'Maximizar gráfico de Bode',  'en': 'Maximize Bode chart',   'pt': 'Maximizar gráfico de Bode',  'zh': '最大化波特图',  'ru': 'Развернуть Боде',    'de': 'Bode vergrößern'},
    'dash.maximize_nyq':   {'es': 'Maximizar gráfico de Nyquist','en': 'Maximize Nyquist chart','pt': 'Maximizar gráfico de Nyquist','zh': '最大化奈奎斯特图','ru': 'Развернуть Найквист','de': 'Nyquist vergrößern'},

    # ── Calibración ──────────────────────────────────────────────────────────────
    'cal.title':           {'es': 'Calibración',       'en': 'Calibration',   'pt': 'Calibração',      'zh': '校准',       'ru': 'Калибровка',    'de': 'Kalibrierung'},
    'cal.wizard_title':    {'es': 'Wizard de Calibración','en': 'Calibration Wizard','pt': 'Assistente de Calibração','zh': '校准向导','ru': 'Мастер калибровки','de': 'Kalibrierungs-Assistent'},
    'cal.open':            {'es': 'Circuito Abierto',  'en': 'Open Circuit',  'pt': 'Circuito Aberto', 'zh': '开路',       'ru': 'Разомкнутая цепь','de': 'Leerlauf'},
    'cal.short':           {'es': 'Cortocircuito',     'en': 'Short Circuit', 'pt': 'Curto-circuito',  'zh': '短路',       'ru': 'Короткое замыкание','de': 'Kurzschluss'},
    'cal.load':            {'es': 'Carga de Referencia','en': 'Reference Load','pt': 'Carga de Referência','zh': '参考负载','ru': 'Эталонная нагрузка','de': 'Referenzlast'},
    'cal.commit':          {'es': 'Guardar Calibración','en': 'Save Calibration','pt': 'Salvar Calibração','zh': '保存校准','ru': 'Сохранить калибровку','de': 'Kalibrierung speichern'},
    'cal.start_wizard':    {'es': 'Iniciar Wizard',    'en': 'Start Wizard',  'pt': 'Iniciar Assistente','zh': '开始向导', 'ru': 'Запустить мастер','de': 'Assistent starten'},
    'cal.step':            {'es': 'Paso',              'en': 'Step',          'pt': 'Passo',           'zh': '步骤',       'ru': 'Шаг',           'de': 'Schritt'},
    'cal.next':            {'es': 'Siguiente',         'en': 'Next',          'pt': 'Próximo',         'zh': '下一步',     'ru': 'Далее',         'de': 'Weiter'},
    'cal.prev':            {'es': 'Anterior',          'en': 'Previous',      'pt': 'Anterior',        'zh': '上一步',     'ru': 'Назад',         'de': 'Zurück'},
    'cal.execute':         {'es': 'Ejecutar',          'en': 'Execute',       'pt': 'Executar',        'zh': '执行',       'ru': 'Выполнить',     'de': 'Ausführen'},
    'cal.cancel':          {'es': 'Cancelar',          'en': 'Cancel',        'pt': 'Cancelar',        'zh': '取消',       'ru': 'Отмена',        'de': 'Abbrechen'},
    'cal.success':         {'es': 'Calibración guardada con éxito',
                            'en': 'Calibration saved successfully',
                            'pt': 'Calibração salva com sucesso',
                            'zh': '校准保存成功',
                            'ru': 'Калибровка сохранена',
                            'de': 'Kalibrierung erfolgreich gespeichert'},
    'cal.r_load_label':    {'es': 'Resistencia de calibración (Ω)',
                            'en': 'Calibration resistance (Ω)',
                            'pt': 'Resistência de calibração (Ω)',
                            'zh': '校准电阻 (Ω)',
                            'ru': 'Сопротивление калибровки (Ω)',
                            'de': 'Kalibrierungswiderstand (Ω)'},
    'cal.freq_label':      {'es': 'Frecuencia (Hz)',   'en': 'Frequency (Hz)', 'pt': 'Frequência (Hz)', 'zh': '频率 (Hz)',  'ru': 'Частота (Гц)',  'de': 'Frequenz (Hz)'},
    'cal.auto_gain':       {'es': 'Ganancia automática','en': 'Auto gain',     'pt': 'Ganho automático','zh': '自动增益',   'ru': 'Авто усиление', 'de': 'Automatische Verstärkung'},
    'cal.list_title':      {'es': 'Calibraciones Guardadas','en': 'Saved Calibrations','pt': 'Calibrações Salvas','zh': '已保存的校准','ru': 'Сохранённые калибровки','de': 'Gespeicherte Kalibrierungen'},
    'cal.no_cals':         {'es': 'No hay calibraciones guardadas',
                            'en': 'No saved calibrations',
                            'pt': 'Nenhuma calibração salva',
                            'zh': '没有已保存的校准',
                            'ru': 'Нет сохранённых калибровок',
                            'de': 'Keine gespeicherten Kalibrierungen'},

    # ── Documentación ────────────────────────────────────────────────────────────
    'doc.title':           {'es': 'Documentación',     'en': 'Documentation', 'pt': 'Documentação',    'zh': '文档',       'ru': 'Документация',  'de': 'Dokumentation'},
    'doc.tab_intro':       {'es': 'Introducción',   'en': 'Introduction','pt': 'Introdução',   'zh': '简介',    'ru': 'Введение',   'de': 'Einführung'},
    'doc.tab_hardware':    {'es': 'Hardware',        'en': 'Hardware',    'pt': 'Hardware',     'zh': '硬件',    'ru': 'Оборудование','de': 'Hardware'},
    'doc.tab_sw':          {'es': 'Software',        'en': 'Software',    'pt': 'Software',     'zh': '软件',    'ru': 'Программы',  'de': 'Software'},
    'doc.tab_calibration': {'es': 'Calibración',    'en': 'Calibration', 'pt': 'Calibração',  'zh': '校准',   'ru': 'Калибровка', 'de': 'Kalibrierung'},
    'doc.tab_math':        {'es': 'Matemática',      'en': 'Mathematics', 'pt': 'Matemática',   'zh': '数学',    'ru': 'Математика', 'de': 'Mathematik'},
    'doc.tab_api':         {'es': 'API',             'en': 'API',         'pt': 'API',          'zh': '接口',    'ru': 'API',        'de': 'API'},
    'doc.tab_faq':         {'es': 'FAQ',             'en': 'FAQ',         'pt': 'FAQ',          'zh': '常见问题', 'ru': 'FAQ',        'de': 'FAQ'},

    # ── Simulador ────────────────────────────────────────────────────────────────
    'sim.title':           {'es': 'Simulador RLC',     'en': 'RLC Simulator', 'pt': 'Simulador RLC',   'zh': 'RLC模拟器',  'ru': 'Симулятор RLC', 'de': 'RLC-Simulator'},
    'sim.run':             {'es': 'Ejecutar Simulación','en': 'Run Simulation','pt': 'Executar Simulação','zh': '运行模拟', 'ru': 'Запустить',     'de': 'Simulation starten'},
    'sim.reset':           {'es': 'Resetear',          'en': 'Reset',         'pt': 'Redefinir',       'zh': '重置',       'ru': 'Сброс',         'de': 'Zurücksetzen'},
    'sim.capacitance':     {'es': 'Capacitancia',      'en': 'Capacitance',   'pt': 'Capacitância',    'zh': '电容',       'ru': 'Ёмкость',       'de': 'Kapazität'},
    'sim.inductance':      {'es': 'Inductancia',       'en': 'Inductance',    'pt': 'Indutância',      'zh': '电感',       'ru': 'Индуктивность', 'de': 'Induktivität'},

    # ── Configuración (config page) ───────────────────────────────────────────────
    'config.page_title':       {'es': 'ZORIA Configuración',    'en': 'ZORIA Settings',       'pt': 'ZORIA Configurações',   'zh': 'ZORIA 设置',       'ru': 'ZORIA Настройки',     'de': 'ZORIA Einstellungen'},
    'config.page_subtitle':    {'es': 'Gestiona la conexión, el dispositivo y las preferencias de la aplicación.',
                                'en': 'Manage the connection, device and application preferences.',
                                'pt': 'Gerencie a conexão, o dispositivo e as preferências do aplicativo.',
                                'zh': '管理连接、设备和应用程序首选项。',
                                'ru': 'Управляйте подключением, устройством и настройками приложения.',
                                'de': 'Verbindung, Gerät und Anwendungseinstellungen verwalten.'},
    'config.sec_conn':         {'es': 'Conexión al Dispositivo','en': 'Device Connection','pt': 'Conexão ao Dispositivo','zh': '设备连接','ru': 'Подключение к устройству','de': 'Geräteverbindung'},
    'config.sec_conn_sub':     {'es': 'Configura y gestiona la conexión serial con el ADMX2001',
                                'en': 'Configure and manage the serial connection with the ADMX2001',
                                'pt': 'Configure e gerencie a conexão serial com o ADMX2001',
                                'zh': '配置和管理与ADMX2001的串口连接',
                                'ru': 'Настройте и управляйте последовательным подключением к ADMX2001',
                                'de': 'Serielle Verbindung mit dem ADMX2001 konfigurieren und verwalten'},
    'config.sec_device':       {'es': 'Ajustes del Dispositivo','en': 'Device Settings','pt': 'Configurações do Dispositivo','zh': '设备设置','ru': 'Параметры устройства','de': 'Geräteeinstellungen'},
    'config.sec_device_sub':   {'es': 'Parámetros de temporización y medición del ADMX2001',
                                'en': 'ADMX2001 timing and measurement parameters',
                                'pt': 'Parâmetros de temporização e medição do ADMX2001',
                                'zh': 'ADMX2001的定时和测量参数',
                                'ru': 'Параметры синхронизации и измерения ADMX2001',
                                'de': 'ADMX2001 Timing- und Messparameter'},
    'config.sec_lang':         {'es': 'Idioma',           'en': 'Language',       'pt': 'Idioma',          'zh': '语言',       'ru': 'Язык',          'de': 'Sprache'},
    'config.sec_lang_sub':     {'es': 'Selecciona el idioma de la interfaz',
                                'en': 'Select the interface language',
                                'pt': 'Selecione o idioma da interface',
                                'zh': '选择界面语言',
                                'ru': 'Выберите язык интерфейса',
                                'de': 'Sprache der Benutzeroberfläche auswählen'},
    'config.sec_prefs':        {'es': 'Preferencias',     'en': 'Preferences',    'pt': 'Preferências',    'zh': '偏好设置',   'ru': 'Предпочтения',  'de': 'Einstellungen'},
    'config.sec_prefs_sub':    {'es': 'Personaliza la apariencia y el comportamiento de la aplicación',
                                'en': 'Customize the appearance and behavior of the application',
                                'pt': 'Personalize a aparência e o comportamento do aplicativo',
                                'zh': '自定义应用程序的外观和行为',
                                'ru': 'Настройте внешний вид и поведение приложения',
                                'de': 'Aussehen und Verhalten der Anwendung anpassen'},
    'config.port':             {'es': 'Puerto serie',     'en': 'Serial port',    'pt': 'Porta serial',    'zh': '串口',       'ru': 'COM-порт',      'de': 'Serieller Anschluss'},
    'config.baudrate':         {'es': 'Velocidad (baud)', 'en': 'Baud rate',      'pt': 'Taxa de transmissão','zh': '波特率',  'ru': 'Скорость (бод)','de': 'Baudrate'},
    'config.refresh_ports':    {'es': 'Actualizar puertos','en': 'Refresh ports', 'pt': 'Atualizar portas', 'zh': '刷新端口',   'ru': 'Обновить порты','de': 'Anschlüsse aktualisieren'},
    'config.quick_connect':    {'es': 'Conexión rápida',  'en': 'Quick connect',  'pt': 'Conexão rápida',  'zh': '快速连接',   'ru': 'Быстрое подключение','de': 'Schnellverbindung'},
    'config.connect':          {'es': 'Conectar',         'en': 'Connect',        'pt': 'Conectar',        'zh': '连接',       'ru': 'Подключить',    'de': 'Verbinden'},
    'config.mdelay':           {'es': 'Retardo de medición (ms)','en': 'Measurement delay (ms)','pt': 'Atraso de medição (ms)','zh': '测量延迟 (ms)','ru': 'Задержка измерения (мс)','de': 'Messverzögerung (ms)'},
    'config.tdelay':           {'es': 'Retardo de disparo (ms)','en': 'Trigger delay (ms)','pt': 'Atraso de disparo (ms)','zh': '触发延迟 (ms)','ru': 'Задержка триггера (мс)','de': 'Triggerverzögerung (ms)'},
    'config.gain':             {'es': 'Ganancia',         'en': 'Gain',           'pt': 'Ganho',           'zh': '增益',       'ru': 'Усиление',      'de': 'Verstärkung'},
    'config.apply_settings':   {'es': 'Aplicar ajustes',  'en': 'Apply settings', 'pt': 'Aplicar configurações','zh': '应用设置','ru': 'Применить настройки','de': 'Einstellungen anwenden'},
    'config.chart_theme':      {'es': 'Tema de la aplicación', 'en': 'App theme', 'pt': 'Tema do aplicativo', 'zh': '应用主题', 'ru': 'Тема приложения', 'de': 'App-Design'},
    'config.theme_dark':       {'es': 'Oscuro',           'en': 'Dark',           'pt': 'Escuro',          'zh': '深色',       'ru': 'Тёмная',        'de': 'Dunkel'},
    'config.theme_light':      {'es': 'Claro',            'en': 'Light',          'pt': 'Claro',           'zh': '浅色',       'ru': 'Светлая',       'de': 'Hell'},
    'config.autoconn':         {'es': 'Auto-conexión al iniciar','en': 'Auto-connect on startup','pt': 'Conexão automática ao iniciar','zh': '启动时自动连接','ru': 'Автоподключение при запуске','de': 'Autoverbindung beim Start'},
    'config.autoconn_on':      {'es': 'Habilitada',       'en': 'Enabled',        'pt': 'Habilitado',      'zh': '已启用',     'ru': 'Включено',      'de': 'Aktiviert'},
    'config.autoconn_off':     {'es': 'Deshabilitada',    'en': 'Disabled',       'pt': 'Desabilitado',    'zh': '已禁用',     'ru': 'Отключено',     'de': 'Deaktiviert'},
    'config.status_ready':     {'es': 'Listo',            'en': 'Ready',          'pt': 'Pronto',          'zh': '就绪',       'ru': 'Готово',        'de': 'Bereit'},
    'config.no_device':        {'es': 'Dispositivo no conectado','en': 'Device not connected','pt': 'Dispositivo não conectado','zh': '设备未连接','ru': 'Устройство не подключено','de': 'Gerät nicht verbunden'},
    'config.mdelay_hint':      {'es': '−1 = automático',  'en': '−1 = automatic', 'pt': '−1 = automático', 'zh': '−1 = 自动',  'ru': '−1 = автоматически','de': '−1 = automatisch'},
    'config.save_btn':         {'es': 'Guardar configuración', 'en': 'Save settings',    'pt': 'Salvar configurações', 'zh': '保存设置',   'ru': 'Сохранить настройки', 'de': 'Einstellungen speichern'},
    'config.save_ok':          {'es': 'Configuración guardada correctamente', 'en': 'Settings saved successfully', 'pt': 'Configurações salvas com sucesso', 'zh': '设置已成功保存', 'ru': 'Настройки успешно сохранены', 'de': 'Einstellungen erfolgreich gespeichert'},
    'config.save_hint':        {'es': 'Selecciona un idioma y pulsa Guardar para aplicar en toda la aplicación.', 'en': 'Select a language and click Save to apply across the entire app.', 'pt': 'Selecione um idioma e clique em Salvar para aplicar em todo o app.', 'zh': '选择语言后点击保存以应用至整个应用。', 'ru': 'Выберите язык и нажмите Сохранить для применения во всём приложении.', 'de': 'Wähle eine Sprache und klicke auf Speichern, um sie auf die gesamte App anzuwenden.'},
    'config.unsaved_hint':     {'es': '● Cambios sin guardar', 'en': '● Unsaved changes', 'pt': '● Alterações não salvas', 'zh': '● 未保存的更改', 'ru': '● Несохранённые изменения', 'de': '● Ungespeicherte Änderungen'},

    # ── About ────────────────────────────────────────────────────────────────────
    'about.title':         {'es': 'Acerca de ZORIA',   'en': 'About ZORIA',   'pt': 'Sobre o ZORIA',   'zh': '关于ZORIA',  'ru': 'О ZORIA',       'de': 'Über ZORIA'},
    'about.version':       {'es': 'Versión',           'en': 'Version',       'pt': 'Versão',          'zh': '版本',       'ru': 'Версия',        'de': 'Version'},
    'about.license':       {'es': 'Licencia',          'en': 'License',       'pt': 'Licença',         'zh': '许可证',     'ru': 'Лицензия',      'de': 'Lizenz'},
    'about.authors':       {'es': 'Autores',           'en': 'Authors',       'pt': 'Autores',         'zh': '作者',       'ru': 'Авторы',        'de': 'Autoren'},

    # ── Footer ───────────────────────────────────────────────────────────────────
    'footer.navigation':   {'es': 'Navegación',        'en': 'Navigation',    'pt': 'Navegação',       'zh': '导航',       'ru': 'Навигация',     'de': 'Navigation'},
    'footer.resources':    {'es': 'Recursos',          'en': 'Resources',     'pt': 'Recursos',        'zh': '资源',       'ru': 'Ресурсы',       'de': 'Ressourcen'},
    'footer.shortcuts':    {'es': 'Atajos',            'en': 'Shortcuts',     'pt': 'Atalhos',         'zh': '快捷键',     'ru': 'Горячие клавиши','de': 'Tastenkürzel'},
    'footer.close':        {'es': 'Cerrar',            'en': 'Close',         'pt': 'Fechar',          'zh': '关闭',       'ru': 'Закрыть',       'de': 'Schließen'},
    'footer.clear':        {'es': 'Limpiar',           'en': 'Clear',         'pt': 'Limpar',          'zh': '清除',       'ru': 'Очистить',      'de': 'Löschen'},
    'footer.terminal':     {'es': 'Terminal',          'en': 'Terminal',      'pt': 'Terminal',        'zh': '终端',       'ru': 'Терминал',      'de': 'Terminal'},
    'footer.description':  {'es': 'Sistema de análisis de impedancia para el evaluador EVAL-ADMX2001. Precisión profesional para ciencia e ingeniería.',
                            'en': 'Impedance analysis system for the EVAL-ADMX2001 evaluator. Professional precision for science and engineering.',
                            'pt': 'Sistema de análise de impedância para o avaliador EVAL-ADMX2001. Precisão profissional para ciência e engenharia.',
                            'zh': 'EVAL-ADMX2001评估器阻抗分析系统。面向科学与工程的专业级精度。',
                            'ru': 'Система анализа импеданса для оценочного набора EVAL-ADMX2001. Профессиональная точность для науки и инженерии.',
                            'de': 'Impedanzanalysesystem für das EVAL-ADMX2001-Evaluierungsgerät. Professionelle Präzision für Wissenschaft und Ingenieurwesen.'},
    'footer.nav_simulator':{'es': 'Simulador RLC',    'en': 'RLC Simulator', 'pt': 'Simulador RLC',   'zh': 'RLC模拟器',  'ru': 'RLC-симулятор', 'de': 'RLC-Simulator'},
    'footer.nav_calib':    {'es': 'Calibración',      'en': 'Calibration',   'pt': 'Calibração',      'zh': '校准',       'ru': 'Калибровка',    'de': 'Kalibrierung'},
    'footer.nav_docs':     {'es': 'Documentación',    'en': 'Documentation', 'pt': 'Documentação',    'zh': '文档',       'ru': 'Документация',  'de': 'Dokumentation'},

    # ── UI genérica legacy (fallback literal) ──────────────────────────────────
    'ui.minimize':         {'es': 'Minimizar',        'en': 'Minimize',      'pt': 'Minimizar',       'zh': '最小化',     'ru': 'Свернуть',      'de': 'Minimieren'},
    'ui.maximize':         {'es': 'Maximizar',        'en': 'Maximize',      'pt': 'Maximizar',       'zh': '最大化',     'ru': 'Развернуть',    'de': 'Maximieren'},
    'ui.max_restore':      {'es': 'Maximizar/Restaurar','en': 'Maximize/Restore','pt': 'Maximizar/Restaurar','zh': '最大化/还原','ru': 'Развернуть/Восстановить','de': 'Maximieren/Wiederherstellen'},
    'ui.close_esc':        {'es': 'Cerrar (Esc)',     'en': 'Close (Esc)',   'pt': 'Fechar (Esc)',    'zh': '关闭 (Esc)', 'ru': 'Закрыть (Esc)', 'de': 'Schließen (Esc)'},
    'ui.change_theme':     {'es': 'Cambiar tema',     'en': 'Change theme',  'pt': 'Alterar tema',    'zh': '切换主题',   'ru': 'Сменить тему',  'de': 'Thema ändern'},
    'ui.change_chart_theme': {'es': 'Cambiar tema de gráficos','en': 'Change chart theme','pt': 'Alterar tema dos gráficos','zh': '切换图表主题','ru': 'Сменить тему графиков','de': 'Diagrammthema ändern'},
    'ui.quick_connect':    {'es': 'Conexión Rápida',  'en': 'Quick Connect', 'pt': 'Conexão Rápida',  'zh': '快速连接',   'ru': 'Быстрое подключение','de': 'Schnellverbindung'},
    'ui.disconnect':       {'es': 'Desconectar',      'en': 'Disconnect',    'pt': 'Desconectar',     'zh': '断开连接',   'ru': 'Отключить',     'de': 'Trennen'},
    'ui.open_terminal':    {'es': 'Abrir Terminal CLI (Alt+T)','en': 'Open CLI Terminal (Alt+T)','pt': 'Abrir Terminal CLI (Alt+T)','zh': '打开CLI终端 (Alt+T)','ru': 'Открыть CLI-терминал (Alt+T)','de': 'CLI-Terminal öffnen (Alt+T)'},
    'ui.open_menu':        {'es': 'Abrir menú de navegación','en': 'Open navigation menu','pt': 'Abrir menu de navegação','zh': '打开导航菜单','ru': 'Открыть меню навигации','de': 'Navigationsmenü öffnen'},
    'ui.close_menu':       {'es': 'Cerrar menú (clickear afuera también cierra)','en': 'Close menu (clicking outside also closes)','pt': 'Fechar menu (clicar fora também fecha)','zh': '关闭菜单（点击外部也可关闭）','ru': 'Закрыть меню (клик вне меню тоже закрывает)','de': 'Menü schließen (Klick außerhalb schließt auch)'},
    'ui.go_dashboard':     {'es': 'Ir a Dashboard',   'en': 'Go to Dashboard','pt': 'Ir para Dashboard','zh': '前往仪表盘', 'ru': 'Перейти в панель','de': 'Zum Dashboard'},
    'ui.back_dashboard':   {'es': 'Volver al dashboard principal','en': 'Back to main dashboard','pt': 'Voltar ao dashboard principal','zh': '返回主仪表盘','ru': 'Назад к главной панели','de': 'Zurück zum Haupt-Dashboard'},
    'ui.brand_title':      {'es': 'ZORIA - Analizador de Impedancia ADMX2001','en': 'ZORIA - ADMX2001 Impedance Analyzer','pt': 'ZORIA - Analisador de Impedância ADMX2001','zh': 'ZORIA - ADMX2001阻抗分析仪','ru': 'ZORIA — анализатор импеданса ADMX2001','de': 'ZORIA - ADMX2001 Impedanzanalysator'},
    'ui.lang_picker':      {'es': 'Language / Idioma','en': 'Language',      'pt': 'Idioma',          'zh': '语言',       'ru': 'Язык',          'de': 'Sprache'},
    'ui.select_port':      {'es': 'Seleccionar puerto...','en': 'Select port...','pt': 'Selecionar porta...','zh': '选择端口...','ru': 'Выберите порт...','de': 'Port auswählen...'},
    'ui.manual_port':      {'es': 'Puerto Manual',    'en': 'Manual Port',   'pt': 'Porta Manual',    'zh': '手动端口',   'ru': 'Ручной порт',   'de': 'Manueller Port'},
    'ui.searching_device': {'es': 'Buscando dispositivo...','en': 'Searching device...','pt': 'Buscando dispositivo...','zh': '正在搜索设备...','ru': 'Поиск устройства...','de': 'Gerät wird gesucht...'},
    'ui.port_prefix':      {'es': 'Puerto:',          'en': 'Port:',         'pt': 'Porta:',          'zh': '端口：',     'ru': 'Порт:',         'de': 'Port:'},
    'ui.auto':             {'es': 'Auto',             'en': 'Auto',          'pt': 'Auto',            'zh': '自动',       'ru': 'Авто',          'de': 'Auto'},
    'ui.example_value':    {'es': 'Ej: 0.2, 1.0',     'en': 'Ex: 0.2, 1.0',  'pt': 'Ex: 0.2, 1.0',    'zh': '例：0.2, 1.0','ru': 'Пример: 0.2, 1.0','de': 'Bsp.: 0.2, 1.0'},
    'ui.freq_hz':          {'es': 'Frecuencia (Hz)',  'en': 'Frequency (Hz)','pt': 'Frequência (Hz)',  'zh': '频率 (Hz)',  'ru': 'Частота (Гц)',  'de': 'Frequenz (Hz)'},
    'ui.real_z':           {'es': "Parte Real Z' (Ω)",'en': "Real Part Z' (Ω)",'pt': "Parte Real Z' (Ω)",'zh': "实部 Z' (Ω)",'ru': "Действительная часть Z' (Ω)",'de': "Realteil Z' (Ω)"},
    'ui.imag_z':           {'es': "Parte Imaginaria -Z'' (Ω)",'en': "Imaginary Part -Z'' (Ω)",'pt': "Parte Imaginária -Z'' (Ω)",'zh': "虚部 -Z'' (Ω)",'ru': "Мнимая часть -Z'' (Ω)",'de': "Imaginärteil -Z'' (Ω)"},
    'ui.calc_error':       {'es': 'Error en el cálculo','en': 'Calculation error','pt': 'Erro no cálculo','zh': '计算错误', 'ru': 'Ошибка вычисления','de': 'Berechnungsfehler'},
    'ui.calc_error_imp':   {'es': 'Error en el cálculo de impedancia','en': 'Error in impedance calculation','pt': 'Erro no cálculo de impedância','zh': '阻抗计算错误','ru': 'Ошибка расчёта импеданса','de': 'Fehler bei der Impedanzberechnung'},
    'ui.rlc_sim_title':    {'es': 'RLC Circuit Simulator','en': 'RLC Circuit Simulator','pt': 'Simulador de Circuito RLC','zh': 'RLC电路模拟器','ru': 'Симулятор RLC-цепи','de': 'RLC-Schaltungssimulator'},
    'ui.circuit_select':   {'es': 'Selección de Circuito','en': 'Circuit Selection','pt': 'Seleção de Circuito','zh': '电路选择','ru': 'Выбор схемы','de': 'Schaltungsauswahl'},
    'ui.circuit_type':     {'es': 'Tipo de Circuito', 'en': 'Circuit Type',  'pt': 'Tipo de Circuito','zh': '电路类型',    'ru': 'Тип схемы',     'de': 'Schaltungstyp'},
    'ui.formula':          {'es': 'Fórmula:',         'en': 'Formula:',      'pt': 'Fórmula:',        'zh': '公式：',     'ru': 'Формула:',      'de': 'Formel:'},
    'ui.range_freq':       {'es': 'Rango de Frecuencias','en': 'Frequency Range','pt': 'Faixa de Frequências','zh': '频率范围','ru': 'Диапазон частот','de': 'Frequenzbereich'},
    'ui.freq_start':       {'es': 'Frecuencia Inicial','en': 'Start Frequency','pt': 'Frequência Inicial','zh': '起始频率','ru': 'Начальная частота','de': 'Startfrequenz'},
    'ui.freq_end':         {'es': 'Frecuencia Final', 'en': 'End Frequency', 'pt': 'Frequência Final', 'zh': '终止频率',   'ru': 'Конечная частота','de': 'Endfrequenz'},
    'ui.num_points':       {'es': 'Número de Puntos', 'en': 'Number of Points','pt': 'Número de Pontos','zh': '点数',      'ru': 'Количество точек','de': 'Anzahl Punkte'},
    'ui.info_impedance':   {'es': 'Información de Impedancia','en': 'Impedance Information','pt': 'Informações de Impedância','zh': '阻抗信息','ru': 'Информация об импедансе','de': 'Impedanzinformation'},
    'ui.resistance_r':     {'es': 'Resistencia (R)',  'en': 'Resistance (R)', 'pt': 'Resistência (R)', 'zh': '电阻 (R)',   'ru': 'Сопротивление (R)','de': 'Widerstand (R)'},
    'ui.inductance_l':     {'es': 'Inductancia (L)',  'en': 'Inductance (L)', 'pt': 'Indutância (L)',  'zh': '电感 (L)',   'ru': 'Индуктивность (L)','de': 'Induktivität (L)'},
    'ui.capacitance_c':    {'es': 'Capacitancia (C)', 'en': 'Capacitance (C)','pt': 'Capacitância (C)','zh': '电容 (C)',   'ru': 'Ёмкость (C)',    'de': 'Kapazität (C)'},
    'ui.sample_res':       {'es': 'Ejemplo: 1000 = 1 kΩ | Rango: 1 Ω - 10 MΩ','en': 'Example: 1000 = 1 kΩ | Range: 1 Ω - 10 MΩ','pt': 'Exemplo: 1000 = 1 kΩ | Faixa: 1 Ω - 10 MΩ','zh': '示例：1000 = 1 kΩ | 范围：1 Ω - 10 MΩ','ru': 'Пример: 1000 = 1 кΩ | Диапазон: 1 Ω - 10 MΩ','de': 'Beispiel: 1000 = 1 kΩ | Bereich: 1 Ω - 10 MΩ'},
    'ui.sample_ind':       {'es': 'Ejemplo: 0.001 = 1 mH | Rango: 1 nH - 100 H','en': 'Example: 0.001 = 1 mH | Range: 1 nH - 100 H','pt': 'Exemplo: 0.001 = 1 mH | Faixa: 1 nH - 100 H','zh': '示例：0.001 = 1 mH | 范围：1 nH - 100 H','ru': 'Пример: 0.001 = 1 мГн | Диапазон: 1 нГн - 100 Гн','de': 'Beispiel: 0.001 = 1 mH | Bereich: 1 nH - 100 H'},
    'ui.sample_cap':       {'es': 'Ejemplo: 0.000001 = 1 µF | Rango: 1 pF - 1 F','en': 'Example: 0.000001 = 1 µF | Range: 1 pF - 1 F','pt': 'Exemplo: 0.000001 = 1 µF | Faixa: 1 pF - 1 F','zh': '示例：0.000001 = 1 µF | 范围：1 pF - 1 F','ru': 'Пример: 0.000001 = 1 мкФ | Диапазон: 1 пФ - 1 Ф','de': 'Beispiel: 0.000001 = 1 µF | Bereich: 1 pF - 1 F'},
    'ui.terminal_title':   {'es': 'ADMX2001 — CLI',   'en': 'ADMX2001 — CLI', 'pt': 'ADMX2001 — CLI',  'zh': 'ADMX2001 — CLI','ru': 'ADMX2001 — CLI',   'de': 'ADMX2001 — CLI'},
    'ui.waiting_connection': {'es': 'Esperando conexión con ADMX2001...','en': 'Waiting for ADMX2001 connection...','pt': 'Aguardando conexão com ADMX2001...','zh': '等待连接 ADMX2001...','ru': 'Ожидание подключения ADMX2001...','de': 'Warte auf ADMX2001-Verbindung...'},
    'ui.available_commands': {'es': 'Comandos disponibles:','en': 'Available commands:','pt': 'Comandos disponíveis:','zh': '可用命令：','ru': 'Доступные команды:','de': 'Verfügbare Befehle:'},
    'ui.shortcuts_label':  {'es': 'Atajos:',          'en': 'Shortcuts:',     'pt': 'Atalhos:',        'zh': '快捷键：',    'ru': 'Горячие клавиши:','de': 'Tastenkürzel:'},
    'ui.open_close':       {'es': ' Abrir/Cerrar  ',  'en': ' Open/Close  ',   'pt': ' Abrir/Fechar  ', 'zh': ' 打开/关闭  ', 'ru': ' Открыть/Закрыть  ','de': ' Öffnen/Schließen  '},
    'ui.history':          {'es': ' Historial',       'en': ' History',       'pt': ' Histórico',      'zh': ' 历史',      'ru': ' История',      'de': ' Verlauf'},
    'ui.export':           {'es': 'Exportar',         'en': 'Export',         'pt': 'Exportar',        'zh': '导出',       'ru': 'Экспорт',       'de': 'Exportieren'},
    'dash.csv_format_title': {'es': 'Formato de Archivo CSV', 'en': 'CSV File Format', 'pt': 'Formato de Arquivo CSV', 'zh': 'CSV文件格式', 'ru': 'Формат файла CSV', 'de': 'CSV-Dateiformat'},
    'dash.csv_col_freq':   {'es': 'frequency_hz: Frecuencia en Hz', 'en': 'frequency_hz: Frequency in Hz', 'pt': 'frequency_hz: Frequência em Hz', 'zh': 'frequency_hz: 频率 (Hz)', 'ru': 'frequency_hz: Частота в Гц', 'de': 'frequency_hz: Frequenz in Hz'},
    'dash.csv_col_zreal':  {'es': 'z_real_ohm: Parte real de la impedancia en Ohm', 'en': 'z_real_ohm: Real part of impedance in Ohm', 'pt': 'z_real_ohm: Parte real da impedância em Ohm', 'zh': 'z_real_ohm: 阻抗实部 (Ohm)', 'ru': 'z_real_ohm: Действительная часть импеданса в Ом', 'de': 'z_real_ohm: Realteil der Impedanz in Ohm'},
    'dash.csv_col_zimag':  {'es': 'z_imag_ohm: Parte imaginaria de la impedancia en Ohm', 'en': 'z_imag_ohm: Imaginary part of impedance in Ohm', 'pt': 'z_imag_ohm: Parte imaginária da impedância em Ohm', 'zh': 'z_imag_ohm: 阻抗虚部 (Ohm)', 'ru': 'z_imag_ohm: Мнимая часть импеданса в Ом', 'de': 'z_imag_ohm: Imaginärteil der Impedanz in Ohm'},
    'dash.csv_col_zmag':   {'es': 'z_magnitude_ohm: Magnitud de la impedancia en Ohm', 'en': 'z_magnitude_ohm: Impedance magnitude in Ohm', 'pt': 'z_magnitude_ohm: Magnitude da impedância em Ohm', 'zh': 'z_magnitude_ohm: 阻抗幅值 (Ohm)', 'ru': 'z_magnitude_ohm: Модуль импеданса в Ом', 'de': 'z_magnitude_ohm: Betrag der Impedanz in Ohm'},
    'dash.csv_col_phase_rad': {'es': 'phase_rad: Fase en radianes', 'en': 'phase_rad: Phase in radians', 'pt': 'phase_rad: Fase em radianos', 'zh': 'phase_rad: 相位(弧度)', 'ru': 'phase_rad: Фаза в радианах', 'de': 'phase_rad: Phase in Radiant'},
    'dash.csv_col_phase_deg': {'es': 'phase_deg: Fase en grados', 'en': 'phase_deg: Phase in degrees', 'pt': 'phase_deg: Fase em graus', 'zh': 'phase_deg: 相位(度)', 'ru': 'phase_deg: Фаза в градусах', 'de': 'phase_deg: Phase in Grad'},
    'dash.csv_select_file': {'es': 'Seleccionar archivo CSV', 'en': 'Select CSV file', 'pt': 'Selecionar arquivo CSV', 'zh': '选择CSV文件', 'ru': 'Выбрать CSV-файл', 'de': 'CSV-Datei auswählen'},
    'dash.csv_available':  {'es': 'Archivos CSV Disponibles', 'en': 'Available CSV Files', 'pt': 'Arquivos CSV Disponíveis', 'zh': '可用CSV文件', 'ru': 'Доступные CSV-файлы', 'de': 'Verfügbare CSV-Dateien'},
    'dash.running_sweep_short': {'es': 'Ejecutando barrido de frecuencia...', 'en': 'Running frequency sweep...', 'pt': 'Executando varredura de frequência...', 'zh': '正在执行频率扫描...', 'ru': 'Выполняется частотная развёртка...', 'de': 'Frequenz-Sweep läuft...'},
    'dash.starting':       {'es': 'Iniciando...',      'en': 'Starting...',   'pt': 'Iniciando...',     'zh': '启动中...',   'ru': 'Запуск...',      'de': 'Startet...'},
    'dash.trigger_label':  {'es': 'Trigger',             'en': 'Trigger',        'pt': 'Trigger',          'zh': '触发',          'ru': 'Триггер',        'de': 'Trigger'},
    'dash.trigger_mode':   {'es': 'Modo trigger',        'en': 'Trigger mode',   'pt': 'Modo trigger',     'zh': '触发模式',      'ru': 'Режим триггера', 'de': 'Trigger-Modus'},
    'dash.trigger_range':  {'es': 'Rango del Trigger',   'en': 'Trigger Range',  'pt': 'Intervalo do Trigger','zh': '触发范围',   'ru': 'Диапазон триггера','de': 'Trigger-Bereich'},
    'dash.trigger_hint':   {'es': 'Usa Start / End / Points del barrido actual.', 'en': 'Uses Start / End / Points from current sweep.', 'pt': 'Usa Start / End / Points da varredura atual.', 'zh': '使用当前扫描的开始/结束/点数。', 'ru': 'Используются Start / End / Points текущей развёртки.', 'de': 'Verwendet Start / End / Points des aktuellen Sweeps.'},
    'dash.trigger_count_label': {'es': '# Triggers',     'en': '# Triggers',      'pt': '# Triggers',       'zh': '# 触发次数',   'ru': '# Триггеров',    'de': '# Trigger'},
    'dash.btn_start':      {'es': 'Iniciar',             'en': 'Start',          'pt': 'Iniciar',          'zh': '开始',          'ru': 'Начать',         'de': 'Starten'},
    'dash.btn_stop':       {'es': 'Detener',             'en': 'Stop',           'pt': 'Parar',            'zh': '停止',          'ru': 'Остановить',     'de': 'Stoppen'},
    'dash.btn_save':       {'es': 'Guardar',             'en': 'Save',           'pt': 'Salvar',            'zh': '保存',          'ru': 'Сохранить',      'de': 'Speichern'},
    'dash.btn_load':       {'es': 'Cargar',              'en': 'Load',           'pt': 'Carregar',         'zh': '加载',          'ru': 'Загрузить',      'de': 'Laden'},
    'dash.btn_theme_dark': {'es': 'Oscuro',              'en': 'Dark',           'pt': 'Escuro',           'zh': '深色',          'ru': 'Тёмная',         'de': 'Dunkel'},
    'dash.btn_theme_light':{'es': 'Claro',               'en': 'Light',          'pt': 'Claro',            'zh': '浅色',          'ru': 'Светлая',        'de': 'Hell'},
    'dash.placeholder_mag': {'es': 'Ej: 0.2, 1.0',     'en': 'Ex: 0.2, 1.0',  'pt': 'Ex: 0.2, 1.0',    'zh': '例：0.2, 1.0','ru': 'Пример: 0.2, 1.0','de': 'Bsp.: 0.2, 1.0'},
    'dash.placeholder_delay': {'es': 'Auto',              'en': 'Auto',           'pt': 'Auto',             'zh': '自动',          'ru': 'Авто',           'de': 'Auto'},
    'dash.start_freq_hint': {'es': '0.2 Hz – 10 MHz',   'en': '0.2 Hz – 10 MHz','pt': '0.2 Hz – 10 MHz',  'zh': '0.2 Hz – 10 MHz','ru': '0.2 Гц – 10 МГц','de': '0.2 Hz – 10 MHz'},
    'dash.end_freq_hint':   {'es': '0.2 Hz – 10 MHz',   'en': '0.2 Hz – 10 MHz','pt': '0.2 Hz – 10 MHz',  'zh': '0.2 Hz – 10 MHz','ru': '0.2 Гц – 10 МГц','de': '0.2 Hz – 10 MHz'},
    'dash.points_hint':    {'es': 'Puntos por barrido',  'en': 'Points per sweep','pt': 'Pontos por varredura','zh': '每次扫描点数', 'ru': 'Точек на развёртку','de': 'Punkte pro Sweep'},
    'dash.sweep_in_progress_title': {'es': 'Barrido en Progreso', 'en': 'Sweep in Progress', 'pt': 'Varredura em Progresso', 'zh': '扫描进行中', 'ru': 'Развёртка выполняется', 'de': 'Sweep läuft'},
    'dash.cancel_sweep':   {'es': 'Cancelar Barrido',   'en': 'Cancel Sweep',   'pt': 'Cancelar Varredura','zh': '取消扫描',     'ru': 'Отменить развёртку','de': 'Sweep abbrechen'},
    'dash.chart_maximized': {'es': 'Gráfico Maximizado', 'en': 'Maximized Chart', 'pt': 'Gráfico Maximizado', 'zh': '图表已最大化', 'ru': 'График развернут', 'de': 'Diagramm maximiert'},
    'dash.device_connected_already': {'es': 'Dispositivo ya conectado', 'en': 'Device already connected', 'pt': 'Dispositivo já conectado', 'zh': '设备已连接', 'ru': 'Устройство уже подключено', 'de': 'Gerät bereits verbunden'},
    'dash.no_csv_files':   {'es': "No se encontraron archivos CSV en el directorio 'data'", 'en': "No CSV files were found in the 'data' directory", 'pt': "Nenhum arquivo CSV encontrado no diretório 'data'", 'zh': "未在 'data' 目录中找到CSV文件", 'ru': "CSV-файлы не найдены в каталоге 'data'", 'de': "Keine CSV-Dateien im Verzeichnis 'data' gefunden"},
    'dash.csv_tag':        {'es': '(CSV)',             'en': '(CSV)',         'pt': '(CSV)',           'zh': '(CSV)',      'ru': '(CSV)',         'de': '(CSV)'},
    'dash.searching_device': {'es': 'Buscando dispositivo...', 'en': 'Searching device...', 'pt': 'Buscando dispositivo...', 'zh': '搜索设备...', 'ru': 'Поиск устройства...', 'de': 'Gerät suchen...'},
    'dash.connect_btn':    {'es': 'Conectar',           'en': 'Connect',       'pt': 'Conectar',        'zh': '连接',       'ru': 'Подключить',    'de': 'Verbinden'},
    'dash.disconnect_btn':  {'es': 'Desconectar',        'en': 'Disconnect',     'pt': 'Desconectar',     'zh': '断开',       'ru': 'Отключить',     'de': 'Trennen'},
    'dash.refresh_ports':  {'es': 'Actualizar',         'en': 'Refresh',        'pt': 'Atualizar',       'zh': '刷新',       'ru': 'Обновить',      'de': 'Aktualisieren'},
    'dash.csv_modal_title': {'es': 'Cargar Datos CSV',  'en': 'Load CSV Data',  'pt': 'Carregar Dados CSV', 'zh': '加载CSV数据', 'ru': 'Загрузить CSV данные', 'de': 'CSV-Daten laden'},
    'dash.csv_upload_hint':  {'es': 'Arrastra y suelta o ', 'en': 'Drag and drop or ', 'pt': 'Arraste e solte ou ', 'zh': '拖放或 ', 'ru': 'Перетащите или ', 'de': 'Ziehen und ablegen oder '},
    'dash.csv_select_link': {'es': 'selecciona un archivo', 'en': 'select a file', 'pt': 'selecione um arquivo', 'zh': '选择文件', 'ru': 'выберите файл', 'de': 'wählen Sie eine Datei'},
    'dash.csv_format_desc': {'es': 'El archivo CSV debe contener las siguientes columnas:', 'en': 'The CSV file must contain the following columns:', 'pt': 'O arquivo CSV deve conter as seguintes colunas:', 'zh': 'CSV文件必须包含以下列：', 'ru': 'CSV-файл должен содержать следующие столбцы:', 'de': 'Die CSV-Datei muss folgende Spalten enthalten:'},
    'dash.load_data_btn':  {'es': 'Cargar Datos',       'en': 'Load Data',      'pt': 'Carregar Dados',   'zh': '加载数据',    'ru': 'Загрузить данные', 'de': 'Daten laden'},

    # ── Estados del barrido (sweep) ────────────────────────────────────────────────
    'dash.status.starting':    {'es': 'Iniciando barrido...', 'en': 'Starting sweep...', 'pt': 'Iniciando varredura...', 'zh': '正在开始扫描...', 'ru': 'Запуск развёртки...', 'de': 'Sweep wird gestartet...'},
    'dash.status.starting_trigger': {'es': 'Iniciando trigger: {n} barridos...', 'en': 'Starting trigger: {n} sweeps...', 'pt': 'Iniciando trigger: {n} varreduras...', 'zh': '正在启动触发：{n}次扫描...', 'ru': 'Запуск триггера: {n} развёрток...', 'de': 'Trigger starten: {n} Sweeps...'},
    'dash.status.processing':    {'es': 'Procesando...', 'en': 'Processing...', 'pt': 'Processando...', 'zh': '处理中...', 'ru': 'Обработка...', 'de': 'Verarbeitung...'},
    'dash.status.ready':         {'es': 'Listo', 'en': 'Ready', 'pt': 'Pronto', 'zh': '准备就绪', 'ru': 'Готов', 'de': 'Bereit'},
    'dash.status.completed':    {'es': 'Barrido completado', 'en': 'Sweep completed', 'pt': 'Varredura concluída', 'zh': '扫描完成', 'ru': 'Развёртка завершена', 'de': 'Sweep abgeschlossen'},
    'dash.status.cancelled':     {'es': 'Barrido cancelado', 'en': 'Sweep cancelled', 'pt': 'Varredura cancelada', 'zh': '扫描已取消', 'ru': 'Развёртка отменена', 'de': 'Sweep abgebrochen'},
    'dash.status.already_running': {'es': 'Barrido ya en progreso...', 'en': 'Sweep already in progress...', 'pt': 'Varredura já em progresso...', 'zh': '扫描正在进行中...', 'ru': 'Развёртка уже выполняется...', 'de': 'Sweep läuft bereits...'},

    # ── Errores del barrido ─────────────────────────────────────────────────────────
    'dash.err_no_device':      {'es': 'Dispositivo no conectado', 'en': 'Device not connected', 'pt': 'Dispositivo não conectado', 'zh': '设备未连接', 'ru': 'Устройство не подключено', 'de': 'Gerät nicht verbunden'},
    'dash.err_freq_start':     {'es': 'Frecuencia inicial fuera de rango', 'en': 'Start frequency out of range', 'pt': 'Frequência inicial fora do intervalo', 'zh': '起始频率超出范围', 'ru': 'Начальная частота вне диапазона', 'de': 'Startfrequenz außerhalb des Bereichs'},
    'dash.err_freq_end':       {'es': 'Frecuencia final fuera de rango', 'en': 'End frequency out of range', 'pt': 'Frequência final fora do intervalo', 'zh': '结束频率超出范围', 'ru': 'Конечная частота вне диапазона', 'de': 'Endfrequenz außerhalb des Bereichs'},
    'dash.err_trigger_count':   {'es': 'El número de triggers debe ser ≥ 1', 'en': 'Trigger count must be ≥ 1', 'pt': 'O número de triggers deve ser ≥ 1', 'zh': '触发次数必须≥1', 'ru': 'Количество триггеров должно быть ≥ 1', 'de': 'Trigger-Anzahl muss ≥ 1 sein'},
    'dash.err_invalid_params':  {'es': 'Parámetros inválidos', 'en': 'Invalid parameters', 'pt': 'Parâmetros inválidos', 'zh': '参数无效', 'ru': 'Недопустимые параметры', 'de': 'Ungültige Parameter'},
    'dash.err_communication':   {'es': 'Error de comunicación', 'en': 'Communication error', 'pt': 'Erro de comunicação', 'zh': '通信错误', 'ru': 'Ошибка связи', 'de': 'Kommunikationsfehler'},
    'dash.err_internal':        {'es': 'Error interno', 'en': 'Internal error', 'pt': 'Erro interno', 'zh': '内部错误', 'ru': 'Внутренняя ошибка', 'de': 'Interner Fehler'},

    # ── Alertas ──────────────────────────────────────────────────────────────────────
    'dash.alert.connected_title': {'es': 'Dispositivo Conectado', 'en': 'Device Connected', 'pt': 'Dispositivo Conectado', 'zh': '设备已连接', 'ru': 'Устройство подключено', 'de': 'Gerät verbunden'},
    'dash.alert.connected_body':   {'es': 'ADMX2001 listo para usar', 'en': 'ADMX2001 ready to use', 'pt': 'ADMX2001 pronto para uso', 'zh': 'ADMX2001 已准备就绪', 'ru': 'ADMX2001 готов к работе', 'de': 'ADMX2001 einsatzbereit'},
    'dash.alert.error_title':      {'es': 'Error de Conexión', 'en': 'Connection Error', 'pt': 'Erro de Conexão', 'zh': '连接错误', 'ru': 'Ошибка подключения', 'de': 'Verbindungsfehler'},
    'dash.alert.error_body':        {'es': 'No se pudo conectar al dispositivo ADMX2001. Verifique que el cable esté conectado y el puerto sea correcto.', 'en': 'Could not connect to ADMX2001 device. Check that the cable is connected and the port is correct.', 'pt': 'Não foi possível conectar ao dispositivo ADMX2001. Verifique o cabo e a porta.', 'zh': '无法连接ADMX2001设备。请检查电缆连接和端口。', 'ru': 'Не удалось подключиться к ADMX2001. Проверьте кабель и порт.', 'de': 'Verbindung zum ADMX2001 fehlgeschlagen. Prüfen Sie Kabel und Port.'},
    'dash.alert.sweep_complete_title': {'es': '¡Barrido Completado!', 'en': 'Sweep Complete!', 'pt': 'Varredura Concluída!', 'zh': '扫描完成！', 'ru': 'Развёртка завершена!', 'de': 'Sweep abgeschlossen!'},
    'dash.alert.sweep_complete_body':   {'es': 'Se adquirieron exitosamente todos los puntos de medición', 'en': 'All measurement points were successfully acquired', 'pt': 'Todos os pontos de medição foram adquiridos com sucesso', 'zh': '所有测量点已成功采集', 'ru': 'Все точки измерения успешно получены', 'de': 'Alle Messpunkte wurden erfolgreich erfasst'},

    # ── Estados vacíos y hints ──────────────────────────────────────────────────────
    'dash.empty_no_data':      {'es': 'No hay datos disponibles', 'en': 'No data available', 'pt': 'Sem dados disponíveis', 'zh': '暂无数据', 'ru': 'Нет данных', 'de': 'Keine Daten verfügbar'},
    'dash.empty_bode':         {'es': 'Diagrama de Bode - Sin datos', 'en': 'Bode Diagram - No data', 'pt': 'Diagrama de Bode - Sem dados', 'zh': '波特图 - 无数据', 'ru': 'Диаграмма Боде — Нет данных', 'de': 'Bode-Diagramm - Keine Daten'},
    'dash.empty_nyquist':      {'es': 'Diagrama de Nyquist - Sin datos', 'en': 'Nyquist Diagram - No data', 'pt': 'Diagrama de Nyquist - Sem dados', 'zh': '奈奎斯特图 - 无数据', 'ru': 'Диаграмма Найквиста — Нет данных', 'de': 'Nyquist-Diagramm - Keine Daten'},
    'dash.empty_hint':         {'es': 'Ejecute un barrido o cargue datos CSV para comenzar', 'en': 'Run a sweep or load CSV data to begin', 'pt': 'Execute uma varredura ou carregue dados CSV para começar', 'zh': '运行扫描或加载CSV数据开始', 'ru': 'Запустите развёртку или загрузите CSV для начала', 'de': 'Starten Sie einen Sweep oder laden Sie CSV-Daten'},
    'dash.empty_bode_error':   {'es': 'Error en el gráfico de Bode', 'en': 'Error in Bode chart', 'pt': 'Erro no gráfico de Bode', 'zh': '波特图错误', 'ru': 'Ошибка графика Боде', 'de': 'Fehler im Bode-Diagramm'},
    'dash.empty_nyquist_error': {'es': 'Error en el gráfico de Nyquist', 'en': 'Error in Nyquist chart', 'pt': 'Erro no gráfico de Nyquist', 'zh': '奈奎斯特图错误', 'ru': 'Ошибка графика Найквиста', 'de': 'Fehler im Nyquist-Diagramm'},

    # ── Conexión (sidebar) ──────────────────────────────────────────────────────────
    'conn.select_port':        {'es': 'Seleccione puerto...', 'en': 'Select port...', 'pt': 'Selecione porta...', 'zh': '选择端口...', 'ru': 'Выберите порт...', 'de': 'Port auswählen...'},
    'conn.already_connected':  {'es': 'Ya conectado', 'en': 'Already connected', 'pt': 'Já conectado', 'zh': '已连接', 'ru': 'Уже подключено', 'de': 'Bereits verbunden'},
    'conn.none':               {'es': 'Ninguno', 'en': 'None', 'pt': 'Nenhum', 'zh': '无', 'ru': 'Нет', 'de': 'Keine'},
    'conn.no_devices':         {'es': 'Sin dispositivos', 'en': 'No devices', 'pt': 'Sem dispositivos', 'zh': '无设备', 'ru': 'Нет устройств', 'de': 'Keine Geräte'},
    'conn.connect_cable':     {'es': 'Conecte el cable USB del ADMX2001', 'en': 'Connect the ADMX2001 USB cable', 'pt': 'Conecte o cabo USB do ADMX2001', 'zh': '请连接ADMX2001 USB线缆', 'ru': 'Подключите USB-кабель ADMX2001', 'de': 'Verbinden Sie das ADMX2001 USB-Kabel'},
    'conn.manual_connect':     {'es': 'Conectar Manual', 'en': 'Manual Connect', 'pt': 'Conexão Manual', 'zh': '手动连接', 'ru': 'Ручное подключение', 'de': 'Manuelle Verbindung'},
    'conn.retry':              {'es': 'Reintentar', 'en': 'Retry', 'pt': 'Tentar novamente', 'zh': '重试', 'ru': 'Повторить', 'de': 'Erneut versuchen'},
    'conn.scan_error':         {'es': 'Error de escaneo', 'en': 'Scan error', 'pt': 'Erro de escaneamento', 'zh': '扫描错误', 'ru': 'Ошибка сканирования', 'de': 'Scan-Fehler'},

    # ── Hints ────────────────────────────────────────────────────────────────────────
    'dash.trigger_help':       {'es': 'Si activa Trigger, se harán N mediciones consecutivas en una frecuencia fija y se guardará cada resultado.', 'en': 'If Trigger is enabled, N consecutive measurements will be taken at a fixed frequency and each result will be saved.', 'pt': 'Se Trigger estiver ativado, N medições consecutivas serão feitas em frequência fixa e cada resultado será salvo.', 'zh': '启用触发后，将在固定频率下进行N次连续测量并保存每个结果。', 'ru': 'Если Триггер включён, будет выполнено N последовательных измерений на фиксированной частоте.', 'de': 'Wenn Trigger aktiviert ist, werden N aufeinanderfolgende Messungen bei fester Frequenz durchgeführt.'},
    'dash.chart_zoom_hint':    {'es': 'Use la rueda del ratón para zoom • Doble clic para resetear • Arrastre para pan', 'en': 'Mouse wheel to zoom • Double-click to reset • Drag to pan', 'pt': 'Roda do mouse para zoom • Duplo clique para resetar • Arraste para pan', 'zh': '滚轮缩放 • 双击重置 • 拖拽平移', 'ru': 'Колёсико мыши — масштаб • Двойной клик — сброс • Перетаскивание — панорама', 'de': 'Mausrad für Zoom • Doppelklick für Reset • Ziehen für Pan'},
    'term.help_list_cmds': {'es': ' - Lista todos los comandos', 'en': ' - List all commands', 'pt': ' - Lista todos os comandos', 'zh': ' - 列出所有命令', 'ru': ' - Показать все команды', 'de': ' - Alle Befehle anzeigen'},
    'term.help_measure':   {'es': ' - Medir impedancia actual', 'en': ' - Measure current impedance', 'pt': ' - Medir impedância atual', 'zh': ' - 测量当前阻抗', 'ru': ' - Измерить текущий импеданс', 'de': ' - Aktuelle Impedanz messen'},
    'term.help_status':    {'es': ' - Ver estado del dispositivo', 'en': ' - View device status', 'pt': ' - Ver estado do dispositivo', 'zh': ' - 查看设备状态', 'ru': ' - Показать состояние устройства', 'de': ' - Gerätestatus anzeigen'},
    'term.help_sweep':     {'es': ' - Iniciar barrido de frecuencia', 'en': ' - Start frequency sweep', 'pt': ' - Iniciar varredura de frequência', 'zh': ' - 开始频率扫描', 'ru': ' - Запустить частотную развёртку', 'de': ' - Frequenz-Sweep starten'},

    # ── Estados genéricos ─────────────────────────────────────────────────────────
    'generic.loading':     {'es': 'Cargando...',       'en': 'Loading...',    'pt': 'Carregando...',   'zh': '加载中...',  'ru': 'Загрузка...',   'de': 'Laden...'},
    'generic.error':       {'es': 'Error',             'en': 'Error',         'pt': 'Erro',            'zh': '错误',       'ru': 'Ошибка',        'de': 'Fehler'},
    'generic.success':     {'es': 'Éxito',             'en': 'Success',       'pt': 'Sucesso',         'zh': '成功',       'ru': 'Успешно',       'de': 'Erfolg'},
    'generic.warning':     {'es': 'Advertencia',       'en': 'Warning',       'pt': 'Aviso',           'zh': '警告',       'ru': 'Предупреждение','de': 'Warnung'},
    'generic.confirm':     {'es': 'Confirmar',         'en': 'Confirm',       'pt': 'Confirmar',       'zh': '确认',       'ru': 'Подтвердить',   'de': 'Bestätigen'},
    'generic.close':       {'es': 'Cerrar',            'en': 'Close',         'pt': 'Fechar',          'zh': '关闭',       'ru': 'Закрыть',       'de': 'Schließen'},
    'generic.save':        {'es': 'Guardar',           'en': 'Save',          'pt': 'Salvar',          'zh': '保存',       'ru': 'Сохранить',     'de': 'Speichern'},
    'generic.cancel':      {'es': 'Cancelar',          'en': 'Cancel',        'pt': 'Cancelar',        'zh': '取消',       'ru': 'Отмена',        'de': 'Abbrechen'},
    'generic.apply':       {'es': 'Aplicar',           'en': 'Apply',         'pt': 'Aplicar',         'zh': '应用',       'ru': 'Применить',     'de': 'Anwenden'},
    'generic.no_data':     {'es': 'Sin datos',         'en': 'No data',       'pt': 'Sem dados',       'zh': '无数据',     'ru': 'Нет данных',    'de': 'Keine Daten'},
    'generic.connecting':  {'es': 'Conectando...',     'en': 'Connecting...',  'pt': 'Conectando...',  'zh': '连接中...',  'ru': 'Подключение...' ,'de': 'Verbinde...'},

    # ── Documentación page ────────────────────────────────────────────────────────
    # ·· Hero section
    'doc.hero.badge':      {'es': 'DOCUMENTACIÓN OFICIAL',   'en': 'OFFICIAL DOCUMENTATION',          'pt': 'DOCUMENTAÇÃO OFICIAL',   'zh': '官方文档',           'ru': 'ОФИЦИАЛЬНАЯ ДОКУМЕНТАЦИЯ',       'de': 'OFFIZIELLE DOKUMENTATION'},
    'doc.hero.title':      {'es': 'Guía ZORIA',              'en': 'ZORIA Guide',                     'pt': 'Guia ZORIA',             'zh': 'ZORIA 指南',         'ru': 'Руководство ZORIA',              'de': 'ZORIA-Handbuch'},
    'doc.hero.desc1':      {'es': 'Documentación completa del sistema de análisis de impedancia.', 'en': 'Complete documentation for the impedance analysis system.', 'pt': 'Documentação completa do sistema de análise de impedância.', 'zh': '阻抗分析系统完整文档。', 'ru': 'Полная документация системы анализа импеданса.', 'de': 'Vollständige Dokumentation des Impedanzanalysesystems.'},
    'doc.hero.desc2':      {'es': 'Selecciona una sección para comenzar.', 'en': 'Select a section to get started.', 'pt': 'Selecione uma seção para começar.', 'zh': '选择一个部分开始。', 'ru': 'Выберите раздел для начала.', 'de': 'Wähle einen Abschnitt aus.'},
    # ·· Tab labels
    'doc.tab.start':       {'es': 'Inicio Rápido',           'en': 'Quick Start',                     'pt': 'Início Rápido',          'zh': '快速入门',           'ru': 'Быстрый старт',                  'de': 'Schnellstart'},
    'doc.tab.hardware':    {'es': 'Hardware',                'en': 'Hardware',                        'pt': 'Hardware',               'zh': '硬件',               'ru': 'Оборудование',                   'de': 'Hardware'},
    'doc.tab.software':    {'es': 'Software',                'en': 'Software',                        'pt': 'Software',               'zh': '软件',               'ru': 'ПО',                             'de': 'Software'},
    'doc.tab.math':        {'es': 'Matemática',              'en': 'Mathematics',                     'pt': 'Matemática',             'zh': '数学',               'ru': 'Математика',                     'de': 'Mathematik'},
    'doc.tab.calibration': {'es': 'Calibración',             'en': 'Calibration',                     'pt': 'Calibração',             'zh': '校准',               'ru': 'Калибровка',                     'de': 'Kalibrierung'},
    'doc.tab.cli':         {'es': 'CLI',                     'en': 'CLI',                             'pt': 'CLI',                    'zh': 'CLI',                'ru': 'CLI',                            'de': 'CLI'},
    'doc.tab.firmware':    {'es': 'Firmware',                'en': 'Firmware',                        'pt': 'Firmware',               'zh': '固件',               'ru': 'Прошивка',                       'de': 'Firmware'},
    'doc.tab.zoria':       {'es': 'ZORIA',                   'en': 'ZORIA',                           'pt': 'ZORIA',                  'zh': 'ZORIA',              'ru': 'ZORIA',                          'de': 'ZORIA'},
    'doc.tab.contribute':  {'es': 'Contribuir',              'en': 'Contribute',                      'pt': 'Contribuir',             'zh': '贡献',               'ru': 'Участие',                        'de': 'Beitragen'},
    # ·· Section headings (H3)
    'doc.section.start':       {'es': 'Inicio Rápido - Five Simple Steps',                'en': 'Quick Start - Five Simple Steps',             'pt': 'Início Rápido - Cinco Passos Simples',          'zh': '快速入门 - 五个简单步骤',       'ru': 'Быстрый старт — Пять простых шагов',              'de': 'Schnellstart – Fünf einfache Schritte'},
    'doc.section.hardware':    {'es': 'Especificaciones de Hardware',                     'en': 'Hardware Specifications',                     'pt': 'Especificações de Hardware',                    'zh': '硬件规格',                      'ru': 'Технические характеристики',                      'de': 'Hardware-Spezifikationen'},
    'doc.section.software':    {'es': 'Guía de Software ZORIA',                          'en': 'ZORIA Software Guide',                        'pt': 'Guia de Software ZORIA',                        'zh': 'ZORIA 软件指南',                'ru': 'Руководство по ПО ZORIA',                          'de': 'ZORIA Software-Anleitung'},
    'doc.section.math':        {'es': 'Matemática Background: Hardware + Software',      'en': 'Math Background: Hardware + Software',        'pt': 'Matemática Background: Hardware + Software',    'zh': '数学背景：硬件 + 软件',         'ru': 'Математическая основа: аппаратная + программная', 'de': 'Mathematischer Hintergrund: Hardware + Software'},
    'doc.section.calibration': {'es': 'Procedimiento de Calibración OSL',               'en': 'OSL Calibration Procedure',                   'pt': 'Procedimento de Calibração OSL',                'zh': 'OSL 校准程序',                  'ru': 'Процедура калибровки OSL',                         'de': 'OSL-Kalibrierverfahren'},
    'doc.section.cli':         {'es': 'Terminal CLI - Interfaz de Línea de Comandos',   'en': 'CLI Terminal - Command Line Interface',        'pt': 'Terminal CLI - Interface de Linha de Comando',  'zh': 'CLI 终端 - 命令行界面',         'ru': 'CLI-терминал — интерфейс командной строки',        'de': 'CLI-Terminal – Befehlszeilenschnittstelle'},
    'doc.section.firmware':    {'es': 'Actualización de Firmware ADMX2001B',            'en': 'ADMX2001B Firmware Update',                   'pt': 'Atualização de Firmware ADMX2001B',             'zh': 'ADMX2001B 固件更新',            'ru': 'Обновление прошивки ADMX2001B',                    'de': 'ADMX2001B Firmware-Aktualisierung'},
    'doc.section.overview':    {'es': '¿Qué es ZORIA?',                                 'en': 'What is ZORIA?',                              'pt': 'O que é ZORIA?',                                'zh': '什么是 ZORIA?',                 'ru': 'Что такое ZORIA?',                                 'de': 'Was ist ZORIA?'},
    'doc.section.contribute':  {'es': 'Contribuir a ZORIA',                             'en': 'Contributing to ZORIA',                       'pt': 'Contribuir com ZORIA',                          'zh': '贡献 ZORIA',                    'ru': 'Участие в разработке ZORIA',                       'de': 'Zu ZORIA beitragen'},

    # ── Inicio Rápido — H5/H6 ────────────────────────────────────────────────
    'doc.qs.h5.ftdi':              {'es': 'Instalación de Drivers FTDI VCP',        'en': 'FTDI VCP Driver Installation',            'pt': 'Instalação de Drivers FTDI VCP',          'zh': 'FTDI VCP 驱动安装',               'ru': 'Установка драйверов FTDI VCP',                  'de': 'FTDI VCP-Treiberinstallation'},
    'doc.qs.h5.terminal':          {'es': 'Instalación del Emulador de Terminal',   'en': 'Terminal Emulator Installation',          'pt': 'Instalação do Emulador de Terminal',       'zh': '终端模拟器安装',                   'ru': 'Установка эмулятора терминала',                 'de': 'Terminalemulator installieren'},
    'doc.qs.h5.hardware_config':   {'es': 'Configuración de Hardware',              'en': 'Hardware Configuration',                  'pt': 'Configuração de Hardware',                'zh': '硬件配置',                         'ru': 'Настройка оборудования',                        'de': 'Hardware-Konfiguration'},
    'doc.qs.h5.teraterm':          {'es': 'Abrir Sesión con TeraTerm',              'en': 'Open TeraTerm Session',                   'pt': 'Abrir Sessão com TeraTerm',               'zh': '打开 TeraTerm 会话',               'ru': 'Открыть сессию TeraTerm',                       'de': 'TeraTerm-Sitzung öffnen'},
    'doc.qs.h5.first_measurements':{'es': 'Primeras Mediciones',                    'en': 'First Measurements',                      'pt': 'Primeiras Medições',                      'zh': '首次测量',                         'ru': 'Первые измерения',                              'de': 'Erste Messungen'},
    'doc.qs.h6.procedure':         {'es': 'Procedimiento:',                         'en': 'Procedure:',                              'pt': 'Procedimento:',                           'zh': '操作步骤：',                       'ru': 'Процедура:',                                    'de': 'Vorgehensweise:'},
    'doc.qs.h6.teraterm_config':   {'es': 'Configuración de TeraTerm:',             'en': 'TeraTerm Configuration:',                 'pt': 'Configuração do TeraTerm:',               'zh': 'TeraTerm 配置：',                  'ru': 'Настройка TeraTerm:',                           'de': 'TeraTerm-Konfiguration:'},
    'doc.qs.h6.example_cap':       {'es': 'Ejemplo: Medición de Capacitancia',      'en': 'Example: Capacitance Measurement',        'pt': 'Exemplo: Medição de Capacitância',        'zh': '示例：电容测量',                   'ru': 'Пример: измерение ёмкости',                     'de': 'Beispiel: Kapazitätsmessung'},

    # ── Hardware — H5 ───────────────────────────────────────────────────────
    'doc.hw.h5.module':            {'es': 'ADMX2001B - Módulo Analizador de Impedancia', 'en': 'ADMX2001B - Impedance Analyzer Module', 'pt': 'ADMX2001B - Módulo Analisador de Impedância', 'zh': 'ADMX2001B - 阻抗分析仪模块',    'ru': 'ADMX2001B — модуль анализатора импеданса',      'de': 'ADMX2001B – Impedanzanalyse-Modul'},
    'doc.hw.h5.eval_board':        {'es': 'EVAL-ADMX2001EBZ - Placa de Evaluación',     'en': 'EVAL-ADMX2001EBZ - Evaluation Board',  'pt': 'EVAL-ADMX2001EBZ - Placa de Avaliação',      'zh': 'EVAL-ADMX2001EBZ - 评估板',       'ru': 'EVAL-ADMX2001EBZ — плата разработки',           'de': 'EVAL-ADMX2001EBZ – Evaluierungsplatine'},
    'doc.hw.h5.terminals':         {'es': 'Descripción de Terminales',                  'en': 'Terminal Description',                 'pt': 'Descrição dos Terminais',                    'zh': '端子说明',                        'ru': 'Описание выводов',                              'de': 'Terminal-Beschreibung'},
    'doc.hw.h5.selftest':          {'es': 'Funcionalidad de Self-Test',                 'en': 'Self-Test Functionality',              'pt': 'Funcionalidade de Self-Test',                'zh': '自检功能',                        'ru': 'Функция самотестирования',                      'de': 'Self-Test-Funktionalität'},
    'doc.hw.h5.switches':          {'es': 'Configuración de Switches',                  'en': 'Switch Configuration',                 'pt': 'Configuração de Switches',                   'zh': '开关配置',                        'ru': 'Настройка переключателей',                      'de': 'Schalter-Konfiguration'},

    # ── Software — H5 ───────────────────────────────────────────────────────
    'doc.sw.h5.architecture':      {'es': 'Arquitectura de ZORIA',                 'en': 'ZORIA Architecture',                      'pt': 'Arquitetura do ZORIA',                    'zh': 'ZORIA 架构',                       'ru': 'Архитектура ZORIA',                             'de': 'ZORIA-Architektur'},
    'doc.sw.h5.library':           {'es': 'Biblioteca Python - lib/admx2001.py',   'en': 'Python Library - lib/admx2001.py',        'pt': 'Biblioteca Python - lib/admx2001.py',     'zh': 'Python 库 - lib/admx2001.py',      'ru': 'Библиотека Python — lib/admx2001.py',           'de': 'Python-Bibliothek – lib/admx2001.py'},
    'doc.sw.h5.code_examples':     {'es': 'Ejemplos de Código Python',             'en': 'Python Code Examples',                    'pt': 'Exemplos de Código Python',               'zh': 'Python 代码示例',                  'ru': 'Примеры кода Python',                           'de': 'Python-Code-Beispiele'},
    'doc.sw.h5.dashboard':         {'es': 'Uso del Dashboard de Medición',      'en': 'Measurement Dashboard Usage',          'pt': 'Uso do Dashboard de Medição',          'zh': '测量仪表板使用',                'ru': 'Работа с дашбордом измерений',               'de': 'Dashboard-Nutzung'},
    'doc.sw.h5.simulator':         {'es': 'Simulador de Circuitos RLC',         'en': 'RLC Circuit Simulator',                'pt': 'Simulador de Circuitos RLC',           'zh': 'RLC 电路仿真器',               'ru': 'Симулятор RLC-цепей',                       'de': 'RLC-Schaltungssimulator'},
    'doc.sw.h5.use_cases':         {'es': 'Casos de Uso',                          'en': 'Use Cases',                               'pt': 'Casos de Uso',                            'zh': '应用案例',                         'ru': 'Варианты использования',                        'de': 'Anwendungsfälle'},
    'doc.sw.h5.shortcuts':         {'es': 'Atajos de Teclado',                     'en': 'Keyboard Shortcuts',                      'pt': 'Atalhos de Teclado',                      'zh': '键盘快捷键',                       'ru': 'Горячие клавиши',                               'de': 'Tastaturkürzel'},
    # Software H6
    'doc.sw.h6.hw_layer':          {'es': '1. Capa de Hardware',                   'en': '1. Hardware Layer',                       'pt': '1. Camada de Hardware',                   'zh': '1. 硬件层',                        'ru': '1. Аппаратный уровень',                         'de': '1. Hardware-Schicht'},
    'doc.sw.h6.backend':           {'es': '2. Backend (Python)',                   'en': '2. Backend (Python)',                     'pt': '2. Backend (Python)',                     'zh': '2. 后端 (Python)',                 'ru': '2. Бэкенд (Python)',                            'de': '2. Backend (Python)'},
    'doc.sw.h6.frontend':          {'es': '3. Frontend (Dash-SPA)',                'en': '3. Frontend (Dash-SPA)',                  'pt': '3. Frontend (Dash-SPA)',                  'zh': '3. 前端 (Dash-SPA)',               'ru': '3. Фронтенд (Dash-SPA)',                        'de': '3. Frontend (Dash-SPA)'},
    'doc.sw.h6.connection':        {'es': 'Conexión y Comunicación:',              'en': 'Connection and Communication:',           'pt': 'Conexão e Comunicação:',                  'zh': '连接与通信：',                     'ru': 'Подключение и связь:',                          'de': 'Verbindung und Kommunikation:'},
    'doc.sw.h6.measurement_config':{'es': 'Configuración de Medición:',            'en': 'Measurement Configuration:',              'pt': 'Configuração de Medição:',                'zh': '测量配置：',                       'ru': 'Настройка измерений:',                          'de': 'Messkonfiguration:'},
    'doc.sw.h6.gain_control':      {'es': 'Control de Ganancia:',                  'en': 'Gain Control:',                           'pt': 'Controle de Ganho:',                      'zh': '增益控制：',                       'ru': 'Управление усилением:',                         'de': 'Verstärkersteuerung:'},
    'doc.sw.h6.measurements':      {'es': 'Mediciones:',                           'en': 'Measurements:',                           'pt': 'Medições:',                               'zh': '测量：',                           'ru': 'Измерения:',                                    'de': 'Messungen:'},
    'doc.sw.h6.sweeps':            {'es': 'Barridos:',                             'en': 'Sweeps:',                                 'pt': 'Varreduras:',                             'zh': '扫描：',                           'ru': 'Развёртки:',                                    'de': 'Sweeps:'},
    'doc.sw.h6.utilities':         {'es': 'Utilidades:',                           'en': 'Utilities:',                              'pt': 'Utilitários:',                            'zh': '实用工具：',                       'ru': 'Утилиты:',                                      'de': 'Hilfsprogramme:'},
    'doc.sw.h6.ex1_simple':        {'es': '1. Conexión y Medición Simple:',        'en': '1. Simple Connection and Measurement:',   'pt': '1. Conexão e Medição Simples:',           'zh': '1. 简单连接与测量：',              'ru': '1. Простое подключение и измерение:',           'de': '1. Einfache Verbindung und Messung:'},
    'doc.sw.h6.ex2_sweep':         {'es': '2. Barrido de Frecuencia Logarítmico:', 'en': '2. Logarithmic Frequency Sweep:',         'pt': '2. Varredura de Frequência Logarítmica:', 'zh': '2. 对数频率扫描：',               'ru': '2. Логарифмическая развёртка частоты:',         'de': '2. Logarithmischer Frequenz-Sweep:'},
    'doc.sw.h6.ex3_rlc':           {'es': '3. Uso del Simulador RLC:',             'en': '3. RLC Simulator Usage:',                 'pt': '3. Uso do Simulador RLC:',                'zh': '3. RLC 仿真器使用：',              'ru': '3. Использование симулятора RLC:',              'de': '3. RLC-Simulator-Nutzung:'},
    'doc.sw.h6.db1_connect':       {'es': '1. Conexión al Dispositivo',            'en': '1. Device Connection',                    'pt': '1. Conexão ao Dispositivo',               'zh': '1. 设备连接',                      'ru': '1. Подключение к устройству',                   'de': '1. Geräteanschluss'},
    'doc.sw.h6.db2_single':        {'es': '2. Medición Simple (Punto Único)',      'en': '2. Single Measurement (Point)',           'pt': '2. Medição Simples (Ponto Único)',         'zh': '2. 单点测量',                      'ru': '2. Одиночное измерение',                        'de': '2. Einzelmessung'},
    'doc.sw.h6.db3_sweep':         {'es': '3. Barrido de Frecuencia',              'en': '3. Frequency Sweep',                      'pt': '3. Varredura de Frequência',              'zh': '3. 频率扫描',                      'ru': '3. Частотная развёртка',                        'de': '3. Frequenz-Sweep'},
    'doc.sw.h6.db4_graphs':        {'es': '4. Gráficos Científicos en Tiempo Real','en': '4. Real-Time Scientific Graphs',          'pt': '4. Gráficos Científicos em Tempo Real',   'zh': '4. 实时科学图形',                  'ru': '4. Научные графики в реальном времени',         'de': '4. Echtzeit-Wissenschaftsgrafiken'},
    'doc.sw.h6.db5_export':        {'es': '5. Exportación de Datos',               'en': '5. Data Export',                          'pt': '5. Exportação de Dados',                  'zh': '5. 数据导出',                      'ru': '5. Экспорт данных',                             'de': '5. Datenexport'},
    'doc.sw.h6.db6_cli':           {'es': '6. Terminal CLI Integrada',             'en': '6. Integrated CLI Terminal',              'pt': '6. Terminal CLI Integrado',               'zh': '6. 集成 CLI 终端',                 'ru': '6. Встроенный CLI-терминал',                    'de': '6. Integriertes CLI-Terminal'},
    'doc.sw.h6.db7_adv':           {'es': 'Características Avanzadas',          'en': 'Advanced Features',                    'pt': 'Recursos Avançados',                   'zh': '高级功能',                      'ru': 'Расширенные функции',                        'de': 'Erweiterte Funktionen'},
    'doc.sw.h6.sim1_usage':        {'es': 'Uso del Simulador',                     'en': 'Simulator Usage',                         'pt': 'Uso do Simulador',                        'zh': '仿真器使用',                       'ru': 'Использование симулятора',                      'de': 'Simulator-Nutzung'},
    'doc.sw.h6.sim2_circuits':     {'es': 'Circuitos Disponibles',                 'en': 'Available Circuits',                      'pt': 'Circuitos Disponíveis',                   'zh': '可用电路',                         'ru': 'Доступные схемы',                               'de': 'Verfügbare Schaltungen'},
    'doc.sw.h6.sim3_apps':         {'es': 'Aplicaciones del Simulador',            'en': 'Simulator Applications',                  'pt': 'Aplicações do Simulador',                 'zh': '仿真器应用',                       'ru': 'Применение симулятора',                         'de': 'Simulator-Anwendungen'},
    'doc.sw.h6.uc1':               {'es': '1. Caracterización de Resonadores RLC', 'en': '1. RLC Resonator Characterization',       'pt': '1. Caracterização de Ressonadores RLC',   'zh': '1. RLC 谐振器表征',               'ru': '1. Характеристика RLC-резонаторов',             'de': '1. RLC-Resonator-Charakterisierung'},
    'doc.sw.h6.uc2':               {'es': '2. Análisis de Baterías (EIS)',         'en': '2. Battery Analysis (EIS)',               'pt': '2. Análise de Baterias (EIS)',             'zh': '2. 电池分析 (EIS)',                'ru': '2. Анализ аккумуляторов (EIS)',                 'de': '2. Batterieanalyse (EIS)'},
    'doc.sw.h6.uc3':               {'es': '3. Caracterización de Materiales',      'en': '3. Material Characterization',            'pt': '3. Caracterização de Materiais',          'zh': '3. 材料表征',                      'ru': '3. Характеристика материалов',                  'de': '3. Materialcharakterisierung'},
    'doc.sw.h6.uc4':               {'es': '4. Diseño de Filtros y Redes de Acoplamiento', 'en': '4. Filter and Matching Network Design', 'pt': '4. Design de Filtros e Redes de Acoplamento', 'zh': '4. 滤波器和匹配网络设计', 'ru': '4. Проектирование фильтров и согласующих сетей', 'de': '4. Filter- und Anpassungsnetzwerk-Design'},
    'doc.sw.h6.uc5':               {'es': '5. Desarrollo de Sensores',             'en': '5. Sensor Development',                   'pt': '5. Desenvolvimento de Sensores',          'zh': '5. 传感器开发',                    'ru': '5. Разработка датчиков',                        'de': '5. Sensorentwicklung'},

    # ── Calibración — H4/H5/H6 ──────────────────────────────────────────────
    'doc.cal.h4.wizard':           {'es': 'Wizard de Calibración Automatizado en ZORIA', 'en': 'Automated Calibration Wizard in ZORIA', 'pt': 'Wizard de Calibração Automatizado no ZORIA', 'zh': 'ZORIA 自动校准向导', 'ru': 'Мастер автоматической калибровки в ZORIA', 'de': 'Automatischer Kalibrierungsassistent in ZORIA'},
    'doc.cal.h4.manual_cli':       {'es': 'Calibración Manual por CLI',         'en': 'Manual Calibration via CLI',           'pt': 'Calibração Manual por CLI',            'zh': '通过 CLI 手动校准',             'ru': 'Ручная калибровка через CLI',                'de': 'Manuelle Kalibrierung über CLI'},
    'doc.cal.h5.configurations':   {'es': 'Configuraciones de Calibración',        'en': 'Calibration Configurations',              'pt': 'Configurações de Calibração',             'zh': '校准配置',                         'ru': 'Конфигурации калибровки',                       'de': 'Kalibrierungskonfigurationen'},
    'doc.cal.h5.preparation':      {'es': 'Preparación para Calibración',          'en': 'Calibration Preparation',                 'pt': 'Preparação para Calibração',              'zh': '校准准备',                         'ru': 'Подготовка к калибровке',                       'de': 'Kalibrierungsvorbereitung'},
    'doc.cal.h5.step_by_step':     {'es': 'Procedimiento Paso a Paso',             'en': 'Step-by-Step Procedure',                  'pt': 'Procedimento Passo a Passo',              'zh': '逐步流程',                         'ru': 'Пошаговая процедура',                           'de': 'Schritt-für-Schritt-Verfahren'},
    'doc.cal.h5.cli_commands':     {'es': 'Comandos de Calibración en Terminal', 'en': 'Terminal Calibration Commands',           'pt': 'Comandos de Calibração no Terminal',      'zh': '终端校准命令',                     'ru': 'Команды калибровки в терминале',                'de': 'Kalibrierungsbefehle im Terminal'},
    'doc.cal.h5.save_nvm':         {'es': 'Guardar en Memoria No Volátil',         'en': 'Save to Non-Volatile Memory',             'pt': 'Salvar na Memória Não Volátil',           'zh': '保存到非易失性存储器',             'ru': 'Сохранение в энергонезависимой памяти',         'de': 'In nichtflüchtigem Speicher sichern'},
    'doc.cal.h5.complete_example': {'es': 'Ejemplo Completo de Calibración',       'en': 'Complete Calibration Example',            'pt': 'Exemplo Completo de Calibração',          'zh': '完整校准示例',                     'ru': 'Полный пример калибровки',                      'de': 'Vollständiges Kalibrierungsbeispiel'},
    'doc.cal.h5.freq_cal':         {'es': 'Calibración sobre Frecuencia',          'en': 'Frequency Calibration',                   'pt': 'Calibração de Frequência',                'zh': '频率校准',                         'ru': 'Частотная калибровка',                          'de': 'Frequenzkalibrierung'},
    'doc.cal.h5.preloaded':        {'es': 'Conjuntos de Calibración Precargados',  'en': 'Preloaded Calibration Sets',              'pt': 'Conjuntos de Calibração Pré-carregados',  'zh': '预加载校准集',                     'ru': 'Предзагруженные наборы калибровки',             'de': 'Vorgeladene Kalibrierungssätze'},
    'doc.cal.h6.wizard_access':    {'es': 'Acceso al Wizard',                   'en': 'Wizard Access',                        'pt': 'Acesso ao Wizard',                     'zh': '向导入口',                      'ru': 'Доступ к мастеру',                           'de': 'Assistent aufrufen'},
    'doc.cal.h6.wizard_steps':     {'es': 'Pasos del Wizard de Calibración',    'en': 'Calibration Wizard Steps',             'pt': 'Passos do Wizard de Calibração',       'zh': '校准向导步骤',                  'ru': 'Шаги мастера калибровки',                    'de': 'Kalibrierungsassistent-Schritte'},
    'doc.cal.h6.wizard_adv':       {'es': 'Ventajas del Wizard Automatizado',   'en': 'Automated Wizard Advantages',          'pt': 'Vantagens do Wizard Automatizado',     'zh': '自动向导优势',                  'ru': 'Преимущества автоматического мастера',       'de': 'Vorteile des automatischen Assistenten'},
    'doc.cal.h6.prep':             {'es': 'Preparación para Calibración',          'en': 'Calibration Preparation',                 'pt': 'Preparação para Calibração',              'zh': '校准准备',                         'ru': 'Подготовка к калибровке',                       'de': 'Kalibrierungsvorbereitung'},
    'doc.cal.h6.osl_cmds':         {'es': 'Comandos de Calibración OSL',           'en': 'OSL Calibration Commands',                'pt': 'Comandos de Calibração OSL',              'zh': 'OSL 校准命令',                     'ru': 'Команды калибровки OSL',                        'de': 'OSL-Kalibrierungsbefehle'},
    'doc.cal.h6.additional_cmds':  {'es': 'Comandos Adicionales de Calibración',   'en': 'Additional Calibration Commands',         'pt': 'Comandos Adicionais de Calibração',       'zh': '附加校准命令',                     'ru': 'Дополнительные команды калибровки',             'de': 'Weitere Kalibrierungsbefehle'},
    'doc.cal.h6.terminal_example': {'es': 'Ejemplo Completo de Calibración en Terminal', 'en': 'Complete Terminal Calibration Example', 'pt': 'Exemplo Completo de Calibração no Terminal', 'zh': '终端完整校准示例', 'ru': 'Полный пример калибровки в терминале',          'de': 'Vollständiges Kalibrierungsbeispiel im Terminal'},
    'doc.cal.h6.open':             {'es': 'Calibración OPEN',                      'en': 'OPEN Calibration',                        'pt': 'Calibração OPEN',                         'zh': 'OPEN 校准',                        'ru': 'Калибровка OPEN',                               'de': 'OPEN-Kalibrierung'},
    'doc.cal.h6.short':            {'es': 'Calibración SHORT',                     'en': 'SHORT Calibration',                       'pt': 'Calibração SHORT',                        'zh': 'SHORT 校准',                       'ru': 'Калибровка SHORT',                              'de': 'SHORT-Kalibrierung'},
    'doc.cal.h6.load':             {'es': 'Calibración LOAD',                      'en': 'LOAD Calibration',                        'pt': 'Calibração LOAD',                         'zh': 'LOAD 校准',                        'ru': 'Калибровка LOAD',                               'de': 'LOAD-Kalibrierung'},
    'doc.cal.h6.additional_cal':   {'es': 'Comandos Adicionales:',                 'en': 'Additional Commands:',                    'pt': 'Comandos Adicionais:',                    'zh': '附加命令：',                       'ru': 'Дополнительные команды:',                       'de': 'Zusätzliche Befehle:'},

    # ── CLI — H5/H6 ─────────────────────────────────────────────────────────
    'doc.cli.h5.display_modes':    {'es': 'Modos de Display de Medición',          'en': 'Measurement Display Modes',               'pt': 'Modos de Display de Medição',             'zh': '测量显示模式',                     'ru': 'Режимы отображения измерений',                  'de': 'Mess-Anzeigemodi'},
    'doc.cli.h5.gain':             {'es': 'Selección de Ganancia y Rango',         'en': 'Gain and Range Selection',                'pt': 'Seleção de Ganho e Faixa',                'zh': '增益和量程选择',                   'ru': 'Выбор усиления и диапазона',                    'de': 'Verstärkungs- und Bereichsauswahl'},
    'doc.cli.h5.basic_commands':   {'es': 'Comandos Básicos',                      'en': 'Basic Commands',                          'pt': 'Comandos Básicos',                        'zh': '基本命令',                         'ru': 'Основные команды',                              'de': 'Grundbefehle'},
    'doc.cli.h5.sweeps':           {'es': 'Barridos Paramétricos (Sweeps)',        'en': 'Parametric Sweeps',                       'pt': 'Varreduras Paramétricas (Sweeps)',         'zh': '参数扫描 (Sweeps)',                'ru': 'Параметрические развёртки',                     'de': 'Parametrische Sweeps'},
    'doc.cli.h5.example':          {'es': 'Ejemplo de Uso Completo',               'en': 'Complete Usage Example',                  'pt': 'Exemplo de Uso Completo',                 'zh': '完整使用示例',                     'ru': 'Полный пример использования',                   'de': 'Vollständiges Verwendungsbeispiel'},
    'doc.cli.h6.current_gain':     {'es': 'Ganancias de Corriente (Ch1)',          'en': 'Current Gains (Ch1)',                     'pt': 'Ganhos de Corrente (Ch1)',                'zh': '电流增益 (Ch1)',                   'ru': 'Коэффициенты усиления тока (Ch1)',               'de': 'Stromverstärkung (Ch1)'},
    'doc.cli.h6.voltage_gain':     {'es': 'Ganancias de Voltaje (Ch0)',            'en': 'Voltage Gains (Ch0)',                     'pt': 'Ganhos de Tensão (Ch0)',                  'zh': '电压增益 (Ch0)',                   'ru': 'Коэффициенты усиления напряжения (Ch0)',         'de': 'Spannungsverstärkung (Ch0)'},
    'doc.cli.h6.impedance_ranges': {'es': 'Rangos de Impedancia Recomendados',     'en': 'Recommended Impedance Ranges',            'pt': 'Faixas de Impedância Recomendadas',       'zh': '推荐阻抗范围',                     'ru': 'Рекомендуемые диапазоны импеданса',             'de': 'Empfohlene Impedanzbereiche'},
    'doc.cli.h6.log_sweep':        {'es': 'Barrido Logarítmico:',                  'en': 'Logarithmic Sweep:',                      'pt': 'Varredura Logarítmica:',                  'zh': '对数扫描：',                       'ru': 'Логарифмическая развёртка:',                    'de': 'Logarithmischer Sweep:'},

    # ── Firmware — H5/H6 ────────────────────────────────────────────────────
    'doc.fw.h5.versions':          {'es': 'Versiones de Firmware Disponibles',     'en': 'Available Firmware Versions',             'pt': 'Versões de Firmware Disponíveis',         'zh': '可用固件版本',                     'ru': 'Доступные версии прошивки',                     'de': 'Verfügbare Firmware-Versionen'},
    'doc.fw.h5.requirements':      {'es': 'Equipo y Software Requerido',           'en': 'Required Equipment and Software',         'pt': 'Equipamento e Software Necessários',      'zh': '所需设备和软件',                   'ru': 'Необходимое оборудование и ПО',                 'de': 'Erforderliche Ausrüstung und Software'},
    'doc.fw.h5.python_method':     {'es': 'Método de Actualización con Script Python', 'en': 'Python Script Update Method',         'pt': 'Método de Atualização com Script Python', 'zh': 'Python 脚本更新方法',             'ru': 'Метод обновления через Python-скрипт',          'de': 'Update-Methode mit Python-Skript'},
    'doc.fw.h5.manual':            {'es': 'Procedimiento Manual de Actualización', 'en': 'Manual Update Procedure',                 'pt': 'Procedimento Manual de Atualização',      'zh': '手动更新程序',                     'ru': 'Ручная процедура обновления',                   'de': 'Manuelles Update-Verfahren'},
    'doc.fw.h5.get_files':         {'es': 'Cómo Obtener Archivos de Firmware',    'en': 'How to Get Firmware Files',               'pt': 'Como Obter Arquivos de Firmware',         'zh': '如何获取固件文件',                 'ru': 'Как получить файлы прошивки',                   'de': 'Firmware-Dateien erhalten'},
    'doc.fw.h6.hardware':          {'es': 'Hardware:',                             'en': 'Hardware:',                               'pt': 'Hardware:',                               'zh': '硬件：',                           'ru': 'Оборудование:',                                 'de': 'Hardware:'},
    'doc.fw.h6.software':          {'es': 'Software:',                             'en': 'Software:',                               'pt': 'Software:',                               'zh': '软件：',                           'ru': 'ПО:',                                           'de': 'Software:'},
    'doc.fw.h6.step1_download':    {'es': 'Descargar Firmware',                    'en': 'Download Firmware',                       'pt': 'Baixar Firmware',                         'zh': '下载固件',                         'ru': 'Загрузить прошивку',                            'de': 'Firmware herunterladen'},
    'doc.fw.h6.step2_install':     {'es': 'Instalar Software',                     'en': 'Install Software',                        'pt': 'Instalar Software',                       'zh': '安装软件',                         'ru': 'Установить ПО',                                 'de': 'Software installieren'},
    'doc.fw.h6.step3_connect':     {'es': 'Conexión de Hardware',                  'en': 'Hardware Connection',                     'pt': 'Conexão de Hardware',                     'zh': '硬件连接',                         'ru': 'Подключение оборудования',                      'de': 'Hardware-Verbindung'},
    'doc.fw.h6.step4_program':     {'es': 'Programación',                          'en': 'Programming',                             'pt': 'Programação',                             'zh': '编程烧录',                         'ru': 'Программирование',                              'de': 'Programmierung'},
    'doc.fw.h6.step5_verify':      {'es': 'Verificación',                          'en': 'Verification',                            'pt': 'Verificação',                             'zh': '验证',                             'ru': 'Проверка',                                      'de': 'Verifikation'},

    # ── Overview — H4 ────────────────────────────────────────────────────────
    'doc.ov.h4.capabilities':      {'es': 'Capacidades principales',               'en': 'Main Capabilities',                       'pt': 'Capacidades Principais',                  'zh': '主要功能',                         'ru': 'Основные возможности',                          'de': 'Hauptfunktionen'},
    'doc.ov.h4.benefits':          {'es': 'Beneficios de usar ZORIA',              'en': 'Benefits of Using ZORIA',                 'pt': 'Benefícios de usar ZORIA',                'zh': '使用 ZORIA 的好处',                'ru': 'Преимущества использования ZORIA',              'de': 'Vorteile von ZORIA'},
    'doc.ov.h4.limitations':       {'es': 'Limitaciones actuales',                 'en': 'Current Limitations',                     'pt': 'Limitações Atuais',                       'zh': '当前限制',                         'ru': 'Текущие ограничения',                           'de': 'Aktuelle Einschränkungen'},

    # ── Contribuir — H4 ──────────────────────────────────────────────────────
    'doc.contrib.h4.conduct':      {'es': 'Código de conducta',                    'en': 'Code of Conduct',                         'pt': 'Código de Conduta',                       'zh': '行为准则',                         'ru': 'Кодекс поведения',                              'de': 'Verhaltenskodex'},
    'doc.contrib.h4.ways':         {'es': 'Formas de contribuir',                  'en': 'Ways to Contribute',                      'pt': 'Formas de Contribuir',                    'zh': '贡献方式',                         'ru': 'Способы участия',                               'de': 'Beitragsarten'},
    'doc.contrib.h4.setup':        {'es': 'Configurar el entorno de desarrollo',   'en': 'Set Up Development Environment',          'pt': 'Configurar o Ambiente de Desenvolvimento','zh': '配置开发环境',                     'ru': 'Настройка среды разработки',                    'de': 'Entwicklungsumgebung einrichten'},
    'doc.contrib.h4.style':        {'es': 'Guía de estilo de código',              'en': 'Code Style Guide',                        'pt': 'Guia de Estilo de Código',                'zh': '代码风格指南',                     'ru': 'Руководство по стилю кода',                     'de': 'Code-Stil-Leitfaden'},
    'doc.contrib.h4.pr':           {'es': 'Proceso de Pull Request',               'en': 'Pull Request Process',                    'pt': 'Processo de Pull Request',                'zh': 'Pull Request 流程',                'ru': 'Процесс Pull Request',                          'de': 'Pull-Request-Prozess'},
    'doc.contrib.h4.commits':      {'es': 'Convención de commits (Conventional Commits)', 'en': 'Commit Convention (Conventional Commits)', 'pt': 'Convenção de Commits (Conventional Commits)', 'zh': '提交规范', 'ru': 'Соглашение о коммитах', 'de': 'Commit-Konvention'},
    'doc.contrib.h4.tests':        {'es': 'Tests',                                 'en': 'Tests',                                   'pt': 'Testes',                                  'zh': '测试',                             'ru': 'Тесты',                                         'de': 'Tests'},
    'doc.contrib.h4.structure':    {'es': 'Estructura del repositorio',            'en': 'Repository Structure',                    'pt': 'Estrutura do Repositório',                'zh': '仓库结构',                         'ru': 'Структура репозитория',                         'de': 'Repository-Struktur'},
    'doc.contrib.h4.contact':      {'es': 'Contacto y comunidad',                  'en': 'Contact and Community',                   'pt': 'Contato e Comunidade',                    'zh': '联系与社区',                       'ru': 'Контакты и сообщество',                         'de': 'Kontakt und Community'},

    # ── Chart axis/trace labels ────────────────────────────────────────────────────
    'chart.freq_hz':           {'es': 'Frecuencia (Hz)',   'en': 'Frequency (Hz)',  'pt': 'Frequência (Hz)', 'zh': '频率 (Hz)',   'ru': 'Частота (Гц)',   'de': 'Frequenz (Hz)'},
    'chart.trigger_num':       {'es': 'Trigger #',         'en': 'Trigger #',      'pt': 'Trigger #',       'zh': '触发 #',      'ru': 'Триггер #',     'de': 'Trigger #'},
    'chart.z_mag_db':          {'es': '|Z| (dB)',          'en': '|Z| (dB)',       'pt': '|Z| (dB)',        'zh': '|Z| (dB)',    'ru': '|Z| (дБ)',      'de': '|Z| (dB)'},
    'chart.phase_deg':         {'es': 'Fase (°)',          'en': 'Phase (°)',      'pt': 'Fase (°)',         'zh': '相位 (°)',    'ru': 'Фаза (°)',      'de': 'Phase (°)'},
    'chart.z_real_ohm':       {'es': "Z' (Ω)",            'en': "Z' (Ω)",         'pt': "Z' (Ω)",           'zh': "Z' (Ω)",      'ru': "Z' (Ом)",       'de': "Z' (Ω)"},
    'chart.z_imag_neg_ohm':   {'es': "-Z'' (Ω)",          'en': "-Z'' (Ω)",      'pt': "-Z'' (Ω)",         'zh': "-Z'' (Ω)",    'ru': "-Z'' (Ом)",     'de': "-Z'' (Ω)"},
    'chart.log10f_hz':         {'es': 'log₁₀(f) [Hz]',    'en': 'log₁₀(f) [Hz]', 'pt': 'log₁₀(f) [Hz]',    'zh': 'log₁₀(f) [Hz]', 'ru': 'log₁₀(f) [Гц]', 'de': 'log₁₀(f) [Hz]'},
    'chart.impedance':         {'es': 'Impedancia',        'en': 'Impedance',      'pt': 'Impedância',       'zh': '阻抗',        'ru': 'Импеданс',      'de': 'Impedanz'},
    'chart.bode_title':       {'es': 'Diagrama de Bode',  'en': 'Bode Plot',      'pt': 'Diagrama de Bode', 'zh': '波特图',      'ru': 'Диаграмма Боде', 'de': 'Bode-Diagramm'},
    'chart.nyquist_title':    {'es': 'Diagrama de Nyquist','en': 'Nyquist Plot',   'pt': 'Diagrama de Nyquist','zh': '奈奎斯特图','ru': 'График Найквиста','de': 'Nyquist-Diagramm'},
    'chart.trigger_label':    {'es': 'Trigger {n}',       'en': 'Trigger {n}',    'pt': 'Trigger {n}',      'zh': '触发 {n}',    'ru': 'Триггер {n}',   'de': 'Trigger {n}'},
    'chart.trigger_phase':    {'es': 'Trigger {n} fase',  'en': 'Trigger {n} phase', 'pt': 'Trigger {n} fase', 'zh': '触发 {n} 相位', 'ru': 'Триггер {n} фаза', 'de': 'Trigger {n} Phase'},

    # ── Chart hover templates ──────────────────────────────────────────────────────
    'chart.hover_freq':        {'es': 'Frecuencia',        'en': 'Frequency',      'pt': 'Frequência',       'zh': '频率',        'ru': 'Частота',       'de': 'Frequenz'},
    'chart.hover_z_mag':      {'es': '|Z|',               'en': '|Z|',            'pt': '|Z|',              'zh': '|Z|',         'ru': '|Z|',           'de': '|Z|'},
    'chart.hover_phase':      {'es': 'Fase',              'en': 'Phase',          'pt': 'Fase',             'zh': '相位',        'ru': 'Фаза',          'de': 'Phase'},
    'chart.hover_trigger':    {'es': 'Trigger',            'en': 'Trigger',        'pt': 'Trigger',          'zh': '触发',        'ru': 'Триггер',       'de': 'Trigger'},
    'chart.hover_fixed_freq': {'es': 'Frecuencia fija',   'en': 'Fixed frequency', 'pt': 'Frequência fixa',  'zh': '固定频率',    'ru': 'Фиксированная частота', 'de': 'Feste Frequenz'},
    'chart.hover_z_real':     {'es': "Z'",                'en': "Z'",             'pt': "Z'",               'zh': "Z'",          'ru': "Z'",            'de': "Z'"},
    'chart.hover_z_imag_neg': {'es': "-Z''",              'en': "-Z''",          'pt': "-Z''",             'zh': "-Z''",         'ru': "-Z''",          'de': "-Z''"},

    # ── Sweep scale labels ────────────────────────────────────────────────────────
    'dash.scale_log':          {'es': 'Log',              'en': 'Log',            'pt': 'Log',              'zh': '对数',        'ru': 'Лог.',          'de': 'Log'},
    'dash.scale_linear':       {'es': 'Lineal',           'en': 'Linear',         'pt': 'Linear',           'zh': '线性',        'ru': 'Лин.',          'de': 'Linear'},

    # ── Connection status texts ────────────────────────────────────────────────────
    'conn.connected_check':    {'es': 'Conectado',       'en': 'Connected',    'pt': 'Conectado',      'zh': '已连接',    'ru': 'Подключено',   'de': 'Verbunden'},
    'conn.not_detected_warn':  {'es': 'No detectado',   'en': 'Not detected', 'pt': 'Não detectado',  'zh': '未检测到',  'ru': 'Не обнаружен','de': 'Nicht erkannt'},
    'conn.no_ttl232r':         {'es': 'No se detectó USB TTL232R-3V3', 'en': 'USB TTL232R-3V3 not detected', 'pt': 'USB TTL232R-3V3 não detectado', 'zh': '未检测到 USB TTL232R-3V3', 'ru': 'USB TTL232R-3V3 не обнаружен', 'de': 'USB TTL232R-3V3 nicht erkannt'},

    # ── Ventana de conexión ───────────────────────────────────────────────
    'conn.open_failed': {'es': 'no se pudo abrir el puerto', 'en': 'could not open port', 'pt': 'não foi possível abrir a porta', 'zh': '无法打开端口', 'ru': 'не удалось открыть порт', 'de': 'Port konnte nicht geöffnet werden'},

    # ── Nombres de circuitos del simulador (por término en español) ────────
    'circuit.real_header': {'es': 'CIRCUITOS REALES (CON PARÁSITOS)', 'en': 'REAL CIRCUITS (WITH PARASITICS)', 'pt': 'CIRCUITOS REAIS (COM PARASITAS)', 'zh': '实际电路（含寄生参数）', 'ru': 'РЕАЛЬНЫЕ ЦЕПИ (С ПАРАЗИТНЫМИ ЭЛЕМЕНТАМИ)', 'de': 'REALE SCHALTUNGEN (MIT PARASITEN)'},
    'circuit.ideal_header': {'es': 'CIRCUITOS IDEALES', 'en': 'IDEAL CIRCUITS', 'pt': 'CIRCUITOS IDEAIS', 'zh': '理想电路', 'ru': 'ИДЕАЛЬНЫЕ ЦЕПИ', 'de': 'IDEALE SCHALTUNGEN'},
    'circuit.single_real': {'es': 'Componentes Individuales Reales', 'en': 'Real Single Components', 'pt': 'Componentes Individuais Reais', 'zh': '实际单个元件', 'ru': 'Реальные отдельные элементы', 'de': 'Reale Einzelbauteile'},
    'circuit.single': {'es': 'Componentes Individuales', 'en': 'Single Components', 'pt': 'Componentes Individuais', 'zh': '单个元件', 'ru': 'Отдельные элементы', 'de': 'Einzelbauteile'},
    'circuit.series_real': {'es': 'en Serie Real', 'en': 'Series (real)', 'pt': 'em Série Real', 'zh': '串联（实际）', 'ru': 'последовательно (реальная)', 'de': 'in Reihe (real)'},
    'circuit.parallel_real': {'es': 'en Paralelo Real', 'en': 'Parallel (real)', 'pt': 'em Paralelo Real', 'zh': '并联（实际）', 'ru': 'параллельно (реальная)', 'de': 'parallel (real)'},
    'circuit.series': {'es': 'en Serie', 'en': 'Series', 'pt': 'em Série', 'zh': '串联', 'ru': 'последовательно', 'de': 'in Reihe'},
    'circuit.parallel': {'es': 'en Paralelo', 'en': 'Parallel', 'pt': 'em Paralelo', 'zh': '并联', 'ru': 'параллельно', 'de': 'parallel'},
    'circuit.resistor_real': {'es': 'Resistor Real', 'en': 'Real Resistor', 'pt': 'Resistor Real', 'zh': '实际电阻', 'ru': 'Реальный резистор', 'de': 'Realer Widerstand'},
    'circuit.inductor_real': {'es': 'Inductor Real', 'en': 'Real Inductor', 'pt': 'Indutor Real', 'zh': '实际电感', 'ru': 'Реальная катушка', 'de': 'Reale Spule'},
    'circuit.capacitor_real': {'es': 'Capacitor Real', 'en': 'Real Capacitor', 'pt': 'Capacitor Real', 'zh': '实际电容', 'ru': 'Реальный конденсатор', 'de': 'Realer Kondensator'},
    'circuit.resistor': {'es': 'Resistor', 'en': 'Resistor', 'pt': 'Resistor', 'zh': '电阻', 'ru': 'Резистор', 'de': 'Widerstand'},
    'circuit.inductor': {'es': 'Inductor', 'en': 'Inductor', 'pt': 'Indutor', 'zh': '电感', 'ru': 'Катушка', 'de': 'Spule'},
    'circuit.capacitor': {'es': 'Capacitor', 'en': 'Capacitor', 'pt': 'Capacitor', 'zh': '电容', 'ru': 'Конденсатор', 'de': 'Kondensator'},
    'circuit.parasitics': {'es': 'parásitos', 'en': 'parasitics', 'pt': 'parasitas', 'zh': '寄生', 'ru': 'паразитные', 'de': 'Parasiten'},
    'circuit.real_plural': {'es': 'Reales', 'en': '(real)', 'pt': 'Reais', 'zh': '（实际）', 'ru': '(реальные)', 'de': '(real)'},

    # ── Sweep completion messages with parameters ──────────────────────────────────
    'dash.sweep_completed_points': {'es': 'Barrido completado: {n} puntos', 'en': 'Sweep completed: {n} points', 'pt': 'Varredura concluída: {n} pontos', 'zh': '扫描完成：{n} 点', 'ru': 'Развёртка завершена: {n} точек', 'de': 'Sweep abgeschlossen: {n} Punkte'},
    'dash.trigger_completed':      {'es': 'Trigger completado: {n} barridos ({pts} puntos en el último)', 'en': 'Trigger completed: {n} sweeps ({pts} points in last)', 'pt': 'Trigger concluído: {n} varreduras ({pts} pontos no último)', 'zh': '触发完成：{n} 次扫描（最后一次 {pts} 点）', 'ru': 'Триггер завершён: {n} развёрток ({pts} точек в последней)', 'de': 'Trigger abgeschlossen: {n} Sweeps ({pts} Punkte im letzten)'},
    'dash.sweep_empty_title':      {'es': 'Sin datos - Ejecute un barrido', 'en': 'No data - Run a sweep', 'pt': 'Sem dados - Execute uma varredura', 'zh': '无数据 - 运行扫描', 'ru': 'Нет данных — Запустите развёртку', 'de': 'Keine Daten — Sweep starten'},
    'dash.sweep_maximized_empty':  {'es': '{title} - Sin datos disponibles', 'en': '{title} - No data available', 'pt': '{title} - Sem dados disponíveis', 'zh': '{title} - 无可用数据', 'ru': '{title} — Нет данных', 'de': '{title} - Keine Daten verfügbar'},
    'dash.starting_trigger_msg':   {'es': 'Iniciando trigger: {n} barridos sobre el rango configurado...', 'en': 'Starting trigger: {n} sweeps over configured range...', 'pt': 'Iniciando trigger: {n} varreduras sobre o intervalo configurado...', 'zh': '正在启动触发：{n}次扫描...', 'ru': 'Запуск триггера: {n} развёрток по настроенному диапазону...', 'de': 'Trigger starten: {n} Sweeps über konfigurierten Bereich...'},

    # ── CSV modal error/success messages ────────────────────────────────────────────
    'dash.csv_list_error':     {'es': 'Error al listar archivos CSV: {err}', 'en': 'Error listing CSV files: {err}', 'pt': 'Erro ao listar arquivos CSV: {err}', 'zh': '列出CSV文件错误：{err}', 'ru': 'Ошибка списка CSV-файлов: {err}', 'de': 'Fehler beim Auflisten der CSV-Dateien: {err}'},
    'dash.csv_missing_cols':   {'es': 'Columnas faltantes: {cols}', 'en': 'Missing columns: {cols}', 'pt': 'Colunas faltantes: {cols}', 'zh': '缺少列：{cols}', 'ru': 'Отсутствующие столбцы: {cols}', 'de': 'Fehlende Spalten: {cols}'},
    'dash.csv_empty':          {'es': 'El archivo CSV está vacío', 'en': 'CSV file is empty', 'pt': 'O arquivo CSV está vazio', 'zh': 'CSV文件为空', 'ru': 'CSV-файл пуст', 'de': 'CSV-Datei ist leer'},
    'dash.csv_loaded':         {'es': "Archivo '{name}' cargado exitosamente ({n} puntos). Haz clic en 'Cargar Datos' para mostrar los gráficos.", 'en': "File '{name}' loaded successfully ({n} points). Click 'Load Data' to display the charts.", 'pt': "Arquivo '{name}' carregado com sucesso ({n} pontos). Clique em 'Carregar Dados' para exibir os gráficos.", 'zh': "文件 '{name}' 加载成功（{n} 点）。点击'加载数据'显示图表。", 'ru': "Файл '{name}' загружен ({n} точек). Нажмите 'Загрузить данные' для отображения графиков.", 'de': "Datei '{name}' erfolgreich geladen ({n} Punkte). Klicken Sie auf 'Daten laden', um die Diagramme anzuzeigen."},
    'dash.csv_process_error':  {'es': 'Error al procesar archivo CSV: {err}', 'en': 'Error processing CSV file: {err}', 'pt': 'Erro ao processar arquivo CSV: {err}', 'zh': '处理CSV文件错误：{err}', 'ru': 'Ошибка обработки CSV: {err}', 'de': 'Fehler bei der CSV-Verarbeitung: {err}'},
    'dash.freq_range_error':   {'es': 'La frecuencia {which} debe estar entre {min} Hz y {max} MHz', 'en': '{which} frequency must be between {min} Hz and {max} MHz', 'pt': 'A frequência {which} deve estar entre {min} Hz e {max} MHz', 'zh': '{which}频率必须在 {min} Hz 和 {max} MHz 之间', 'ru': '{which} частота должна быть между {min} Гц и {max} МГц', 'de': '{which} Frequenz muss zwischen {min} Hz und {max} MHz liegen'},
    'dash.freq_start_label':   {'es': 'inicial', 'en': 'start', 'pt': 'inicial', 'zh': '起始', 'ru': 'начальная', 'de': 'Start'},
    'dash.freq_end_label':     {'es': 'final', 'en': 'end', 'pt': 'final', 'zh': '终止', 'ru': 'конечная', 'de': 'End'},
    'dash.error_detail':      {'es': 'Error: {err}', 'en': 'Error: {err}', 'pt': 'Erro: {err}', 'zh': '错误：{err}', 'ru': 'Ошибка: {err}', 'de': 'Fehler: {err}'},
    'dash.internal_error':     {'es': 'Error interno: {err}', 'en': 'Internal error: {err}', 'pt': 'Erro interno: {err}', 'zh': '内部错误：{err}', 'ru': 'Внутренняя ошибка: {err}', 'de': 'Interner Fehler: {err}'},

    # ── Worker messages ─────────────────────────────────────────────────────────────
    'worker.sweep_cancelled':  {'es': 'Barrido cancelado por el usuario', 'en': 'Sweep cancelled by user', 'pt': 'Varredura cancelada pelo usuário', 'zh': '扫描被用户取消', 'ru': 'Развёртка отменена пользователем', 'de': 'Sweep vom Benutzer abgebrochen'},
    'worker.trigger_min':      {'es': 'El número de triggers debe ser al menos 1', 'en': 'Trigger count must be at least 1', 'pt': 'O número de triggers deve ser pelo menos 1', 'zh': '触发次数必须至少为1', 'ru': 'Количество триггеров должно быть ≥ 1', 'de': 'Trigger-Anzahl muss mindestens 1 sein'},
    'worker.sweep_incomplete': {'es': 'Sweep incompleto en segmento {seg}: esperados {exp}, recibidos {got}', 'en': 'Incomplete sweep in segment {seg}: expected {exp}, received {got}', 'pt': 'Varredura incompleta no segmento {seg}: esperados {exp}, recebidos {got}', 'zh': '扫描段 {seg} 不完整：预期 {exp}，收到 {got}', 'ru': 'Неполная развёртка в сегменте {seg}: ожидалось {exp}, получено {got}', 'de': 'Unvollständiger Sweep in Segment {seg}: erwartet {exp}, erhalten {got}'},
}


def use_lang(lang: str) -> None:
    """
    Fija el idioma de la petición en curso: desde aquí, `t(key)` sin idioma lo usa.
    Vive en flask.g, así que cada petición (y cada pestaña) tiene el suyo.
    """
    if has_app_context():
        g.zoria_lang = lang


def _request_lang() -> str:
    return (g.get('zoria_lang') if has_app_context() else None) or DEFAULT_LANG


def t(key: str, lang: str = None) -> str:
    """
    Devuelve la traducción de `key` para el idioma `lang` (por defecto, el de la petición).
    Si el idioma no existe, cae a español.
    Si la clave no existe, devuelve la clave entre corchetes (útil para debug).
    """
    entry = TRANSLATIONS.get(key)
    if entry is None:
        return f'[{key}]'
    lang = lang or _request_lang()
    return entry.get(lang) or entry.get(DEFAULT_LANG) or f'[{key}]'


def translate_circuit(name: str) -> str:
    """Traduce un nombre de circuito del simulador sustituyendo sus términos en español."""
    for key, entry in TRANSLATIONS.items():     # van de más largo a más corto
        if key.startswith('circuit.') and entry['es'] in name:
            left, right = name.split(entry['es'], 1)
            return left + t(key) + translate_circuit(right)
    return name


def get_all_for_lang(lang: str) -> Dict[str, str]:
    """
    Devuelve un diccionario plano {key: valor} para el idioma dado.
    Útil para serializar a JSON y enviarlo al cliente.
    """
    result = {}
    for key, variants in TRANSLATIONS.items():
        result[key] = variants.get(lang) or variants.get(DEFAULT_LANG) or f'[{key}]'
    return result
