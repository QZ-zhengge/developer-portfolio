using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace Download
{

    public partial class Form1 : Form
    {
        private HttpFileServer _fileServer;
        private readonly List<FileInfoItem> _fileList = new List<FileInfoItem>();
        private string _currentPublicIP = null;

        public Form1()
        {
            InitializeComponent();
            InitializeCustom();
        }

        private void InitializeCustom()
        {
            // 初始化文件服务器
            _fileServer = new HttpFileServer();
            _fileServer.OnLog += OnServerLog;
            _fileServer.OnFileDownloaded += OnFileDownloaded;
            _fileServer.OnServerStarted += OnServerStarted;
            _fileServer.OnServerStopped += OnServerStopped;

            // 配置DataGridView
            dgvFiles.DataSource = new BindingList<FileInfoItem>(_fileList);
            dgvFiles.AutoGenerateColumns = true;

            // 禁止排序
            foreach (DataGridViewColumn column in dgvFiles.Columns)
            {
                column.SortMode = DataGridViewColumnSortMode.NotSortable;
            }

            // 设置列宽
            dgvFiles.Columns["ColumnFileName"].FillWeight = 40;
            dgvFiles.Columns["ColumnFileSize"].FillWeight = 15;
            dgvFiles.Columns["ColumnAddTime"].FillWeight = 25;

            // 异步获取公网IP - 使用Fire and Forget但带有全局引用避免GC
            _ = RefreshPublicIPAsync();

            AddLog("程序已初始化");
        }

        /// <summary>
        /// 刷新公网IP
        /// </summary>
        private async Task RefreshPublicIPAsync()
        {
            try
            {
                var ip = await PublicIPHelper.GetPublicIPAsync();
                _currentPublicIP = ip;

                if (!IsDisposed)
                {
                    Invoke(new Action(() =>
                    {
                        if (!string.IsNullOrEmpty(ip))
                        {
                            lblIPInfo.Text = $"http://{ip}:50801";
                            tslPublicIP.Text = $"公网IP: {ip}";
                            tslStatus.Text = "就绪";
                        }
                        else
                        {
                            lblIPInfo.Text = "http://获取失败:50801";
                            tslPublicIP.Text = "公网IP: 获取失败";
                            tslStatus.Text = "获取公网IP失败，请检查网络";
                        }
                    }));
                }
            }
            catch (Exception ex)
            {
                if (!IsDisposed)
                {
                    Invoke(new Action(() =>
                    {
                        lblIPInfo.Text = "http://获取失败:50801";
                        tslPublicIP.Text = "公网IP: 获取失败";
                        AddLog($"获取公网IP异常: {ex.Message}");
                    }));
                }
            }
        }

        /// <summary>
        /// 添加文件按钮点击
        /// </summary>
        private void btnAddFile_Click(object sender, EventArgs e)
        {
            using (var openFileDialog = new OpenFileDialog())
            {
                openFileDialog.Multiselect = true;
                openFileDialog.Title = "选择要分享的文件";

                if (openFileDialog.ShowDialog() == DialogResult.OK)
                {
                    foreach (var filePath in openFileDialog.FileNames)
                    {
                        AddFileToList(filePath);
                    }
                }
            }
        }

        /// <summary>
        /// 添加文件到列表
        /// </summary>
        private void AddFileToList(string filePath)
        {
            try
            {
                if (!File.Exists(filePath))
                {
                    AddLog($"文件不存在: {filePath}");
                    return;
                }

                var fileName = Path.GetFileName(filePath);
                var fileInfo = new FileInfo(filePath);

                // 检查是否已存在
                if (_fileList.Any(f => f.FilePath == filePath))
                {
                    AddLog($"文件已在列表中: {fileName}");
                    return;
                }

                var item = new FileInfoItem
                {
                    FileName = fileName,
                    FilePath = filePath,
                    FileSize = FormatFileSize(fileInfo.Length),
                    FileSizeBytes = fileInfo.Length,
                    AddTime = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss")
                };

                _fileList.Add(item);

                // 添加到HTTP服务器
                if (_fileServer.IsRunning)
                {
                    _fileServer.AddFile(filePath);
                    AddLog($"文件已添加到服务器: {fileName}");
                }

                // 刷新DataGridView
                dgvFiles.DataSource = null;
                dgvFiles.DataSource = new BindingList<FileInfoItem>(_fileList);

                AddLog($"已添加文件: {fileName} ({item.FileSize})");
            }
            catch (Exception ex)
            {
                AddLog($"添加文件失败: {ex.Message}");
            }
        }

        /// <summary>
        /// 移除文件按钮点击
        /// </summary>
        private void btnRemoveFile_Click(object sender, EventArgs e)
        {
            if (dgvFiles.SelectedRows.Count == 0)
            {
                MessageBox.Show("请先选择要移除的文件", "提示", MessageBoxButtons.OK, MessageBoxIcon.Information);
                return;
            }

            var selectedRow = dgvFiles.SelectedRows[0];
            var fileName = selectedRow.Cells["ColumnFileName"].Value?.ToString();
            var filePath = selectedRow.Cells["ColumnFilePath"].Value?.ToString();

            if (string.IsNullOrEmpty(filePath))
                return;

            // 从列表移除
            var itemToRemove = _fileList.FirstOrDefault(f => f.FilePath == filePath);
            if (itemToRemove != null)
            {
                _fileList.Remove(itemToRemove);
            }

            // 从服务器移除
            if (!string.IsNullOrEmpty(fileName))
            {
                _fileServer.RemoveFile(fileName);
            }

            // 刷新显示
            dgvFiles.DataSource = null;
            dgvFiles.DataSource = new BindingList<FileInfoItem>(_fileList);

            AddLog($"已移除文件: {fileName}");
        }

        /// <summary>
        /// 启动服务按钮点击
        /// </summary>
        private void btnStartServer_Click(object sender, EventArgs e)
        {
            if (_fileList.Count == 0)
            {
                MessageBox.Show("请先添加要分享的文件", "提示", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            // 先添加所有文件到服务器
            foreach (var file in _fileList)
            {
                _fileServer.AddFile(file.FilePath);
            }

            // 启动服务器
            if (_fileServer.Start(50801))
            {
                btnStartServer.Enabled = false;
                btnStopServer.Enabled = true;
                tslStatus.Text = "服务运行中";
                AddLog($"服务已启动，访问地址: http://{_currentPublicIP ?? "本机"}:50801");
            }
            else
            {
                MessageBox.Show("服务启动失败，可能是端口被占用", "错误", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        /// <summary>
        /// 停止服务按钮点击
        /// </summary>
        private void btnStopServer_Click(object sender, EventArgs e)
        {
            _fileServer.Stop();
            btnStartServer.Enabled = true;
            btnStopServer.Enabled = false;
            tslStatus.Text = "服务已停止";
        }

        /// <summary>
        /// 服务器日志事件
        /// </summary>
        private void OnServerLog(object sender, ServerEventArgs e)
        {
            if (!IsDisposed && IsHandleCreated)
            {
                Invoke(new Action(() =>
                {
                    AddLog(e.Message);
                }));
            }
        }

        /// <summary>
        /// 文件下载完成事件
        /// </summary>
        private void OnFileDownloaded(object sender, ServerEventArgs e)
        {
            if (!IsDisposed && IsHandleCreated)
            {
                Invoke(new Action(() =>
                {
                    tslStatus.Text = $"[{DateTime.Now:HH:mm:ss}] {e.FileName} 下载完成";
                }));
            }
        }

        /// <summary>
        /// 服务器启动事件
        /// </summary>
        private void OnServerStarted(object sender, EventArgs e)
        {
            if (!IsDisposed && IsHandleCreated)
            {
                Invoke(new Action(() =>
                {
                    btnStartServer.Enabled = false;
                    btnStopServer.Enabled = true;
                }));
            }
        }

        /// <summary>
        /// 服务器停止事件
        /// </summary>
        private void OnServerStopped(object sender, EventArgs e)
        {
            if (!IsDisposed && IsHandleCreated)
            {
                Invoke(new Action(() =>
                {
                    btnStartServer.Enabled = true;
                    btnStopServer.Enabled = false;
                }));
            }
        }

        /// <summary>
        /// 添加日志
        /// </summary>
        private void AddLog(string message)
        {
            if (IsDisposed || txtLog == null)
                return;

            var timestamp = DateTime.Now.ToString("HH:mm:ss");
            txtLog.AppendText($"[{timestamp}] {message}\r\n");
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

        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            // 停止服务器
            if (_fileServer != null && _fileServer.IsRunning)
            {
                _fileServer.Stop();
            }
            _fileServer?.Dispose();
            base.OnFormClosing(e);
        }
    }
}