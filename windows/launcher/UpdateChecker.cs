using System;
using System.Diagnostics;
using System.Diagnostics.CodeAnalysis;
using System.IO;
using System.Net.Http;
using System.Net.Http.Json;
using System.Reflection;
using System.Text.Json.Serialization;
using System.Threading.Tasks;

namespace ZORIA.Launcher;

/// <summary>
/// Verifica actualizaciones consultando la API de GitHub Releases.
/// Descarga el nuevo installer si hay una versión más reciente.
/// </summary>
public sealed class UpdateChecker
{
    private const string GitHubApiUrl = "https://api.github.com/repos/mario1027/ZORIA/releases/latest";
    private const string UserAgent = "ZORIA.Launcher/1.0";

    private readonly string _currentVersion;

    public UpdateChecker()
    {
        _currentVersion = Assembly.GetExecutingAssembly()
            .GetCustomAttribute<AssemblyInformationalVersionAttribute>()?
            .InformationalVersion
            .Split('+')[0] // quitar metadatos de build
            ?? "1.0.0";
    }

    /// <summary>
    /// Versión actual del launcher (para mostrar en UI).
    /// </summary>
    public string CurrentVersion => _currentVersion;

    /// <summary>
    /// Consulta GitHub y retorna la info de la última release.
    /// </summary>
    public async Task<ReleaseInfo?> CheckLatestAsync()
    {
        try
        {
            using var http = new HttpClient();
            http.DefaultRequestHeaders.Add("User-Agent", UserAgent);
            http.DefaultRequestHeaders.Add("Accept", "application/json");

            var response = await http.GetAsync(GitHubApiUrl).ConfigureAwait(false);
            if (!response.IsSuccessStatusCode)
                return null;

            var release = await response.Content.ReadFromJsonAsync<GitHubRelease>().ConfigureAwait(false);
            if (release == null || string.IsNullOrEmpty(release.TagName))
                return null;

            var version = release.TagName.TrimStart('v', 'V');

            // Comparar versiones
            if (!TryParseVersion(version, out var remoteVer) ||
                !TryParseVersion(_currentVersion, out var localVer))
                return null;

            return new ReleaseInfo
            {
                LatestVersion = version,
                IsNewer = remoteVer > localVer,
                DownloadUrl = release.HtmlUrl,
                Notes = release.Body,
            };
        }
        catch (Exception ex)
        {
            Log.Warning($"Error checkeando actualización: {ex.Message}");
            return null;
        }
    }

    /// <summary>
    /// Abre el navegador en la URL de release para descargar.
    /// </summary>
    public void OpenDownloadPage(ReleaseInfo info)
    {
        if (!string.IsNullOrEmpty(info.DownloadUrl))
        {
            try
            {
                Process.Start(new ProcessStartInfo(info.DownloadUrl) { UseShellExecute = true });
            }
            catch (Exception ex)
            {
                Log.Error($"No se pudo abrir URL de descarga: {ex.Message}");
            }
        }
    }

    private static bool TryParseVersion(string v, [NotNullWhen(true)] out Version? version)
    {
        // Limpiar prefijo 'v' y sufijos
        v = v.TrimStart('v', 'V');
        var idx = v.IndexOf('-');
        if (idx >= 0) v = v[..idx]; // quitar pre-release: "1.2.3-beta1" -> "1.2.3"
        return Version.TryParse(v, out version);
    }
}

// ── Modelos de GitHub API ─────────────────────────────────────────────────────
public sealed class ReleaseInfo
{
    public string LatestVersion { get; set; } = "";
    public bool IsNewer { get; set; }
    public string? DownloadUrl { get; set; }
    public string? Notes { get; set; }
}

internal sealed class GitHubRelease
{
    // La API de GitHub usa snake_case: sin estos nombres los campos llegan vacíos
    [JsonPropertyName("tag_name")]
    public string? TagName { get; set; }

    [JsonPropertyName("html_url")]
    public string? HtmlUrl { get; set; }

    public string? Body { get; set; }
}
