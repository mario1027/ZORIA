using System;
using System.IO;

namespace ZORIA.Launcher;

/// <summary>
/// Logger simple del launcher. Escribe a archivo en %LOCALAPPDATA%/ZORIA/logs/
/// </summary>
public static class Log
{
    private static readonly string LogDir = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "ZORIA", "logs"
    );

    private static readonly string LogFile = Path.Combine(LogDir, "launcher.log");

    static Log()
    {
        try
        {
            if (!Directory.Exists(LogDir))
                Directory.CreateDirectory(LogDir);

            // Mantener máximo 5 MB de log
            var fi = new FileInfo(LogFile);
            if (fi.Exists && fi.Length > 5 * 1024 * 1024)
            {
                var backup = LogFile + ".old";
                if (File.Exists(backup))
                    File.Delete(backup);
                File.Move(LogFile, backup);
            }
        }
        catch
        {
            // Ignorar errores de inicialización de logging
        }
    }

    private static void Write(string level, string message)
    {
        try
        {
            var line = $"{DateTime.Now:yyyy-MM-dd HH:mm:ss.fff} [{level}] {message}{Environment.NewLine}";
            File.AppendAllText(LogFile, line);
        }
        catch
        {
            // Ignorar errores de escritura
        }
    }

    public static void Info(string message) => Write("INFO", message);
    public static void Warning(string message) => Write("WARN", message);
    public static void Error(string message) => Write("ERROR", message);
    public static void Debug(string message) => Write("DEBUG", message);
}
