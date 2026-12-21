using System;
using System.Diagnostics;
using System.Linq;
using Microsoft.Win32;

namespace ZORIA.Launcher;

/// <summary>
/// Detecta el navegador instalado (Chrome o Edge) y lo abre en modo app.
/// </summary>
public static class BrowserLauncher
{
    public static void OpenAppMode(string url, string? customPath = null)
    {
        if (!string.IsNullOrEmpty(customPath))
        {
            TryLaunch(customPath, $"--app={url}");
            return;
        }

        // 1. Chrome
        var chromePath = FindBrowser(new[]
        {
            @"Google\Chrome\Application\chrome.exe",
            @"Chromium\Application\chrome.exe",
        });
        if (chromePath != null)
        {
            TryLaunch(chromePath, $"--app={url}");
            return;
        }

        // 2. Edge
        var edgePath = FindBrowser(new[]
        {
            @"Microsoft\Edge\Application\msedge.exe",
        });
        if (edgePath != null)
        {
            TryLaunch(edgePath, $"--app={url}");
            return;
        }

        // 3. Fallback: abrir con el navegador por defecto
        try
        {
            Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
        }
        catch (Exception ex)
        {
            Log.Error($"No se pudo abrir el navegador: {ex.Message}");
        }
    }

    private static string? FindBrowser(string[] relativePaths)
    {
        var programFiles = new[]
        {
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
        };

        foreach (var pf in programFiles)
        {
            foreach (var rel in relativePaths)
            {
                var full = System.IO.Path.Combine(pf, rel);
                if (System.IO.File.Exists(full))
                    return full;
            }
        }
        return null;
    }

    private static void TryLaunch(string exePath, string args)
    {
        try
        {
            Process.Start(new ProcessStartInfo(exePath, args) { UseShellExecute = false });
        }
        catch (Exception ex)
        {
            Log.Warning($"No se pudo lanzar {exePath}: {ex.Message}");
        }
    }
}
