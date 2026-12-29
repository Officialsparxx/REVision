using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net.Http;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("REVision")]
[assembly: AssemblyProduct("REVision")]
[assembly: AssemblyCompany("Officialsparxx")]
[assembly: AssemblyVersion("0.2.0.0")]

namespace REVision
{
    internal sealed class Viewer : Form
    {
        private const string Home = "https://app.revision.invalid/";
        private readonly WebView2 browser = new WebView2();
        private readonly CancellationTokenSource closed = new CancellationTokenSource();
        private readonly string data;
        private ModelStore store;
        private CoreWebView2Environment environment;

        [STAThread]
        private static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            using (var form = new Viewer(Path.Combine(local, "REVision"))) Application.Run(form);
        }

        internal Viewer(string dataFolder)
        {
            data = dataFolder;
            Text = "REVision";
            StartPosition = FormStartPosition.CenterScreen;
            Size = new Size(1360, 880);
            MinimumSize = new Size(520, 540);
            BackColor = Color.FromArgb(22, 25, 30);
            browser.Dock = DockStyle.Fill;
            Controls.Add(browser);
            Shown += Start;
            FormClosing += delegate { closed.Cancel(); };
            FormClosed += delegate { if (store != null) store.Dispose(); };
        }

        private static Stream Resource(string name)
        {
            return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
        }

        private async void Start(object sender, EventArgs args)
        {
            try
            {
                store = new ModelStore(ModelPin.Read(Resource("model.pin")),
                    AppDomain.CurrentDomain.BaseDirectory, Path.Combine(data, "Models"));
                environment = await CoreWebView2Environment.CreateAsync(null, Path.Combine(data, "WebView"), null);
                await browser.EnsureCoreWebView2Async(environment);
                if (closed.IsCancellationRequested) return;
                var view = browser.CoreWebView2;
                view.Settings.AreHostObjectsAllowed = false;
                view.Settings.IsWebMessageEnabled = false;
                view.Settings.IsStatusBarEnabled = false;
                view.Settings.AreDevToolsEnabled = false;
                view.PermissionRequested += delegate(object o, CoreWebView2PermissionRequestedEventArgs e)
                {
                    e.State = CoreWebView2PermissionState.Deny;
                };
                view.NavigationStarting += delegate(object o, CoreWebView2NavigationStartingEventArgs e)
                {
                    e.Cancel = e.Uri != Home && !e.Uri.StartsWith(Home + "#", StringComparison.Ordinal);
                };
                view.NewWindowRequested += OpenReference;
                view.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All);
                view.WebResourceRequested += Serve;
                view.Navigate(Home);
            }
            catch (Exception ex)
            {
                if (closed.IsCancellationRequested) return;
                MessageBox.Show(this, "Extract the complete REVision folder and check the Microsoft Edge " +
                    "WebView2 Runtime. The app could not start.\n\n" + ex.Message, Text,
                    MessageBoxButtons.OK, MessageBoxIcon.Error);
                Close();
            }
        }

        private static void OpenReference(object sender, CoreWebView2NewWindowRequestedEventArgs e)
        {
            e.Handled = true;
            Uri uri;
            if (!e.IsUserInitiated || !Uri.TryCreate(e.Uri, UriKind.Absolute, out uri) ||
                uri.Scheme != "https" || uri.UserInfo.Length != 0 || uri.Host == "app.revision.invalid") return;
            try { Process.Start(new ProcessStartInfo(uri.AbsoluteUri) { UseShellExecute = true }); }
            catch (System.ComponentModel.Win32Exception)
            {
                MessageBox.Show("Check your default browser to open this reference.", "REVision");
            }
        }

        private CoreWebView2WebResourceResponse Response(Stream data, string mime, int code)
        {
            return environment.CreateWebResourceResponse(data, code, code == 200 ? "OK" : "Request failed",
                "Content-Type: " + mime + "\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff" +
                "\r\nContent-Security-Policy: frame-ancestors 'none'");
        }

        private CoreWebView2WebResourceResponse TextResponse(int code, string text)
        {
            return Response(new MemoryStream(Encoding.UTF8.GetBytes(text)), "text/plain; charset=utf-8", code);
        }

        // No listening socket or generic file server. Only the bundled page and
        // four read-only archive members are exposed to this WebView.
        private async void Serve(object sender, CoreWebView2WebResourceRequestedEventArgs args)
        {
            var request = args.Request;
            if (request.Uri == Home && request.Method == "GET")
            {
                args.Response = Response(Resource("viewer.html"), "text/html; charset=utf-8", 200);
                return;
            }
            if (!request.Uri.StartsWith(Home + "model/", StringComparison.Ordinal)
                || !request.Headers.Contains("X-REVision") || request.Headers.GetHeader("X-REVision") != "1"
                || browser.Source == null || browser.Source.GetLeftPart(UriPartial.Path) != Home)
            {
                args.Response = TextResponse(404, "");
                return;
            }
            string name = request.Uri.Substring((Home + "model/").Length);
            var wait = args.GetDeferral();
            try
            {
                if (request.Method == "POST" && name == "install")
                {
                    using (var timeout = CancellationTokenSource.CreateLinkedTokenSource(closed.Token))
                    using (var transport = new HttpClientHandler { AllowAutoRedirect = false, UseCookies = false })
                    {
                        timeout.CancelAfter(TimeSpan.FromMinutes(15));
                        bool installed = await Task.Run(() => store.Install(timeout.Token, transport));
                        args.Response = installed ? TextResponse(200, "ready") : TextResponse(409, "");
                    }
                }
                else if (request.Method == "GET" && name == "status")
                    args.Response = TextResponse(200, await Task.Run(() => store.Status()));
                else if (request.Method == "GET")
                {
                    var content = await Task.Run(() => store.Read(name));
                    string type = name.EndsWith(".json", StringComparison.Ordinal) ?
                        "application/json" : "application/octet-stream";
                    args.Response = Response(content, type, 200);
                }
                else args.Response = TextResponse(405, "");
            }
            catch (Exception ex)
            {
                if (!closed.IsCancellationRequested)
                {
                    int code = ex is FileNotFoundException ? 404 :
                        ex is InvalidDataException ? 422 :
                        ex is HttpRequestException || ex is OperationCanceledException ? 502 :
                        ex is IOException || ex is UnauthorizedAccessException ? 507 : 500;
                    args.Response = TextResponse(code, "");
                }
            }
            finally
            {
                if (!closed.IsCancellationRequested) wait.Complete();
            }
        }
    }
}
