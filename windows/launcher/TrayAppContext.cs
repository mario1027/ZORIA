using System;
using System.Drawing;
using System.IO;
using System.Threading;
using System.Windows.Forms;

namespace ZORIA.Launcher;

/// <summary>
/// Application context que maneja el icono en bandeja del sistema
/// y todo el menú contextual.
/// </summary>
public sealed class TrayAppContext : ApplicationContext
{
    private readonly NotifyIcon _trayIcon;
    private readonly ServerProcess _server = new();
    private readonly Settings _settings = Settings.Load();
    private readonly SynchronizationContext _syncContext;
    private ToolStripMenuItem _statusItem = null!;
    private ToolStripMenuItem _startStopItem = null!;
    private ToolStripMenuItem _updateItem = null!;
    private ToolStripMenuItem _autoStartItem = null!;
    private bool _closing;

    public TrayAppContext()
    {
        _syncContext = SynchronizationContext.Current ?? new WindowsFormsSynchronizationContext();

        // Crear icono
        _trayIcon = new NotifyIcon
        {
            Icon = LoadIcon(),
            Text = "ZORIA Dashboard",
            Visible = true,
        };

        BuildContextMenu();

        _trayIcon.DoubleClick += OnOpenBrowserClick;

        // Eventos del servidor
        _server.StatusChanged += OnServerStatusChanged;

        // Auto-iniciar
        if (_settings.AutoStartServer)
        {
            _ = AutoStartAsync();
        }

        // Check de actualizaciones inicial
        if (_settings.CheckUpdatesOnStart)
        {
            _ = CheckUpdateAsync(silent: true);
        }
    }

    private void BuildContextMenu()
    {
        var menu = new ContextMenuStrip();

        _statusItem = new ToolStripMenuItem("Status: Stopped") { Enabled = false };

        _startStopItem = new ToolStripMenuItem("Iniciar servidor", null, OnStartStopClick);

        var browserItem = new ToolStripMenuItem("Abrir en navegador", null, OnOpenBrowserClick);

        _updateItem = new ToolStripMenuItem("Buscar actualizaciones...", null, OnCheckUpdateClick);

        var separator1 = new ToolStripSeparator();

        _autoStartItem = new ToolStripMenuItem("Iniciar servidor al arrancar", null, OnToggleAutoStart)
        {
            Checked = _settings.AutoStartServer,
        };

        var exitItem = new ToolStripMenuItem("Salir", null, OnExitClick);

        menu.Items.AddRange(new ToolStripItem[]
        {
            _statusItem,
            _startStopItem,
            browserItem,
            separator1,
            _updateItem,
            _autoStartItem,
            new ToolStripSeparator(),
            exitItem,
        });

        _trayIcon.ContextMenuStrip = menu;
    }

    private async System.Threading.Tasks.Task AutoStartAsync()
    {
        if (_server.Start(_settings.ServerPort))
            ShowBalloon("ZORIA", "Iniciando el servidor...", ToolTipIcon.Info);
        var ready = await _server.WaitForReadyAsync().ConfigureAwait(true);
        if (ready && _settings.AutoOpenBrowser && !_closing)
        {
            BrowserLauncher.OpenAppMode($"http://localhost:{_settings.ServerPort}", _settings.CustomBrowserPath);
        }
    }

    private void OnServerStatusChanged(ServerProcess.ServerStatus status)
    {
        PostUI(() => UpdateUI(status));
    }

    private void PostUI(Action action)
    {
        _syncContext.Post(_ => action(), null);
    }

    private void UpdateUI(ServerProcess.ServerStatus status)
    {
        switch (status)
        {
            case ServerProcess.ServerStatus.Stopped:
                _statusItem.Text = "Status: Detenido";
                _startStopItem.Text = "Iniciar servidor";
                _trayIcon.Text = "ZORIA Dashboard — Detenido";
                _trayIcon.Icon = LoadIcon();
                break;

            case ServerProcess.ServerStatus.Starting:
                _statusItem.Text = "Status: Iniciando...";
                _startStopItem.Text = "Detener";
                _trayIcon.Text = "ZORIA Dashboard — Iniciando...";
                break;

            case ServerProcess.ServerStatus.Running:
                _statusItem.Text = "Status: Ejecutando";
                _startStopItem.Text = "Detener servidor";
                _trayIcon.Text = $"ZORIA Dashboard — http://localhost:{_settings.ServerPort}";
                _trayIcon.Icon = LoadIcon(running: true);
                break;

            case ServerProcess.ServerStatus.Stopping:
                _statusItem.Text = "Status: Deteniendo...";
                _startStopItem.Enabled = false;
                break;

            case ServerProcess.ServerStatus.Error:
                _statusItem.Text = "Status: Error";
                _startStopItem.Text = "Reiniciar servidor";
                _trayIcon.Text = "ZORIA Dashboard — Error";
                _trayIcon.Icon = LoadIcon(running: false);
                break;
        }

        if (status != ServerProcess.ServerStatus.Stopping)
            _startStopItem.Enabled = true;
    }

    private async void OnStartStopClick(object? sender, EventArgs e)
    {
        if (_server.Status == ServerProcess.ServerStatus.Running ||
            _server.Status == ServerProcess.ServerStatus.Starting)
        {
            _server.Stop();
        }
        else
        {
            _server.Start(_settings.ServerPort);
            var ready = await _server.WaitForReadyAsync().ConfigureAwait(true);
            if (ready && _settings.AutoOpenBrowser)
            {
                BrowserLauncher.OpenAppMode($"http://localhost:{_settings.ServerPort}", _settings.CustomBrowserPath);
            }
        }
    }

    private void OnOpenBrowserClick(object? sender, EventArgs e)
    {
        if (_server.Status == ServerProcess.ServerStatus.Running)
        {
            BrowserLauncher.OpenAppMode($"http://localhost:{_settings.ServerPort}", _settings.CustomBrowserPath);
        }
    }

    private async void OnCheckUpdateClick(object? sender, EventArgs e)
    {
        _updateItem.Enabled = false;
        _updateItem.Text = "Buscando...";
        await CheckUpdateAsync(silent: false).ConfigureAwait(true);
        _updateItem.Enabled = true;
        _updateItem.Text = "Buscar actualizaciones...";
    }

    private async System.Threading.Tasks.Task CheckUpdateAsync(bool silent)
    {
        try
        {
            var checker = new UpdateChecker();
            var info = await checker.CheckLatestAsync().ConfigureAwait(true);

            if (info == null)
            {
                if (!silent)
                    ShowBalloon("ZORIA", "No se pudo verificar actualizaciones.", ToolTipIcon.Info);
                return;
            }

            if (info.IsNewer)
            {
                var result = MessageBox.Show(
                    $"Nueva versión disponible: {info.LatestVersion}\n\n" +
                    $"Actual: {checker.CurrentVersion}\n\n" +
                    $"¿Descargar ahora?",
                    "Actualización disponible",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Information
                );

                if (result == DialogResult.Yes)
                    checker.OpenDownloadPage(info);

                return;
            }

            if (!silent)
                ShowBalloon("ZORIA", $"Ya tienes la última versión ({checker.CurrentVersion}).", ToolTipIcon.Info);
        }
        catch (Exception ex)
        {
            Log.Warning($"Error en check de actualización: {ex.Message}");
        }
    }

    private void OnToggleAutoStart(object? sender, EventArgs e)
    {
        _settings.AutoStartServer = !_settings.AutoStartServer;
        _settings.Save();
        if (sender is ToolStripMenuItem item)
            item.Checked = _settings.AutoStartServer;
    }

    private void OnExitClick(object? sender, EventArgs e)
    {
        _closing = true;
        _trayIcon.Visible = false;
        _server.Stop();
        _server.Dispose();
        _trayIcon.Dispose();
        Application.Exit();
    }

    private void ShowBalloon(string title, string text, ToolTipIcon icon)
    {
        _trayIcon.BalloonTipTitle = title;
        _trayIcon.BalloonTipText = text;
        _trayIcon.BalloonTipIcon = icon;
        _trayIcon.ShowBalloonTip(3000);
    }

    private static Icon LoadIcon(bool running = false)
    {
        try
        {
            var baseDir = AppContext.BaseDirectory;

            var possiblePaths = new[]
            {
                Path.Combine(baseDir, "..", "..", "..", "..", "assets", "icon.ico"),
                Path.Combine(baseDir, "assets", "icon.ico"),
                Path.Combine(baseDir, "ZORIA.Server", "assets", "icon.ico"),
                Path.Combine(baseDir, "..", "assets", "icon.ico"),
            };

            foreach (var path in possiblePaths)
            {
                var full = Path.GetFullPath(path);
                if (File.Exists(full))
                    return new Icon(full);
            }
        }
        catch
        {
            // Ignorar
        }

        return SystemIcons.Application;
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _trayIcon?.Dispose();
            _server?.Dispose();
        }
        base.Dispose(disposing);
    }
}
