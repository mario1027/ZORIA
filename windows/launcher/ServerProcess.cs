using System;
using System.Diagnostics;
using System.IO;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;

namespace ZORIA.Launcher;

/// <summary>
/// Gestiona el ciclo de vida del proceso servidor ZORIA (ZORIA.Server.exe).
/// </summary>
public sealed class ServerProcess : IDisposable
{
    private Process? _process;
    private readonly HttpClient _http = new() { Timeout = TimeSpan.FromSeconds(3) };
    private CancellationTokenSource _cts = new();
    private string? _serverExePath;
    private int _port;

    public event Action<ServerStatus>? StatusChanged;

    public enum ServerStatus { Stopped, Starting, Running, Stopping, Error }

    public ServerStatus Status { get; private set; } = ServerStatus.Stopped;
    public int Port => _port;

    /// <summary>
    /// Inicia el servidor ZORIA. Busca ZORIA.Server.exe en el directorio
    /// de la aplicación o en una subcarpeta 'ZORIA.Server'.
    /// </summary>
    public bool Start(int port = 8050)
    {
        if (Status == ServerStatus.Running || Status == ServerStatus.Starting)
        {
            Log.Info("Servidor ya está en ejecución");
            return true;
        }

        _port = port;

        // Buscar el ejecutable del servidor
        _serverExePath = FindServerExe();
        if (_serverExePath == null)
        {
            Log.Error("No se encontró ZORIA.Server.exe");
            SetStatus(ServerStatus.Error);
            return false;
        }

        try
        {
            var psi = new ProcessStartInfo
            {
                FileName = _serverExePath,
                Arguments = "",  // El servidor lee de env vars
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                CreateNoWindow = true,
                WorkingDirectory = GetDataDirectory(),
            };

            // Pasar configuración vía environment variables
            psi.EnvironmentVariables["PORT"] = port.ToString();
            psi.EnvironmentVariables["ZORIA_HOST"] = "localhost";
            psi.EnvironmentVariables["ZORIA_DEBUG"] = "false";
            psi.EnvironmentVariables["USE_RELOADER"] = "false";

            _process = new Process { StartInfo = psi };
            _process.OutputDataReceived += (_, e) => { if (e.Data != null) Log.Info($"[Server] {e.Data}"); };
            _process.ErrorDataReceived += (_, e) => { if (e.Data != null) Log.Warning($"[Server ERR] {e.Data}"); };
            _process.EnableRaisingEvents = true;
            _process.Exited += OnProcessExited;

            _process.Start();
            _process.BeginOutputReadLine();
            _process.BeginErrorReadLine();

            SetStatus(ServerStatus.Starting);
            Log.Info($"Servidor iniciado (PID: {_process.Id})");

            // Health check en background (uno por arranque)
            _cts.Cancel();
            _cts = new CancellationTokenSource();
            _ = MonitorHealthAsync(_cts.Token);

            return true;
        }
        catch (Exception ex)
        {
            Log.Error($"Error iniciando servidor: {ex.Message}");
            SetStatus(ServerStatus.Error);
            return false;
        }
    }

    public void Stop()
    {
        if (_process == null || _process.HasExited)
        {
            SetStatus(ServerStatus.Stopped);
            return;
        }

        SetStatus(ServerStatus.Stopping);

        try
        {
            _cts.Cancel();
            _process.Kill(entireProcessTree: true);
            if (!_process.WaitForExit(5000))
                Log.Warning("El servidor no terminó a tiempo");
        }
        catch (Exception ex)
        {
            Log.Warning($"Error deteniendo servidor: {ex.Message}");
        }

        SetStatus(ServerStatus.Stopped);
        Log.Info("Servidor detenido");
    }

    /// <summary>
    /// Espera hasta que el servidor responda o se alcance el timeout.
    /// </summary>
    public async Task<bool> WaitForReadyAsync(int timeoutMs = 30000)
    {
        var sw = Stopwatch.StartNew();
        while (sw.ElapsedMilliseconds < timeoutMs)
        {
            if (Status == ServerStatus.Error || Status == ServerStatus.Stopped)
                return false;

            if (await HealthCheckAsync().ConfigureAwait(false))
                return true;

            await Task.Delay(500).ConfigureAwait(false);
        }
        return false;
    }

    public bool IsHealthy()
    {
        try
        {
            var response = _http.GetAsync($"http://localhost:{_port}/").GetAwaiter().GetResult();
            return response.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }

    private async Task<bool> HealthCheckAsync()
    {
        try
        {
            var response = await _http.GetAsync($"http://localhost:{_port}/").ConfigureAwait(false);
            return response.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }

    private async Task MonitorHealthAsync(CancellationToken ct)
    {
        var healthy = false;
        while (!ct.IsCancellationRequested)
        {
            var isHealthy = await HealthCheckAsync().ConfigureAwait(false);

            if (isHealthy && !healthy)
            {
                healthy = true;
                SetStatus(ServerStatus.Running);
                Log.Info("Servidor listo y respondiendo");
            }
            else if (!isHealthy && healthy)
            {
                healthy = false;
                if (Status == ServerStatus.Running)
                    SetStatus(ServerStatus.Error);
            }

            try
            {
                await Task.Delay(2000, ct).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                break;
            }
        }
    }

    private void OnProcessExited(object? sender, EventArgs e)
    {
        Log.Info("Proceso del servidor terminó");
        SetStatus(ServerStatus.Stopped);
    }

    private void SetStatus(ServerStatus status)
    {
        Status = status;
        StatusChanged?.Invoke(status);
    }

    /// <summary>
    /// Carpeta de trabajo del servidor: ahí guarda data\*.csv. La de instalación
    /// (Archivos de programa) no permite escribir.
    /// </summary>
    private static string GetDataDirectory()
    {
        var dir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "ZORIA Dashboard");
        Directory.CreateDirectory(dir);
        return dir;
    }

    private static string? FindServerExe()
    {
        var baseDir = Path.GetDirectoryName(Environment.ProcessPath)!;

        // Buscar en subcarpeta ZORIA.Server/
        var subDir = Path.Combine(baseDir, "ZORIA.Server");
        var exeInSub = Path.Combine(subDir, "ZORIA.Server.exe");
        if (File.Exists(exeInSub))
            return exeInSub;

        // Buscar en el mismo directorio
        var exeLocal = Path.Combine(baseDir, "ZORIA.Server.exe");
        if (File.Exists(exeLocal))
            return exeLocal;

        // Buscar un directorio hacia arriba (debug builds)
        var parentDir = Path.GetDirectoryName(baseDir);
        if (parentDir != null)
        {
            var exeParent = Path.Combine(parentDir, "ZORIA.Server", "ZORIA.Server.exe");
            if (File.Exists(exeParent))
                return exeParent;
        }

        return null;
    }

    public void Dispose()
    {
        _cts.Cancel();
        _cts.Dispose();
        _http.Dispose();
        if (_process != null && !_process.HasExited)
        {
            try { _process.Kill(); } catch { }
        }
        _process?.Dispose();
    }
}
