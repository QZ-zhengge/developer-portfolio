using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Linq;
using System.Windows.Forms;
using Project_Controller.Models;
using Project_Controller.Services;

namespace Project_Controller.Forms
{
    /// <summary>
    /// 单项目标签页。布局：
    ///   [TopBar] 自绘状态徽章 + 项目名/PID/cwd + 操作按钮
    ///   [SplitContainer]
    ///     左：ListView 形式的命令列表（多列、Group、搜索、右键菜单）
    ///     右：RichTextBox 终端输出
    ///   [BottomBar] 自定义命令输入框 + 发送/清屏
    ///   [StatusBar] 启动时间/运行时长/最近活动
    /// </summary>
    public class ProjectTab : UserControl
    {
        // —— 配色 ——
        private static readonly Color ColorBg = Color.FromArgb(250, 250, 250);
        private static readonly Color ColorPanel = Color.White;
        private static readonly Color ColorBorder = Color.FromArgb(229, 229, 229);
        private static readonly Color ColorTextMain = Color.FromArgb(31, 31, 31);
        private static readonly Color ColorTextWeak = Color.FromArgb(110, 110, 110);
        private static readonly Color ColorTerminalBg = Color.FromArgb(30, 30, 30);
        private static readonly Color ColorTerminalFg = Color.Gainsboro;
        private static readonly Color ColorRunning = Color.FromArgb(16, 124, 16);
        private static readonly Color ColorError = Color.FromArgb(209, 52, 56);
        private static readonly Color ColorStopped = Color.FromArgb(138, 138, 138);
        private static readonly Color ColorStar = Color.FromArgb(255, 185, 0);
        private static readonly Color ColorSelection = Color.FromArgb(232, 242, 252);
        private static readonly Color ColorPrimary = Color.FromArgb(0, 120, 212);
        private static readonly Color ColorPrimaryDark = Color.FromArgb(0, 90, 158);
        private static readonly Color ColorDanger = Color.FromArgb(209, 52, 56);
        private static readonly Color ColorDangerDark = Color.FromArgb(164, 38, 44);
        private static readonly Color ColorNeutral = Color.FromArgb(96, 94, 92);
        private static readonly Color ColorNeutralDark = Color.FromArgb(72, 70, 68);

        private readonly Project _project;
        private readonly ProjectManager _manager;
        private PowerShellRunner _runner;
        private DateTime _startedAt;
        private DateTime _lastOutputAt;

        private Panel _topBar;
        private Panel _statusBadge;     // 左侧圆形徽章 + 文字
        private Label _statusText;      // "运行中 / 已停止 / 错误"
        private Label _infoLabel;       // 项目名 · PID · cwd
        private FlatButton _btnStart;
        private FlatButton _btnStop;
        private FlatButton _btnRunAll;
        private FlatButton _btnClear;

        private SplitContainer _split;
        private Panel _leftPanel;       // 命令列表容器
        private TextBox _txtSearch;
        private ListView _cmdList;
        private ImageList _cmdIcons;
        private RichTextBox _output;

        private Panel _bottomBar;
        private TextBox _customInput;
        private FlatButton _btnSend;

        private Panel _statusBar;
        private Label _statusDetail;    // "启动于 xx:xx · 运行 xx:xx · 上次输出 xs 前"

        public string ProjectId => _project.Id;

        /// <summary>该 tab 的会话是否正在运行（供 MainForm 自绘 Tab 时读取状态徽章）。同时读 Manager 共享状态以保证一致性。</summary>
        public bool IsRunning => _manager.IsSessionRunning(_project.Id);

        /// <summary>当前在左侧命令列表中选中的索引（基于 _project.Commands 的下标，-1 表示未选中）。</summary>
        public int SelectedCommandIndex
        {
            get
            {
                var cmd = SelectedCommand;
                if (cmd == null) return -1;
                for (int i = 0; i < (_project.Commands?.Count ?? 0); i++)
                    if (_project.Commands[i].Id == cmd.Id) return i;
                return -1;
            }
        }

        public CommandEntry SelectedCommand
        {
            get
            {
                if (_cmdList.SelectedItems.Count == 0) return null;
                return _cmdList.SelectedItems[0].Tag as CommandEntry;
            }
        }

        public event Action<string> CommandSendRequested;
        public event Action<CommandEntry> CommandEditRequested;
        public event Action<CommandEntry> CommandDeleteRequested;
        public event Action CommandAddRequested;
        /// <summary>会话运行状态发生变化（启动 / 停止 / 异常退出）时触发，MainForm 用来刷新 Tab 徽章。</summary>
        public event Action<bool> SessionStateChanged;

        public ProjectTab(Project project, ProjectManager manager)
        {
            _project = project ?? throw new ArgumentNullException(nameof(project));
            _manager = manager ?? throw new ArgumentNullException(nameof(manager));

            Dock = DockStyle.Fill;
            BackColor = ColorBg;
            Padding = new Padding(0);
            DoubleBuffered = true;

            BuildTopBar();
            BuildStatusBar();
            BuildSplit();
            BuildBottomBar();

            // 控件添加顺序：Dock 会按添加顺序反向停靠（后加的先占用空间）
            // 这里采用手动定位：top=0..38，bottom=底部 28，statusBar=底部 0..22，剩余给 split
            // 为简化，全部 Dock + 最后一个 Fill 取走剩余
            _statusBar.Dock = DockStyle.Bottom;
            _bottomBar.Dock = DockStyle.Bottom;
            _topBar.Dock = DockStyle.Top;
            _split.Dock = DockStyle.Fill;

            Controls.Add(_split);
            Controls.Add(_bottomBar);
            Controls.Add(_statusBar);
            Controls.Add(_topBar);

            BindCommandList();
            RefreshState();
        }

        // ====================================================================
        // TopBar
        // ====================================================================
        private void BuildTopBar()
        {
            _topBar = new Panel { Height = 44, BackColor = ColorPanel, Padding = new Padding(0) };
            _topBar.Paint += (s, e) =>
            {
                using (var pen = new Pen(ColorBorder))
                    e.Graphics.DrawLine(pen, 0, _topBar.Height - 1, _topBar.Width, _topBar.Height - 1);
            };

            // 状态徽章（左侧 8px 色条 + 圆点 + 文字）
            _statusBadge = new Panel
            {
                Width = 140,
                Dock = DockStyle.Left,
                BackColor = ColorPanel,
                Padding = new Padding(12, 0, 8, 0)
            };
            _statusText = new Label
            {
                Dock = DockStyle.Fill,
                Font = new Font("Segoe UI", 10, FontStyle.Bold),
                ForeColor = ColorStopped,
                Text = "○ 已停止",
                TextAlign = ContentAlignment.MiddleLeft
            };
            _statusBadge.Controls.Add(_statusText);

            _infoLabel = new Label
            {
                Dock = DockStyle.Fill,
                Font = new Font("Segoe UI", 9.5f),
                ForeColor = ColorTextMain,
                TextAlign = ContentAlignment.MiddleLeft,
                Padding = new Padding(4, 0, 0, 0)
            };

            var buttonPanel = new Panel { Dock = DockStyle.Right, Width = 320, BackColor = ColorPanel };
            buttonPanel.Padding = new Padding(0, 8, 8, 8);

            _btnStart = new FlatButton("▶ 启动", ColorPrimary, ColorPrimaryDark);
            _btnStop = new FlatButton("■ 停止", ColorDanger, ColorDangerDark);
            _btnRunAll = new FlatButton("⤴ 一键执行", ColorNeutral, ColorNeutralDark);
            _btnClear = new FlatButton("清屏", Color.FromArgb(225, 225, 225), Color.FromArgb(200, 200, 200))
            {
                ForeColor = ColorTextMain
            };

            int x = 8;
            foreach (var b in new[] { _btnStart, _btnStop, _btnRunAll, _btnClear })
            {
                b.Location = new Point(x, 8);
                b.Size = new Size(72, 28);
                x += 76;
            }
            _btnClear.Size = new Size(56, 28);

            _btnStart.Click += (s, e) => StartSession();
            _btnStop.Click += (s, e) => StopSession();
            _btnRunAll.Click += (s, e) => RunAutoStartCommands();
            _btnClear.Click += (s, e) => _output.Clear();

            buttonPanel.Controls.AddRange(new Control[] { _btnStart, _btnStop, _btnRunAll, _btnClear });

            _topBar.Controls.Add(buttonPanel);
            _topBar.Controls.Add(_infoLabel);
            _topBar.Controls.Add(_statusBadge);
        }

        // ====================================================================
        // StatusBar（底部）
        // ====================================================================
        private void BuildStatusBar()
        {
            _statusBar = new Panel { Height = 24, BackColor = Color.FromArgb(244, 244, 244), Padding = new Padding(0) };
            _statusBar.Paint += (s, e) =>
            {
                using (var pen = new Pen(ColorBorder))
                    e.Graphics.DrawLine(pen, 0, 0, _statusBar.Width, 0);
            };
            _statusDetail = new Label
            {
                Dock = DockStyle.Fill,
                Font = new Font("Segoe UI", 8.5f),
                ForeColor = ColorTextWeak,
                TextAlign = ContentAlignment.MiddleLeft,
                Padding = new Padding(12, 0, 12, 0),
                Text = "尚未启动"
            };
            _statusBar.Controls.Add(_statusDetail);

            // 状态栏定时刷新"上次输出 xs 前"
            var timer = new Timer { Interval = 1000 };
            timer.Tick += (s, e) => RefreshStatusBar();
            timer.Start();
        }

        // ====================================================================
        // Split（命令列表 + 终端）
        // ====================================================================
        private void BuildSplit()
        {
            _split = new SplitContainer
            {
                Orientation = Orientation.Vertical,
                SplitterDistance = 300,
                FixedPanel = FixedPanel.Panel1,
                Panel1MinSize = 220,
                BackColor = ColorBorder,  // 分隔条颜色
                SplitterWidth = 1
            };

            // ===== 左侧 =====
            _leftPanel = new Panel { Dock = DockStyle.Fill, BackColor = ColorPanel, Padding = new Padding(0) };

            _txtSearch = new TextBox
            {
                Dock = DockStyle.Top,
                Height = 30,
                Font = new Font("Segoe UI", 9.5f),
                BorderStyle = BorderStyle.FixedSingle,
                ForeColor = ColorTextWeak,
                Text = "🔍 搜索命令…"
            };
            _txtSearch.GotFocus += (s, e) => { if (_txtSearch.Text.StartsWith("🔍")) { _txtSearch.Text = ""; _txtSearch.ForeColor = ColorTextMain; } };
            _txtSearch.LostFocus += (s, e) => { if (string.IsNullOrWhiteSpace(_txtSearch.Text)) { _txtSearch.Text = "🔍 搜索命令…"; _txtSearch.ForeColor = ColorTextWeak; } };
            _txtSearch.TextChanged += (s, e) =>
            {
                if (!_txtSearch.Focused) return;
                BindCommandList(_txtSearch.Text);
            };

            _cmdList = new ListView
            {
                Dock = DockStyle.Fill,
                View = View.Details,
                FullRowSelect = true,
                GridLines = false,
                HideSelection = false,
                MultiSelect = false,
                ShowItemToolTips = true,
                Font = new Font("Segoe UI", 9.5f),
                BackColor = ColorPanel,
                BorderStyle = BorderStyle.None,
                OwnerDraw = false
            };
            _cmdList.Columns.Add("", 24);   // 星标列
            _cmdList.Columns.Add("名称", 110);
            _cmdList.Columns.Add("命令", 320);
            _cmdList.Columns.Add("目录", 80);

            _cmdIcons = new ImageList { ColorDepth = ColorDepth.Depth32Bit, ImageSize = new Size(16, 16) };
            using (var bmp = new Bitmap(16, 16))
            using (var g = Graphics.FromImage(bmp))
            {
                g.SmoothingMode = SmoothingMode.AntiAlias;
                using (var brush = new SolidBrush(ColorStar))
                    g.FillEllipse(brush, 2, 2, 12, 12);
                _cmdIcons.Images.Add("star", bmp);
            }
            _cmdList.SmallImageList = _cmdIcons;

            _cmdList.DoubleClick += (s, e) => SendSelectedCommand();
            _cmdList.KeyDown += (s, e) =>
            {
                if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; SendSelectedCommand(); }
                else if (e.KeyCode == Keys.Delete && SelectedCommand != null) { e.SuppressKeyPress = true; RequestDeleteCommand(SelectedCommand); }
            };

            // 右键菜单
            var ctx = new ContextMenuStrip();
            ctx.Items.Add("▶ 运行该命令", null, (s, e) => SendSelectedCommand());
            ctx.Items.Add(new ToolStripSeparator());
            ctx.Items.Add("✎ 编辑命令", null, (s, e) => { if (SelectedCommand != null) CommandEditRequested?.Invoke(SelectedCommand); });
            ctx.Items.Add("🗑 删除命令", null, (s, e) => { if (SelectedCommand != null) RequestDeleteCommand(SelectedCommand); });
            ctx.Items.Add(new ToolStripSeparator());
            ctx.Items.Add("＋ 新增命令", null, (s, e) => CommandAddRequested?.Invoke());
            _cmdList.ContextMenuStrip = ctx;

            _leftPanel.Controls.Add(_cmdList);
            _leftPanel.Controls.Add(_txtSearch);

            _split.Panel1.Controls.Add(_leftPanel);

            // ===== 右侧 =====
            _output = new RichTextBox
            {
                Dock = DockStyle.Fill,
                BackColor = ColorTerminalBg,
                ForeColor = ColorTerminalFg,
                Font = new Font("Cascadia Mono, Consolas, Courier New", 10f),
                ReadOnly = true,
                ScrollBars = RichTextBoxScrollBars.Both,
                WordWrap = false,
                HideSelection = true,
                BorderStyle = BorderStyle.None
            };
            _split.Panel2.Controls.Add(_output);
        }

        // ====================================================================
        // BottomBar（命令输入）
        // ====================================================================
        private void BuildBottomBar()
        {
            _bottomBar = new Panel { Height = 40, BackColor = ColorPanel, Padding = new Padding(0) };
            _bottomBar.Paint += (s, e) =>
            {
                using (var pen = new Pen(ColorBorder))
                    e.Graphics.DrawLine(pen, 0, 0, _bottomBar.Width, 0);
            };

            _customInput = new TextBox
            {
                Dock = DockStyle.Fill,
                Font = new Font("Cascadia Mono, Consolas, Courier New", 10f),
                BorderStyle = BorderStyle.FixedSingle
            };
            _customInput.KeyDown += (s, e) =>
            {
                if (e.KeyCode == Keys.Enter && !string.IsNullOrWhiteSpace(_customInput.Text))
                {
                    e.SuppressKeyPress = true;
                    SendCustom(_customInput.Text);
                }
            };

            var buttonPanel = new Panel { Dock = DockStyle.Right, Width = 90, BackColor = ColorPanel };
            buttonPanel.Padding = new Padding(4, 4, 8, 4);
            _btnSend = new FlatButton("发送 ↵", ColorPrimary, ColorPrimaryDark)
            {
                Dock = DockStyle.Fill
            };
            _btnSend.Click += (s, e) => { if (!string.IsNullOrWhiteSpace(_customInput.Text)) SendCustom(_customInput.Text); };
            buttonPanel.Controls.Add(_btnSend);

            _bottomBar.Controls.Add(_customInput);
            _bottomBar.Controls.Add(buttonPanel);
        }

        // ====================================================================
        // 命令列表
        // ====================================================================
        public void RefreshCommandList() => BindCommandList(_txtSearch?.Text);

        private void BindCommandList(string filter = "")
        {
            _cmdList.BeginUpdate();
            _cmdList.Items.Clear();
            _cmdList.Groups.Clear();

            var commands = _project.Commands ?? new List<CommandEntry>();
            var filtered = string.IsNullOrWhiteSpace(filter) || filter.StartsWith("🔍")
                ? commands.ToList()
                : commands.Where(c =>
                    (c.Name ?? "").IndexOf(filter, StringComparison.OrdinalIgnoreCase) >= 0 ||
                    (c.Command ?? "").IndexOf(filter, StringComparison.OrdinalIgnoreCase) >= 0).ToList();

            // 按 Group 分组
            var groups = filtered.GroupBy(c => string.IsNullOrEmpty(c.Group) ? "(未分组)" : c.Group);
            foreach (var g in groups)
            {
                var grp = new ListViewGroup(g.Key);
                _cmdList.Groups.Add(grp);
                foreach (var c in g)
                {
                    var item = new ListViewItem(new string[]
                    {
                        c.RunOnStartup ? "★" : "",
                        c.Name ?? "",
                        Truncate(c.Command ?? "", 60),
                        c.WorkingDirectory ?? ""
                    })
                    {
                        Tag = c,
                        Group = grp,
                        ToolTipText = $"{c.Name}\r\n{c.Command}\r\n{(string.IsNullOrEmpty(c.WorkingDirectory) ? "(继承项目目录)" : c.WorkingDirectory)}"
                    };
                    if (c.RunOnStartup)
                    {
                        item.ImageKey = "star";
                        item.ForeColor = Color.FromArgb(155, 110, 0);
                    }
                    _cmdList.Items.Add(item);
                }
            }

            _cmdList.EndUpdate();
        }

        private static string Truncate(string s, int n)
            => string.IsNullOrEmpty(s) ? "" : (s.Length <= n ? s : s.Substring(0, n) + "…");

        private void SendSelectedCommand()
        {
            var cmd = SelectedCommand;
            if (cmd == null) return;
            EnsureRunner();
            if (_runner == null || !_runner.IsRunning)
            {
                AppendAnsi("[!] 会话未启动，请先点击「▶ 启动」\n", Color.OrangeRed);
                return;
            }
            var dir = string.IsNullOrWhiteSpace(cmd.WorkingDirectory) ? null : cmd.WorkingDirectory;
            AppendAnsi($"> {cmd.Name}: {cmd.Command}\n", Color.SkyBlue);
            _runner.Send(cmd.Command, dir);
            CommandSendRequested?.Invoke($"{cmd.Name}: {cmd.Command}");
        }

        private void SendCustom(string text)
        {
            EnsureRunner();
            if (_runner == null || !_runner.IsRunning)
            {
                AppendAnsi("[!] 会话未启动，请先点击「▶ 启动」\n", Color.OrangeRed);
                return;
            }
            AppendAnsi($"> {text}\n", Color.SkyBlue);
            _runner.Send(text, _project.WorkingDirectory);
            CommandSendRequested?.Invoke(text);
            _customInput.Clear();
        }

        private void RequestDeleteCommand(CommandEntry cmd)
        {
            CommandDeleteRequested?.Invoke(cmd);
        }

        // ====================================================================
        // 会话生命周期
        // ====================================================================
        private void EnsureRunner()
        {
            if (_runner != null && _runner.IsRunning) return;
            // 使用 ProjectManager 提供的共享 runner（Web 状态 API 也读它），避免状态分裂
            var shared = _manager.GetOrCreateRunner(_project.Id);
            if (shared == null) return;
            if (_runner == shared) return; // 已经订阅过
            _runner = shared;
            _runner.OutputLine += line => BeginInvoke(new Action(() =>
            {
                AppendAnsi(line + "\n", ColorTerminalFg);
                _lastOutputAt = DateTime.Now;
            }));
            _runner.ErrorLine += line => BeginInvoke(new Action(() =>
            {
                AppendAnsi(line + "\n", Color.LightSalmon);
                _lastOutputAt = DateTime.Now;
            }));
            _runner.Exited += code => BeginInvoke(new Action(() =>
            {
                AppendAnsi($"[exited code={code}]\n", Color.Gray);
                RefreshState();
                SessionStateChanged?.Invoke(false);
            }));
        }

        public void StartSession()
        {
            EnsureRunner();
            if (_runner.IsRunning) return;
            AppendAnsi($"[start] powershell @ '{_project.WorkingDirectory}'\n", Color.LightGreen);
            var ok = _runner.Start(_project.WorkingDirectory);
            if (!ok)
            {
                AppendAnsi("[!] 启动失败\n", Color.OrangeRed);
                SessionStateChanged?.Invoke(false);
            }
            else
            {
                _startedAt = DateTime.Now;
                SessionStateChanged?.Invoke(true);
            }
            RefreshState();
        }

        public void StopSession()
        {
            if (_runner == null) return;
            AppendAnsi("[stop]\n", Color.Khaki);
            _runner.Stop();
            RefreshState();
            SessionStateChanged?.Invoke(false);
        }

        public void RunAutoStartCommands()
        {
            EnsureRunner();
            if (_runner == null || !_runner.IsRunning)
            {
                AppendAnsi("[!] 会话未启动，请先点击「▶ 启动」\n", Color.OrangeRed);
                return;
            }
            var commands = (_project.Commands ?? new List<CommandEntry>()).Where(c => c.RunOnStartup).ToList();
            if (commands.Count == 0)
            {
                AppendAnsi("[!] 该项目没有 ★ 命令\n", Color.OrangeRed);
                return;
            }
            AppendAnsi($"[auto-run] 执行 {commands.Count} 条 ★ 命令\n", Color.LightGreen);
            foreach (var c in commands)
            {
                var dir = string.IsNullOrWhiteSpace(c.WorkingDirectory) ? null : c.WorkingDirectory;
                AppendAnsi($"> {c.Name}: {c.Command}\n", Color.SkyBlue);
                _runner.Send(c.Command, dir);
                CommandSendRequested?.Invoke($"[auto] {c.Name}: {c.Command}");
            }
        }

        public void StopOnClose()
        {
            try { _runner?.Dispose(); } catch { }
        }

        /// <summary>清空终端输出（公开方法，供 MainForm 快捷键 Ctrl+L 调用）。</summary>
        public void ClearOutput() => _output.Clear();

        /// <summary>聚焦到命令搜索框（公开方法，供 MainForm 快捷键 Ctrl+F 调用）。</summary>
        public void FocusSearch() => _txtSearch.Focus();

        // ====================================================================
        // 终端输出
        // ====================================================================
        private void AppendAnsi(string text, Color color)
        {
            _output.SelectionStart = _output.TextLength;
            _output.SelectionLength = 0;
            _output.SelectionColor = color;
            _output.AppendText(text);
            _output.SelectionColor = _output.ForeColor;
            _output.ScrollToCaret();
        }

        // ====================================================================
        // 状态刷新
        // ====================================================================
        private void RefreshState()
        {
            var running = _runner != null && _runner.IsRunning;
            if (running)
            {
                _statusText.Text = "● 运行中";
                _statusText.ForeColor = ColorRunning;
                _infoLabel.Text = $"{_project.Name}   · PID {_runner.ProcessId}   · {_project.WorkingDirectory}";
                _btnStart.Enabled = false;
                _btnStop.Enabled = true;
                _btnRunAll.Enabled = true;
            }
            else
            {
                _statusText.Text = "○ 已停止";
                _statusText.ForeColor = ColorStopped;
                _infoLabel.Text = $"{_project.Name}   · 已停止   · {_project.WorkingDirectory}";
                _btnStart.Enabled = true;
                _btnStop.Enabled = false;
                _btnRunAll.Enabled = false;
            }
            RefreshStatusBar();
        }

        private void RefreshStatusBar()
        {
            if (_runner != null && _runner.IsRunning)
            {
                var dur = DateTime.Now - _startedAt;
                var lastGap = _lastOutputAt == default(DateTime)
                    ? "-"
                    : ((DateTime.Now - _lastOutputAt).TotalSeconds < 1 ? "刚刚" : $"{(int)(DateTime.Now - _lastOutputAt).TotalSeconds}s 前");
                _statusDetail.Text = $"启动于 {_startedAt:HH:mm:ss}   ·   已运行 {dur.Hours:D2}:{dur.Minutes:D2}:{dur.Seconds:D2}   ·   上次输出 {lastGap}";
            }
            else
            {
                _statusDetail.Text = "尚未启动   ·   提示：单击「▶ 启动」拉起 PowerShell 会话，「⤴ 一键执行」批量跑 ★ 命令";
            }
        }
    }

    // ============================================================================
    // 自绘扁平按钮（Modern Flat）
    // ============================================================================
    /// <summary>
    /// 自绘扁平按钮。常态显示填充色，Hover 加深，Press 再深一点。
    /// 圆角 4px，带细微边框，整体观感接近 VS / 现代 Web 风格。
    /// </summary>
    internal class FlatButton : Button
    {
        private Color _baseColor;
        private Color _hoverColor;
        private bool _hover;

        public FlatButton(string text, Color baseColor, Color hoverColor)
        {
            Text = text;
            _baseColor = baseColor;
            _hoverColor = hoverColor;
            FlatStyle = FlatStyle.Flat;
            FlatAppearance.BorderSize = 0;
            BackColor = baseColor;
            ForeColor = Color.White;
            Font = new Font("Segoe UI", 9f, FontStyle.Bold);
            Cursor = Cursors.Hand;
            DoubleBuffered = true;
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true);
        }

        protected override void OnMouseEnter(EventArgs e) { _hover = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { _hover = false; Invalidate(); base.OnMouseLeave(e); }

        protected override void OnPaint(PaintEventArgs e)
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            var rect = new Rectangle(0, 0, Width, Height);
            using (var path = RoundedRect(rect, 4))
            {
                var fill = Enabled ? (_hover || (MouseButtons & MouseButtons.Left) != 0 ? _hoverColor : _baseColor) : Color.FromArgb(200, 200, 200);
                using (var brush = new SolidBrush(fill))
                    e.Graphics.FillPath(brush, path);
            }
            TextRenderer.DrawText(e.Graphics, Text, Font, rect, ForeColor,
                TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);
        }

        private static GraphicsPath RoundedRect(Rectangle r, int radius)
        {
            var path = new GraphicsPath();
            int d = radius * 2;
            path.AddArc(r.X, r.Y, d, d, 180, 90);
            path.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            path.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
            path.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            path.CloseFigure();
            return path;
        }
    }
}
