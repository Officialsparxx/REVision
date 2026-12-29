using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;

// Apply the same Framework networking defaults to the app and its command-line
// integration test. Older csc defaults can select legacy TLS protocols.
[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8")]

namespace REVision
{
    // This pin is embedded in the program at build time. The web page never
    // supplies a URL, a Windows path, or a hash.
    internal sealed class ModelPin
    {
        internal readonly string FileName, Hash, Url;
        internal readonly long Size;

        internal ModelPin(string name, long size, string hash, string url)
        {
            if (Path.GetFileName(name) != name || !name.EndsWith(".zip", StringComparison.Ordinal)
                || size < 1 || size >= 2147483648L || hash.Length != 64
                || !System.Text.RegularExpressions.Regex.IsMatch(hash, "^[0-9a-f]{64}$"))
                throw new InvalidDataException("Invalid model pin.");
            FileName = name;
            Size = size;
            Hash = hash;
            Url = url;
        }

        internal static ModelPin Read(Stream input)
        {
            using (var reader = new StreamReader(input))
                return new ModelPin(reader.ReadLine(), long.Parse(reader.ReadLine()), reader.ReadLine(),
                    reader.ReadLine() ?? "");
        }
    }

    internal sealed class ModelStore : IDisposable
    {
        private static readonly string[] Members = {
            "geometry/stock.json", "geometry/stock.gz", "geometry/series.json", "geometry/series.gz",
            "integrity.json", "README.txt"
        };
        private readonly ModelPin pin;
        private readonly string source, destination;
        private readonly object gate = new object();
        private ZipArchive active;
        private bool disposed;
        private int installing;

        internal ModelStore(ModelPin model, string packageFolder, string library)
        {
            pin = model;
            source = Path.Combine(packageFolder, pin.FileName);
            // Distinct revisions cannot overwrite each other.
            destination = Path.Combine(library, pin.Hash, pin.FileName);
        }

        private ZipArchive OpenVerified(string path)
        {
            var file = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read);
            try
            {
                if (file.Length != pin.Size) throw new InvalidDataException("Unexpected file size.");
                using (var sha = SHA256.Create())
                {
                    var actual = BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
                    if (actual != pin.Hash) throw new InvalidDataException("Wrong model revision.");
                }
                file.Position = 0;
                var zip = new ZipArchive(file, ZipArchiveMode.Read);
                if (zip.Entries.Count != Members.Length) throw new InvalidDataException("Unexpected members.");
                for (int i = 0; i < Members.Length; ++i)
                {
                    var entry = zip.Entries[i];
                    long limit = Members[i].EndsWith(".gz", StringComparison.Ordinal) ? pin.Size : 4194304;
                    if (entry.FullName != Members[i] || entry.Length < 1 || entry.Length > limit)
                        throw new InvalidDataException("Unexpected model input.");
                }
                return zip;
            }
            catch
            {
                file.Dispose();
                throw;
            }
        }

        internal string Status()
        {
            lock (gate)
            {
                if (disposed) throw new ObjectDisposedException("ModelStore");
                if (active != null) return "ready";
                if (!File.Exists(destination)) return "missing";
                try
                {
                    active = OpenVerified(destination);
                    return "ready";
                }
                catch (InvalidDataException) { return "damaged"; }
            }
        }

        internal MemoryStream Read(string name)
        {
            lock (gate)
            {
                if (active == null || (name != "stock.json" && name != "stock.gz"
                    && name != "series.json" && name != "series.gz"))
                    throw new FileNotFoundException();
                var member = active.GetEntry("geometry/" + name);
                var result = new MemoryStream(checked((int)member.Length));
                using (var input = member.Open()) input.CopyTo(result);
                if (result.Length != member.Length) throw new InvalidDataException("Incomplete archive member.");
                result.Position = 0;
                return result;
            }
        }

        private async Task CopyBounded(Stream input, FileStream output, CancellationToken stop)
        {
            byte[] buffer = new byte[81920];
            int count;
            while ((count = await input.ReadAsync(buffer, 0, buffer.Length, stop).ConfigureAwait(false)) > 0)
            {
                if (output.Length + count > pin.Size) throw new InvalidDataException("Excess data.");
                await output.WriteAsync(buffer, 0, count, stop).ConfigureAwait(false);
            }
            if (output.Length != pin.Size) throw new InvalidDataException("Incomplete model.");
        }

        internal static bool Allowed(Uri uri, bool initial)
        {
            if (!uri.IsAbsoluteUri || uri.Scheme != "https" || !uri.IsDefaultPort || uri.UserInfo.Length != 0)
                return false;
            if (initial)
                return uri.Host == "github.com" && uri.Query.Length == 0 && uri.Fragment.Length == 0
                    && uri.AbsolutePath.Contains("/releases/download/");
            return uri.Host == "release-assets.githubusercontent.com" || uri.Host == "objects.githubusercontent.com";
        }

        private async Task Download(FileStream output, CancellationToken stop, HttpMessageHandler handler)
        {
            if (String.IsNullOrEmpty(pin.Url)) throw new FileNotFoundException();
            using (var client = new HttpClient(handler, false))
            {
                client.DefaultRequestHeaders.UserAgent.ParseAdd("REVision-Desktop/0.2");
                Uri uri = new Uri(pin.Url);
                for (int hop = 0; hop < 4; hop++)
                {
                    if (!Allowed(uri, hop == 0)) throw new HttpRequestException("Unexpected download host.");
                    using (var response = await client.GetAsync(uri, HttpCompletionOption.ResponseHeadersRead, stop)
                        .ConfigureAwait(false))
                    {
                        int code = (int)response.StatusCode;
                        if ((code == 301 || code == 302 || code == 303 || code == 307 || code == 308)
                            && response.Headers.Location != null)
                        {
                            uri = new Uri(uri, response.Headers.Location);
                            continue;
                        }
                        if (response.StatusCode != HttpStatusCode.OK)
                            throw new HttpRequestException("Release download failed.");
                        long? size = response.Content.Headers.ContentLength;
                        if (size.HasValue && size != pin.Size) throw new InvalidDataException("Wrong release size.");
                        using (var input = await response.Content.ReadAsStreamAsync().ConfigureAwait(false))
                            await CopyBounded(input, output, stop).ConfigureAwait(false);
                        return;
                    }
                }
                throw new HttpRequestException("Unexpected release redirect.");
            }
        }

        internal async Task<bool> Install(CancellationToken stop, HttpMessageHandler handler)
        {
            if (Interlocked.CompareExchange(ref installing, 1, 0) != 0) return false;
            try
            {
                if (Status() == "ready") return true;
                stop.ThrowIfCancellationRequested();
                var folder = Directory.CreateDirectory(Path.GetDirectoryName(destination));
                if (new DriveInfo(folder.Root.FullName).AvailableFreeSpace < pin.Size)
                    throw new IOException("Insufficient disk space.");
                string temp = Path.Combine(folder.FullName, Guid.NewGuid().ToString("N") + ".partial");
                try
                {
                    using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write,
                        FileShare.None, 81920, true))
                    {
                        if (File.Exists(source))
                        {
                            using (var input = File.OpenRead(source))
                                await CopyBounded(input, output, stop).ConfigureAwait(false);
                        }
                        else await Download(output, stop, handler).ConfigureAwait(false);
                        output.Flush(true);
                    }
                    using (OpenVerified(temp)) { }
                    stop.ThrowIfCancellationRequested();
                    lock (gate)
                    {
                        if (Status() == "ready") return true;
                        if (File.Exists(destination)) File.Replace(temp, destination, null);
                        else File.Move(temp, destination);
                        active = OpenVerified(destination);
                    }
                    return true;
                }
                finally { if (File.Exists(temp)) File.Delete(temp); }
            }
            finally { Interlocked.Exchange(ref installing, 0); }
        }

        public void Dispose()
        {
            lock (gate)
            {
                disposed = true;
                if (active != null) active.Dispose();
                active = null;
            }
        }
    }
}
