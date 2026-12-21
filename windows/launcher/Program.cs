using System;
using System.Windows.Forms;

namespace ZORIA.Launcher;

internal static class Program
{
    /// <summary>
    /// Punto de entrada principal del launcher.
    /// </summary>
    [STAThread]
    private static void Main()
    {
        Log.Info("=== ZORIA Launcher iniciado ===");

        // Asegurar solo una instancia
        using var mutex = new System.Threading.Mutex(true, "ZORIA.Launcher", out var createdNew);
        if (!createdNew)
        {
            // Ya hay otra instancia corriendo: abrir el navegador y salir sin mostrar mensaje
            Log.Info("Otra instancia detectada. Abriendo navegador a la instancia existente...");
            try
            {
                var settings = Settings.Load();
                BrowserLauncher.OpenAppMode(
                    $"http://localhost:{settings.ServerPort}",
                    settings.CustomBrowserPath
                );
            }
            catch (Exception ex)
            {
                Log.Warning($"Error abriendo navegador desde segunda instancia: {ex.Message}");
            }
            return;
        }

        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);

        try
        {
            Application.Run(new TrayAppContext());
        }
        catch (Exception ex)
        {
            Log.Error($"Error fatal: {ex}");
            MessageBox.Show($"Error inesperado: {ex.Message}", "ZORIA Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }

        Log.Info("=== ZORIA Launcher finalizado ===");
    }
}
