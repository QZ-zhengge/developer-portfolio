using System;
using System.Diagnostics;
using System.Text;
using System.Threading;

namespace Project_Controller.Services
{
    /// <summary>
    /// 单项目 PowerShell 会话。封装一个持续运行的 powershell.exe 子进程，
    /// stdin/stdout/stderr 重定向到事件订阅者。支持发送任意命令字符串。
    /// </summary>
    public class PowerShellRunner : IDisposable
    {
        private readonly object _lock = new object();
        private Process _proc;
        private bool _disposed;
        private string _workingDirectory = "";

        /// <summary>接收到 stdout 一行时触发（在工作线程）。</summary>
        public event Action<string> OutputLine;

        /// <summary>接收到 stderr 一行时触发。</summary>
        public event Action<string> ErrorLine;

        /// <summary>PowerShell 进程退出时触发（含主动 Stop）。</summary>
        public event Action<int> Exited;

        public int? ProcessId
        {
            get { lock (_lock) { return _proc != null && !_proc.HasExited ? _proc.Id : (int?)null; } }
        }

        public bool IsRunning
        {
            get { lock (_lock) { return _proc != null && !_proc.HasExited; } }
        }

        public string WorkingDirectory => _workingDirectory;

        /// <summary>
        /// 启动一个常驻的 PowerShell 进程。-NoLogo -NoExit 让它保持交互态，
        /// -Command - 让 stdin 接收命令。
        /// </summary>
        public bool Start(string workingDirectory)
        {
            lock (_lock)
            {
                if (_proc != null && !_proc.HasExited) return true;

                _workingDirectory = workingDirectory ?? "";

                var psi = new ProcessStartInfo
                {
                    FileName = "powershell.exe",
                    Arguments = "-NoLogo -NoExit -Command -",
                    WorkingDirectory = string.IsNullOrEmpty(_workingDirectory) ? Environment.CurrentDirectory : _workingDirectory,
                    UseShellExecute = false,
                    RedirectStandardInput = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true,
                    StandardOutputEncoding = Encoding.UTF8,
                    StandardErrorEncoding = Encoding.UTF8
                };

                var p = new Process { StartInfo = psi, EnableRaisingEvents = true };
                p.OutputDataReceived += (s, e) => { if (e.Data != null) OutputLine?.Invoke(e.Data); };
                p.ErrorDataReceived += (s, e) => { if (e.Data != null) ErrorLine?.Invoke(e.Data); };
                p.Exited += (s, e) =>
                {
                    int code = 0;
                    try { code = p.ExitCode; } catch { }
                    Exited?.Invoke(code);
                };

                if (!p.Start())
                {
                    return false;
                }
                p.BeginOutputReadLine();
                p.BeginErrorReadLine();
                _proc = p;
                return true;
            }
        }

        /// <summary>
        /// 向 PowerShell stdin 写入一条命令（追加换行）。
        /// 可选 workingDirectory：若与当前 cwd 不同则先注入 Set-Location 再执行。
        /// 这样每条命令可以独立指定目录，而无需在命令里手写 cd。
        /// </summary>
        public bool Send(string command, string workingDirectory = null)
        {
            lock (_lock)
            {
                if (_proc == null || _proc.HasExited) return false;
                try
                {
                    var text = command ?? "";
                    if (!string.IsNullOrEmpty(workingDirectory) &&
                        !PathsEqual(workingDirectory, _proc.StartInfo.WorkingDirectory))
                    {
                        text = $"Set-Location -LiteralPath '{EscapeSingleQuote(workingDirectory)}'; {text}";
                    }
                    _proc.StandardInput.WriteLine(text);
                    _proc.StandardInput.Flush();
                    return true;
                }
                catch (Exception ex)
                {
                    ErrorLine?.Invoke($"[send failed] {ex.Message}");
                    return false;
                }
            }
        }

        private static string EscapeSingleQuote(string s)
        {
            return (s ?? "").Replace("'", "''");
        }

        private static bool PathsEqual(string a, string b)
        {
            if (string.IsNullOrEmpty(a) || string.IsNullOrEmpty(b)) return false;
            try
            {
                var na = System.IO.Path.GetFullPath(a).TrimEnd('\\');
                var nb = System.IO.Path.GetFullPath(b).TrimEnd('\\');
                return string.Equals(na, nb, System.StringComparison.OrdinalIgnoreCase);
            }
            catch { return false; }
        }

        /// <summary>优雅退出（发送 exit），超时后强杀。</summary>
        public void Stop(int gracefulMs = 1500)
        {
            lock (_lock)
            {
                if (_proc == null || _proc.HasExited) return;
                try
                {
                    try { _proc.StandardInput.WriteLine("exit"); _proc.StandardInput.Flush(); } catch { }
                    if (!_proc.WaitForExit(gracefulMs))
                    {
                        _proc.Kill();
                        _proc.WaitForExit(1000);
                    }
                }
                catch { /* swallow on shutdown */ }
            }
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            try { Stop(800); } catch { }
            try { _proc?.Dispose(); } catch { }
        }
    }
}
