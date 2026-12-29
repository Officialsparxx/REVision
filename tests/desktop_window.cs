using System;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.WinForms;

[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8")]

// Exercise the extracted app with a separate Windows data folder. This checks
// its real WebView origin, page, installer and catalog without drawing a mesh.
internal static class WindowCheck
{
    private static WebView2 web;
    private static int installs, starts, geometryReads;

    private static async Task WaitFor(string test, string description)
    {
        var end = DateTime.UtcNow.AddSeconds(30);
        while (DateTime.UtcNow < end)
        {
            if (web.CoreWebView2 != null && await web.ExecuteScriptAsync("Boolean(" + test + ")") == "true")
                return;
            await Task.Delay(100);
        }
        if (web.CoreWebView2 != null)
            Console.Error.WriteLine(await web.ExecuteScriptAsync(
                "[document.title, ...['#subject','.modelDownload','#empty','#loading'].map(k => " +
                "document.querySelector(k)?.innerText?.slice(0,180))]"));
        throw new Exception("Did not see " + description);
    }

    private static async Task Check()
    {
        await WaitFor("document.querySelector('.modelDownload button:not(:disabled)')?.textContent.trim() " +
            "=== 'Download full sized version' && !document.querySelector('[data-page=engine]')", "installer");
        if (await web.ExecuteScriptAsync("document.createElement('canvas').getContext('webgl2') === null") != "true")
            throw new Exception("WebGL must be disabled for this test");
        Console.WriteLine("Fresh Garage opened, WebGL disabled. Clicking Download full sized version.");
        await web.ExecuteScriptAsync("document.querySelector('.modelDownload button').click()");
        const string ready = "document.querySelector('.installedModel')?.textContent.includes('Installed on this PC')" +
            " && document.querySelector('[data-page=engine]') && document.querySelector('#subject').textContent.includes('Riviera')" +
            " && document.querySelector('#empty').textContent.includes('3D needs WebGL 2')";
        await WaitFor(ready, "the installed model and explicit graphics limitation");
        await web.ExecuteScriptAsync("const t = document.querySelector('select[aria-label=Trim]'); " +
            "t.selectedIndex = 1; t.dispatchEvent(new Event('change'))");
        await WaitFor("document.querySelector('#subtitle').textContent.includes('L36') && " +
            "document.querySelector('.installedModel')", "the second trim");
        await web.ExecuteScriptAsync("document.querySelector('[data-page=engine]').click()");
        await WaitFor("document.querySelector('#subject').textContent.includes('3800') && " +
            "document.querySelector('.installedModel')", "the Engine workspace");
        web.Reload();
        await WaitFor(ready, "startup from the installed library");
        if (installs != 1 || starts != 2 || geometryReads != 0)
            throw new Exception(String.Format("Install, status and mesh counts: {0}, {1}, {2}",
                installs, starts, geometryReads));
        Console.WriteLine("One install, two local startup checks, both trims, Engine and no mesh or render passed.");
    }

    [STAThread]
    private static int Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        var dir = AppDomain.CurrentDomain.BaseDirectory;
        var type = Assembly.LoadFrom(Path.Combine(dir, "REVision.exe")).GetType("REVision.Viewer", true);
        var userData = Path.Combine(dir, "test-profile");
        if (Directory.Exists(userData)) throw new Exception("Expected a fresh profile");
        int result = 1;
        using (var window = (Form)Activator.CreateInstance(type, BindingFlags.Instance | BindingFlags.NonPublic,
            null, new object[] { userData }, null))
        {
            web = (WebView2)window.Controls[0];
            web.CoreWebView2InitializationCompleted += (s, e) => {
                if (!e.IsSuccess) { Console.Error.WriteLine(e.InitializationException); return; }
                web.CoreWebView2.WebResourceRequested += (sender, args) => {
                    string uri = args.Request.Uri;
                    if (uri.EndsWith("/model/status")) starts++;
                    if (uri.EndsWith("/model/install") && args.Request.Method == "POST") installs++;
                    if (uri.EndsWith(".gz")) geometryReads++;
                };
            };
            window.Opacity = 0;
            window.ShowInTaskbar = false;
            window.Size = new Size(1024, 720);
            window.Shown += async (s, e) => {
                try { await Check(); result = 0; }
                catch (Exception ex) { Console.Error.WriteLine(ex); }
                finally { window.Close(); }
            };
            Application.Run(window);
        }
        return result;
    }
}
