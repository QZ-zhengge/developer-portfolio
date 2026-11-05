using System;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using Project_Controller.Models;

namespace Project_Controller.Services
{
    /// <summary>
    /// 内嵌式 HTTP 服务。监听 http://localhost:9000/，提供：
    ///   GET /            → web/index.html
    ///   GET /style.css   → web/style.css
    ///   GET /app.js      → web/app.js
    ///   GET /api/status  → JSON 状态快照（PascalCase）
    ///   GET /api/health  → 健康检查
    /// 前缀使用 localhost（不需要 netsh URL ACL），适合本地状态面板。
    /// JSON 用 System.Web.Extensions 内置的 JavaScriptSerializer（PascalCase），与 JS 端约定一致。
    /// </summary>
    public class WebServer : IDisposable
    {
        private readonly HttpListener _listener;
        private readonly CancellationTokenSource _cts = new CancellationTokenSource();
        private readonly ProjectManager _manager;
        private readonly string _webRoot;
        private readonly int _port;
        private Task _loop;

        private static readonly JavaScriptSerializer _serializer = new JavaScriptSerializer
        {
            MaxJsonLength = 32 * 1024 * 1024 // 32MB，远大于默认 2MB，避免项目多时输出被截断
        };

        public string BaseUrl => $"http://localhost:{_port}/";
        public int Port => _port;

        public WebServer(ProjectManager manager, string webRoot, int port = 9000)
        {
            _manager = manager ?? throw new ArgumentNullException(nameof(manager));
            _webRoot = webRoot ?? throw new ArgumentNullException(nameof(webRoot));
            _port = port;
            _listener = new HttpListener();
            _listener.Prefixes.Add($"http://localhost:{port}/");
            _listener.Prefixes.Add($"http://127.0.0.1:{port}/");
        }

        public void Start()
        {
            _listener.Start();
            _loop = Task.Run(() => LoopAsync(_cts.Token));
        }

        public void Stop()
        {
            try { _cts.Cancel(); } catch { }
            try { _listener.Stop(); } catch { }
        }

        private async Task LoopAsync(CancellationToken ct)
        {
            while (!ct.IsCancellationRequested && _listener.IsListening)
            {
                HttpListenerContext ctx;
                try { ctx = await _listener.GetContextAsync().ConfigureAwait(false); }
                catch { break; }
                _ = Task.Run(() => HandleSafe(ctx));
            }
        }

        private void HandleSafe(HttpListenerContext ctx)
        {
            try { Handle(ctx); }
            catch (Exception ex)
            {
                try
                {
                    ctx.Response.StatusCode = 500;
                    var bytes = Encoding.UTF8.GetBytes("{\"error\":\"" + ex.Message.Replace("\"", "'") + "\"}");
                    ctx.Response.ContentType = "application/json; charset=utf-8";
                    ctx.Response.ContentLength64 = bytes.Length;
                    ctx.Response.OutputStream.Write(bytes, 0, bytes.Length);
                    ctx.Response.Close();
                }
                catch { /* ignore */ }
            }
        }

        private void Handle(HttpListenerContext ctx)
        {
            var req = ctx.Request;
            var resp = ctx.Response;
            var path = (req.Url?.AbsolutePath ?? "/").ToLowerInvariant();

            // API
            if (path == "/api/status")
            {
                var snap = _manager.BuildSnapshot();
                var bytes = Encoding.UTF8.GetBytes(_serializer.Serialize(snap));
                resp.ContentType = "application/json; charset=utf-8";
                resp.AddHeader("Cache-Control", "no-store");
                WriteAll(resp, bytes);
                return;
            }
            if (path == "/api/health")
            {
                var bytes = Encoding.UTF8.GetBytes("{\"Ok\":true}");
                resp.ContentType = "application/json; charset=utf-8";
                WriteAll(resp, bytes);
                return;
            }

            // 静态文件
            string file;
            string contentType;
            switch (path)
            {
                case "/":
                case "/index.html":
                    file = Path.Combine(_webRoot, "index.html");
                    contentType = "text/html; charset=utf-8";
                    break;
                case "/style.css":
                    file = Path.Combine(_webRoot, "style.css");
                    contentType = "text/css; charset=utf-8";
                    break;
                case "/app.js":
                    file = Path.Combine(_webRoot, "app.js");
                    contentType = "application/javascript; charset=utf-8";
                    break;
                default:
                    resp.StatusCode = 404;
                    WriteAll(resp, Encoding.UTF8.GetBytes("Not Found"));
                    return;
            }

            if (!File.Exists(file))
            {
                resp.StatusCode = 404;
                WriteAll(resp, Encoding.UTF8.GetBytes($"Missing: {file}"));
                return;
            }
            var data = File.ReadAllBytes(file);
            resp.ContentType = contentType;
            resp.AddHeader("Cache-Control", "no-store");
            WriteAll(resp, data);
        }

        private static void WriteAll(HttpListenerResponse resp, byte[] bytes)
        {
            resp.ContentLength64 = bytes.Length;
            resp.OutputStream.Write(bytes, 0, bytes.Length);
            resp.Close();
        }

        public void Dispose()
        {
            Stop();
            try { _listener.Close(); } catch { }
            try { _cts.Dispose(); } catch { }
        }
    }
}
