using System;
using System.IO;
using System.Text.Json;

namespace ZORIA.Launcher;

/// <summary>
/// Configuración persistente del launcher.
/// Se guarda en %LOCALAPPDATA%/ZORIA/settings.json
/// </summary>
public sealed class Settings
{
    private static readonly string SettingsPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "ZORIA", "settings.json"
    );

    public bool AutoStartServer { get; set; } = true;
    public bool AutoOpenBrowser { get; set; } = true;
    public bool MinimizeToTray { get; set; } = true;
    public bool CheckUpdatesOnStart { get; set; } = true;
    public string? LastVersion { get; set; }
    public int ServerPort { get; set; } = 8050;
    public string? CustomBrowserPath { get; set; }

    public static Settings Load()
    {
        try
        {
            var dir = Path.GetDirectoryName(SettingsPath);
            if (dir != null && !Directory.Exists(dir))
                Directory.CreateDirectory(dir);

            if (File.Exists(SettingsPath))
            {
                var json = File.ReadAllText(SettingsPath);
                return JsonSerializer.Deserialize<Settings>(json) ?? new Settings();
            }
        }
        catch
        {
            // Ignorar errores de lectura, usar defaults
        }
        return new Settings();
    }

    public void Save()
    {
        try
        {
            var dir = Path.GetDirectoryName(SettingsPath);
            if (dir != null && !Directory.Exists(dir))
                Directory.CreateDirectory(dir);

            var json = JsonSerializer.Serialize(this, new JsonSerializerOptions { WriteIndented = true });
            File.WriteAllText(SettingsPath, json);
        }
        catch
        {
            // Ignorar errores de escritura
        }
    }
}
