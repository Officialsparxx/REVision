using System;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using REVision;

internal sealed class DownloadFixture : HttpMessageHandler
{
    internal int Calls;
    internal Func<HttpResponseMessage> Reply;

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken stop)
    {
        ++Calls;
        if (request.RequestUri.Host == "github.com")
        {
            var response = new HttpResponseMessage(HttpStatusCode.Redirect);
            response.Headers.Location = new Uri("https://release-assets.githubusercontent.com/test/revision");
            return Task.FromResult(response);
        }
        return Task.FromResult(Reply());
    }
}

internal static class Check
{
    private static void Require(bool ok, string message)
    {
        if (!ok) throw new Exception(message);
    }

    private static string Hash(Stream bytes)
    {
        using (var sha = SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "");
    }

    private static void Compare(ModelStore store, string reference)
    {
        foreach (var name in new[] { "stock.json", "stock.gz", "series.json", "series.gz" })
            using (var actual = store.Read(name))
            using (var expected = File.OpenRead(Path.Combine(reference, name)))
                Require(Hash(actual) == Hash(expected), "Member changed: " + name);
        try { store.Read("../README.txt"); throw new Exception("Unlisted file read"); }
        catch (FileNotFoundException) { }
    }

    private static async Task Run(string[] args)
    {
        var pin = ModelPin.Read(File.OpenRead(args[0]));
        string zip = args[1], folder = args[2], files = args[3];
        string empty = Directory.CreateDirectory(Path.Combine(folder, "empty")).FullName;
        string library = Path.Combine(folder, "Models");
        var networkPin = new ModelPin(pin.FileName, pin.Size, pin.Hash,
            "https://github.com/example/models/releases/download/v1/model.zip");
        Require(!ModelStore.Allowed(new Uri("https://github.com.invalid/releases/download/v1/x"), true),
            "Untrusted source");
        Require(!ModelStore.Allowed(new Uri("https://user@example.org/file"), false), "Unexpected redirect");
        var fake = new DownloadFixture();
        var stop = CancellationToken.None;
        using (var store = new ModelStore(networkPin, empty, library))
        {
            Require(store.Status() == "missing" && fake.Calls == 0, "Initial launch contacted a server");
            fake.Reply = () => new HttpResponseMessage(HttpStatusCode.OK) { Content = new ByteArrayContent(new byte[3]) };
            try { await store.Install(stop, fake); throw new Exception("Accepted a truncated transfer"); }
            catch (InvalidDataException) { }
            Require(store.Status() == "missing", "Failed transfer installed");
            fake.Reply = () => new HttpResponseMessage(HttpStatusCode.OK) { Content = new StreamContent(File.OpenRead(zip)) };
            Require(await store.Install(stop, fake), "Installation was refused");
            Require(fake.Calls == 4 && store.Status() == "ready", "Expected two requests and two redirects");
            Compare(store, files);
        }
        using (var store = new ModelStore(networkPin, empty, library))
        {
            Require(store.Status() == "ready" && await store.Install(stop, fake), "Restart lost installation");
            Require(fake.Calls == 4, "Downloaded a second time");
            Compare(store, files);
        }
        var installed = Path.Combine(library, pin.Hash, pin.FileName);
        using (var file = File.OpenWrite(installed)) file.WriteByte(0);
        using (var store = new ModelStore(networkPin, Path.GetDirectoryName(zip), library))
        {
            Require(store.Status() == "damaged", "Missed a changed byte");
            Require(await store.Install(stop, fake) && fake.Calls == 4, "Offline repair failed");
            Compare(store, files);
        }
        var wrong = new ModelPin(pin.FileName, pin.Size, new string('0', 64), "");
        using (var store = new ModelStore(wrong, Path.GetDirectoryName(zip), library))
        {
            try { await store.Install(stop, fake); throw new Exception("Accepted a mismatched candidate"); }
            catch (InvalidDataException) { }
        }
        using (var file = File.OpenRead(installed))
            Require(Hash(file).ToLowerInvariant() == pin.Hash, "Previous revision was not preserved");
        Require(Directory.GetFiles(library, "*.partial", SearchOption.AllDirectories).Length == 0, "Partial left");
        Console.WriteLine("Fresh installation, reuse, corruption, repair, rollback and exact ZIP members passed.");
        if (args.Length == 5 && args[4] == "--live")
        {
            Console.WriteLine("Runtime {0}, TLS policy {1}", AppDomain.CurrentDomain.SetupInformation.TargetFrameworkName,
                System.Net.ServicePointManager.SecurityProtocol);
            var live = Path.Combine(folder, "Live");
            using (var store = new ModelStore(pin, empty, live))
            using (var real = new HttpClientHandler { AllowAutoRedirect = false, UseCookies = false })
            using (var time = new CancellationTokenSource(TimeSpan.FromMinutes(3)))
            {
                Require(await store.Install(time.Token, real), "Live download failed");
                Compare(store, files);
            }
            using (var store = new ModelStore(pin, empty, live))
            {
                Require(await store.Install(stop, fake) && fake.Calls == 4, "Offline launch fetched a file");
                Compare(store, files);
            }
            Console.WriteLine("Live GitHub download passed. The next launch reused the verified file offline.");
        }
    }

    private static int Main(string[] args)
    {
        try { Run(args).GetAwaiter().GetResult(); return 0; }
        catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
    }
}
