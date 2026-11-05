using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace Download
{
    /// <summary>
    /// HTTP文件服务器事件参数
    /// </summary>
    public class ServerEventArgs : EventArgs
    {
        public string Message { get; set; }
        public string FileName { get; set; }
        public string ClientIP { get; set; }
        public int StatusCode { get; set; }

        public ServerEventArgs(string message, string fileName = null, string clientIP = null, int statusCode = 200)
        {
            Message = message;
            FileName = fileName;
            ClientIP = clientIP;
            StatusCode = statusCode;
        }
    }

    /// <summary>
    /// 简单的HTTP文件服务器，使用HttpListener实现
    /// </summary>
    public class HttpFileServer : IDisposable
    {
        private HttpListener _listener;
        private Thread _serverThread;
        private readonly Dictionary<string, string> _files = new Dictionary<string, string>(); // 文件名 -> 文件路径
        private readonly object _lock = new object();
        private bool _isRunning = false;

        public event EventHandler<ServerEventArgs> OnLog;
        public event EventHandler<ServerEventArgs> OnFileDownloaded;
        public event EventHandler OnServerStarted;
        public event EventHandler OnServerStopped;

        public int Port { get; private set; } = 50801;
        public bool IsRunning => _isRunning;

        /// <summary>
        /// 添加文件到服务器
        /// </summary>
        /// <param name="filePath">文件的完整路径</param>
        /// <returns>文件的访问URL</returns>
        public string AddFile(string filePath)
        {
            if (string.IsNullOrEmpty(filePath) || !File.Exists(filePath))
                return null;

            var fileName = Path.GetFileName(filePath);

            lock (_lock)
            {
                _files[fileName] = filePath;
            }

            Log($"文件已添加: {fileName}");
            return fileName;
        }

        /// <summary>
        /// 移除文件
        /// </summary>
        /// <param name="fileName">文件名</param>
        /// <returns>是否成功移除</returns>
        public bool RemoveFile(string fileName)
        {
            lock (_lock)
            {
                if (_files.Remove(fileName))
                {
                    Log($"文件已移除: {fileName}");
                    return true;
                }
            }
            return false;
        }

        /// <summary>
        /// 清空所有文件
        /// </summary>
        public void ClearFiles()
        {
            lock (_lock)
            {
                _files.Clear();
            }
            Log("所有文件已清空");
        }

        /// <summary>
        /// 获取当前服务器上的所有文件
        /// </summary>
        public List<KeyValuePair<string, string>> GetFiles()
        {
            lock (_lock)
            {
                return new List<KeyValuePair<string, string>>(_files);
            }
        }

        /// <summary>
        /// 启动服务器
        /// </summary>
        /// <param name="port">监听端口，默认50801</param>
        /// <returns>是否启动成功</returns>
        public bool Start(int port = 50801)
        {
            if (_isRunning)
            {
                Log("服务器已在运行");
                return false;
            }

            Port = port;

            try
            {
                _listener = new HttpListener();
                _listener.Prefixes.Add($"http://+:{port}/");
                _listener.Start();

                _isRunning = true;

                _serverThread = new Thread(() => ListenAsync())
                {
                    IsBackground = true,
                    Name = "HttpFileServerThread"
                };
                _serverThread.Start();

                Log($"服务器已启动，监听端口: {port}");
                OnServerStarted?.Invoke(this, EventArgs.Empty);
                return true;
            }
            catch (Exception ex)
            {
                Log($"服务器启动失败: {ex.Message}");
                Stop();
                return false;
            }
        }

        /// <summary>
        /// 停止服务器
        /// </summary>
        public void Stop()
        {
            if (!_isRunning)
                return;

            _isRunning = false;

            try
            {
                _listener?.Stop();
                _listener?.Close();
            }
            catch { }

            _listener = null;

            Log("服务器已停止");
            OnServerStopped?.Invoke(this, EventArgs.Empty);
        }

        /// <summary>
        /// 异步监听请求
        /// </summary>
        private async void ListenAsync()
        {
            while (_isRunning && _listener != null)
            {
                try
                {
                    var context = await _listener.GetContextAsync();
                    Task.Run(() => HandleRequest(context));
                }
                catch (HttpListenerException)
                {
                    // Listener stopped
                    break;
                }
                catch (ObjectDisposedException)
                {
                    // Listener was disposed
                    break;
                }
                catch (Exception ex)
                {
                    Log($"处理请求异常: {ex.Message}");
                }
            }
        }

        /// <summary>
        /// 处理HTTP请求
        /// </summary>
        private void HandleRequest(HttpListenerContext context)
        {
            var request = context.Request;
            var response = context.Response;
            var clientIP = request.RemoteEndPoint?.Address?.ToString();

            try
            {
                // 只允许GET请求
                if (request.HttpMethod != "GET")
                {
                    SendErrorResponse(response, 405, "Method Not Allowed");
                    Log($"客户端 {clientIP} 使用了不支持的方法: {request.HttpMethod}", statusCode: 405);
                    return;
                }

                var url = request.Url?.AbsolutePath?.TrimEnd('/');

                // 根路径显示文件列表页面
                if (string.IsNullOrEmpty(url) || url == "/")
                {
                    ServeFileListPage(response, clientIP);
                    return;
                }

                // 提取文件名
                var fileName = Uri.UnescapeDataString(url.TrimStart('/'));

                // 检查文件是否存在
                string filePath;
                lock (_lock)
                {
                    _files.TryGetValue(fileName, out filePath);
                }

                if (filePath == null || !File.Exists(filePath))
                {
                    SendErrorResponse(response, 404, "File Not Found");
                    Log($"客户端 {clientIP} 请求不存在的文件: {fileName}", fileName, clientIP, 404);
                    return;
                }

                // 发送文件
                ServeFile(response, filePath, fileName, clientIP);
            }
            catch (Exception ex)
            {
                Log($"处理请求错误: {ex.Message}", statusCode: 500);
                try
                {
                    SendErrorResponse(response, 500, "Internal Server Error");
                }
                catch { }
            }
        }

        /// <summary>
        /// 发送文件
        /// </summary>
        private void ServeFile(HttpListenerResponse response, string filePath, string fileName, string clientIP)
        {
            try
            {
                var fileInfo = new FileInfo(filePath);
                var fileLength = fileInfo.Length;

                // 设置响应头
                response.ContentType = GetContentType(fileName);
                response.ContentLength64 = fileLength;
                response.StatusCode = 200;

                // 设置下载头，filename使用UTF-8编码
                var headerValue = $"attachment; filename*=UTF-8''{Uri.EscapeDataString(fileName)}";
                response.Headers.Add("Content-Disposition", headerValue);

                // 读取并发送文件
                using (var fileStream = new FileStream(filePath, FileMode.Open, FileAccess.Read, FileShare.Read))
                using (var output = response.OutputStream)
                {
                    var buffer = new byte[81920]; // 80KB buffer
                    int bytesRead;

                    while ((bytesRead = fileStream.Read(buffer, 0, buffer.Length)) > 0)
                    {
                        output.Write(buffer, 0, bytesRead);
                    }
                }

                Log($"文件下载成功: {fileName} -> {clientIP}", fileName, clientIP, 200);
                OnFileDownloaded?.Invoke(this, new ServerEventArgs($"下载完成: {fileName}", fileName, clientIP, 200));
            }
            catch (Exception ex)
            {
                Log($"发送文件失败: {ex.Message}", fileName, clientIP, 500);
                try
                {
                    SendErrorResponse(response, 500, "Error sending file");
                }
                catch { }
            }
        }

        /// <summary>
        /// 发送文件列表页面
        /// </summary>
        private void ServeFileListPage(HttpListenerResponse response, string clientIP)
        {
            List<KeyValuePair<string, string>> files;
            lock (_lock)
            {
                files = new List<KeyValuePair<string, string>>(_files);
            }

            var html = GenerateFileListHTML(files);

            response.ContentType = "text/html; charset=utf-8";
            response.StatusCode = 200;

            var buffer = Encoding.UTF8.GetBytes(html);
            response.ContentLength64 = buffer.Length;
            response.OutputStream.Write(buffer, 0, buffer.Length);
        }

        /// <summary>
        /// HTML编码（替代System.Web.HttpUtility.HtmlEncode）
        /// </summary>
        private static string HtmlEncode(string text)
        {
            if (string.IsNullOrEmpty(text))
                return text;

            var sb = new StringBuilder(text.Length);
            foreach (char c in text)
            {
                switch (c)
                {
                    case '<': sb.Append("&lt;"); break;
                    case '>': sb.Append("&gt;"); break;
                    case '"': sb.Append("&quot;"); break;
                    case '&': sb.Append("&amp;"); break;
                    default: sb.Append(c); break;
                }
            }
            return sb.ToString();
        }

        /// <summary>
        /// 生成文件列表HTML
        /// </summary>
        private string GenerateFileListHTML(List<KeyValuePair<string, string>> files)
        {
            var fileItems = "";
            foreach (var file in files)
            {
                var fileInfo = new FileInfo(file.Value);
                var fileSize = FormatFileSize(fileInfo.Length);
                fileItems += $@"
        <tr>
            <td><a href=""/{Uri.EscapeDataString(file.Key)}"">{HtmlEncode(file.Key)}</a></td>
            <td>{fileSize}</td>
            <td><a href=""/{Uri.EscapeDataString(file.Key)}"" class=""download-btn"">下载</a></td>
        </tr>";
            }

            return $@"<!DOCTYPE html>
<html lang=""zh-CN"">
<head>
    <meta charset=""UTF-8"">
    <meta name=""viewport"" content=""width=device-width, initial-scale=1.0"">
    <title>快速文件分享</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 40px 20px; }}
        .container {{ max-width: 800px; margin: 0 auto; background: white; border-radius: 16px; box-shadow: 0 20px 60px rgba(0,0,0,0.3); overflow: hidden; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header p {{ opacity: 0.9; font-size: 14px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 16px 20px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #f8f9fa; font-weight: 600; color: #333; }}
        td {{ color: #555; }}
        a {{ color: #667eea; text-decoration: none; font-weight: 500; }}
        a:hover {{ text-decoration: underline; }}
        .download-btn {{ display: inline-block; padding: 8px 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white !important; border-radius: 20px; font-size: 13px; }}
        .download-btn:hover {{ transform: translateY(-2px); box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4); text-decoration: none !important; }}
        .empty {{ text-align: center; padding: 60px 20px; color: #999; }}
        .empty p {{ margin-top: 15px; font-size: 16px; }}
        .footer {{ padding: 20px; text-align: center; color: #999; font-size: 13px; background: #f8f9fa; }}
    </style>
</head>
<body>
    <div class=""container"">
        <div class=""header"">
            <h1>快速文件分享</h1>
            <p>点击文件名即可下载文件</p>
        </div>
        <table>
            <thead>
                <tr>
                    <th>文件名</th>
                    <th>大小</th>
                    <th>操作</th>
                </tr>
            </thead>
            <tbody>
                {(files.Count > 0 ? fileItems : $@"
                <tr>
                    <td colspan=""3"">
                        <div class=""empty"">
                            <p>暂无文件</p>
                        </div>
                    </td>
                </tr>")}
            </tbody>
        </table>
        <div class=""footer"">
            快速文件分享工具 | 端口: {Port}
        </div>
    </div>
</body>
</html>";
        }

        /// <summary>
        /// 发送错误响应
        /// </summary>
        private void SendErrorResponse(HttpListenerResponse response, int statusCode, string message)
        {
            response.StatusCode = statusCode;
            response.ContentType = "text/plain; charset=utf-8";

            var errorPage = $"错误 {statusCode}: {message}";
            var buffer = Encoding.UTF8.GetBytes(errorPage);
            response.ContentLength64 = buffer.Length;
            response.OutputStream.Write(buffer, 0, buffer.Length);
        }

        /// <summary>
        /// 根据文件扩展名获取Content-Type
        /// </summary>
        private string GetContentType(string fileName)
        {
            var ext = Path.GetExtension(fileName).ToLowerInvariant();
            switch (ext)
            {
                case ".html":
                case ".htm":
                    return "text/html; charset=utf-8";
                case ".txt":
                    return "text/plain; charset=utf-8";
                case ".css":
                    return "text/css";
                case ".js":
                    return "application/javascript";
                case ".json":
                    return "application/json";
                case ".xml":
                    return "application/xml";
                case ".jpg":
                case ".jpeg":
                    return "image/jpeg";
                case ".png":
                    return "image/png";
                case ".gif":
                    return "image/gif";
                case ".bmp":
                    return "image/bmp";
                case ".ico":
                    return "image/x-icon";
                case ".svg":
                    return "image/svg+xml";
                case ".pdf":
                    return "application/pdf";
                case ".zip":
                    return "application/zip";
                case ".rar":
                    return "application/x-rar-compressed";
                case ".7z":
                    return "application/x-7z-compressed";
                case ".tar":
                    return "application/x-tar";
                case ".gz":
                case ".gzip":
                    return "application/gzip";
                case ".doc":
                    return "application/msword";
                case ".docx":
                    return "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
                case ".xls":
                    return "application/vnd.ms-excel";
                case ".xlsx":
                    return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
                case ".ppt":
                    return "application/vnd.ms-powerpoint";
                case ".pptx":
                    return "application/vnd.openxmlformats-officedocument.presentationml.presentation";
                case ".mp3":
                    return "audio/mpeg";
                case ".wav":
                    return "audio/wav";
                case ".mp4":
                    return "video/mp4";
                case ".avi":
                    return "video/x-msvideo";
                case ".mkv":
                    return "video/x-matroska";
                default:
                    return "application/octet-stream";
            }
        }

        /// <summary>
        /// 格式化文件大小
        /// </summary>
        private string FormatFileSize(long bytes)
        {
            string[] sizes = { "B", "KB", "MB", "GB", "TB" };
            int order = 0;
            double size = bytes;
            while (size >= 1024 && order < sizes.Length - 1)
            {
                order++;
                size /= 1024;
            }
            return $"{size:0.##} {sizes[order]}";
        }

        /// <summary>
        /// 记录日志
        /// </summary>
        private void Log(string message, string fileName = null, string clientIP = null, int statusCode = 200)
        {
            OnLog?.Invoke(this, new ServerEventArgs(message, fileName, clientIP, statusCode));
        }

        public void Dispose()
        {
            Stop();
            GC.SuppressFinalize(this);
        }
    }
}