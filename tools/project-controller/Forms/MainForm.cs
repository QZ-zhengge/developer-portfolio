using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Linq;
using System.Windows.Forms;
using Project_Controller.Models;
using Project_Controller.Services;

namespace Project_Controller.Forms
{
    /// <summary>
    /// 主窗体：
    ///   - 顶部 MenuStrip + 自绘工具栏（启动全部会话 / 一键执行 / 全部停止 / 重新加载）
    ///   - 中部 TabControl（自绘 Tab，每个 Tab 显示项目名 + 状态徽章 + 颜色点）
    ///   - 底部 StatusStrip（全局状态 / Web URL / 当前时间）
    ///   - 快捷键：Ctrl+Shift+S 启动全部 / Ctrl+Shift+R 一键执行 / Ctrl+Shift+X 全部停止
    /// </summary>
    public class MainForm : Form
    {
        // —— 配色 ——
        private static readonly Color ColorBg = Color.FromArgb(250, 250, 250);
        private static readonly Color ColorPanel = Color.White;
        private static readonly Color ColorBorder = Color.FromArgb(229, 229, 229);
        private static readonly Color ColorTextMain = Color.FromArgb(31, 31, 31);
        private static readonly Color ColorTextWeak = Color.FromArgb(110, 110, 110);
        private static readonly Color ColorTabActive = Color.White;
        private static readonly Color ColorTabInactive = Color.FromArgb(244, 244, 244);
        private static readonly Color ColorRunning = Color.FromArgb(16, 124, 16);
        private static readonly Color ColorStopped = Color.FromArgb(138, 138, 138);
        private static readonly Color ColorPrimary = Color.FromArgb(0, 120, 212);
        private static readonly Color ColorPrimaryDark = Color.FromArgb(0, 90, 158);
        private static readonly Color ColorDanger = Color.FromArgb(209, 52, 56);
        private static readonly Color ColorDangerDark = Color.FromArgb(164, 38, 44);
        private static readonly Color ColorNeutral = Color.FromArgb(96, 94, 92);
        private static readonly Color ColorNeutralDark = Color.FromArgb(72, 70, 68);
        private static readonly Color ColorStar = Color.FromArgb(255, 185, 0);

        private readonly ProjectManager _manager;
        private readonly WebServer _webServer;
        private readonly string _webRoot;

        private MenuStrip _menu;
        private ToolStrip _toolbar;
        private FlatToolButton _tbStartAll;
        private FlatToolButton _tbRunAll;
        private FlatToolButton _tbStopAll;
        private FlatToolButton _tbReload;
        private FlatToolButton _tbOpenWeb;
        private ToolStripLabel _tbSummary;
        private Timer _clockTimer;

        private TabControl _tabs;
        private StatusStrip _statusStrip;
        private ToolStripStatusLabel _statusLeft;
        private ToolStripStatusLabel _statusRight;
        private ToolStripStatusLabel _statusClock;

        public MainForm(ProjectManager manager, WebServer webServer, string webRoot)
        {
            _manager = manager;
            _webServer = webServer;
            _webRoot = webRoot;

            Text = "Project Controller";
            Width = 1200;
            Height = 760;
            StartPosition = FormStartPosition.CenterScreen;
            MinimumSize = new Size(820, 520);
            Font = new Font("Segoe UI", 9f);
            BackColor = ColorBg;
            KeyPreview = true;

            BuildMenu();
            BuildToolbar();
            BuildTabs();
            BuildStatusStrip();
            RegisterShortcuts();

            LoadProjectsToTabs();

            FormClosing += OnFormClosing;
            Shown += (s, e) => _statusLeft.Text = $"就绪 · {_tabs.TabPages.Count} 个项目 · Web {_webServer.BaseUrl}";
        }

        // ====================================================================
        // 菜单
        // ====================================================================
        private void BuildMenu()
        {
            _menu = new MenuStrip { Dock = DockStyle.Top, Renderer = new FlatMenuRenderer() };
            var fileMenu = new ToolStripMenuItem("文件(&F)");
            fileMenu.DropDownItems.AddRange(new ToolStripItem[] {
                new ToolStripMenuItem("新建项目(&N)", null, (s, e) => OnNewProject()),
                new ToolStripMenuItem("编辑当前项目(&E)", null, (s, e) => OnEditCurrentProject()),
                new ToolStripMenuItem("删除当前项目(&D)", null, (s, e) => OnDeleteCurrentProject()),
                new ToolStripSeparator(),
                new ToolStripMenuItem("打开状态网页(&W)", null, (s, e) => OpenUrl(_webServer.BaseUrl)),
                new ToolStripSeparator(),
                new ToolStripMenuItem("退出(&X)", null, (s, e) => Close()),
            });

            var runMenu = new ToolStripMenuItem("运行(&R)");
            runMenu.DropDownItems.AddRange(new ToolStripItem[] {
                new ToolStripMenuItem("启动全部会话(&A)", null, (s, e) => StartAllSessions()),
                new ToolStripMenuItem("一键执行 ★ 命令(&R)", null, (s, e) => RunAllAutoStartCommands()),
                new ToolStripMenuItem("全部停止(&S)", null, (s, e) => StopAllSessions()),
            });

            var cmdMenu = new ToolStripMenuItem("命令(&C)");
            cmdMenu.DropDownItems.AddRange(new ToolStripItem[] {
                new ToolStripMenuItem("新增命令(&N)", null, (s, e) => OnAddCommand()),
                new ToolStripMenuItem("编辑选中命令(&E)", null, (s, e) => OnEditCommand()),
                new ToolStripMenuItem("删除选中命令(&D)", null, (s, e) => OnDeleteCommand()),
            });

            var helpMenu = new ToolStripMenuItem("帮助(&H)");
            helpMenu.DropDownItems.Add(new ToolStripMenuItem("关于(&A)", null, (s, e) => ShowAbout()));

            _menu.Items.AddRange(new ToolStripItem[] { fileMenu, runMenu, cmdMenu, helpMenu });
            MainMenuStrip = _menu;
            Controls.Add(_menu);
        }

        // ====================================================================
        // 工具栏
        // ====================================================================
        private void BuildToolbar()
        {
            _toolbar = new ToolStrip { Dock = DockStyle.Top, GripStyle = ToolStripGripStyle.Hidden, Renderer = new FlatMenuRenderer(), Height = 44, Padding = new Padding(8, 6, 8, 6) };

            _tbStartAll = new FlatToolButton("▶ 启动全部会话", ColorPrimary, ColorPrimaryDark);
            _tbRunAll = new FlatToolButton("⤴ 一键执行 ★ 命令", ColorNeutral, ColorNeutralDark);
            _tbStopAll = new FlatToolButton("■ 全部停止", ColorDanger, ColorDangerDark);
            _tbReload = new FlatToolButton("⟳ 重新加载", Color.FromArgb(225, 225, 225), Color.FromArgb(200, 200, 200)) { ForeColor = ColorTextMain };
            _tbOpenWeb = new FlatToolButton("🌐 状态网页", Color.FromArgb(225, 225, 225), Color.FromArgb(200, 200, 200)) { ForeColor = ColorTextMain };

            _tbStartAll.Click += (s, e) => StartAllSessions();
            _tbRunAll.Click += (s, e) => RunAllAutoStartCommands();
            _tbStopAll.Click += (s, e) => StopAllSessions();
            _tbReload.Click += (s, e) => ReloadFromDisk();
            _tbOpenWeb.Click += (s, e) => OpenUrl(_webServer.BaseUrl);

            _tbSummary = new ToolStripStatusLabel("") { Font = new Font("Segoe UI", 9f, FontStyle.Bold), ForeColor = ColorTextMain, Alignment = ToolStripItemAlignment.Right, Spring = true, TextAlign = ContentAlignment.MiddleRight };

            _toolbar.Items.AddRange(new ToolStripItem[] {
                _tbStartAll, _tbRunAll, _tbStopAll, new ToolStripSeparator(), _tbReload, _tbOpenWeb, _tbSummary
            });
            Controls.Add(_toolbar);
        }

        // ====================================================================
        // TabControl（自绘）
        // ====================================================================
        private void BuildTabs()
        {
            _tabs = new TabControl
            {
                Dock = DockStyle.Fill,
                Padding = new Point(12, 6),
                Font = new Font("Segoe UI", 9.5f),
                DrawMode = TabDrawMode.OwnerDrawFixed,
                SizeMode = TabSizeMode.Normal,
                ItemSize = new Size(160, 30)
            };
            _tabs.DrawItem += Tabs_DrawItem;
            _tabs.SelectedIndexChanged += (s, e) => RefreshSummary();
            _tabs.Deselected += (s, e) => RefreshSummary();
            Controls.Add(_tabs);
        }

        private void Tabs_DrawItem(object sender, DrawItemEventArgs e)
        {
            var page = _tabs.TabPages[e.Index];
            var tab = FindTab(page.Tag as string);
            var isActive = (e.Index == _tabs.SelectedIndex);
            var bounds = e.Bounds;

            // 背景
            var bg = isActive ? ColorTabActive : ColorTabInactive;
            using (var brush = new SolidBrush(bg))
                e.Graphics.FillRectangle(brush, bounds);

            // 顶部分割线
            using (var pen = new Pen(ColorBorder))
                e.Graphics.DrawLine(pen, bounds.Left, bounds.Top, bounds.Right, bounds.Top);

            // 选中时下边框强调（用主色）
            if (isActive)
            {
                using (var pen = new Pen(ColorPrimary, 2))
                    e.Graphics.DrawLine(pen, bounds.Left, bounds.Bottom - 1, bounds.Right, bounds.Bottom - 1);
            }

            // 颜色徽章（左侧 4px 色条，用 Project.Color）
            var project = _manager.Get(page.Tag as string);
            var stripColor = Color.FromArgb(0, 120, 212);
            if (project != null && !string.IsNullOrEmpty(project.Color))
            {
                try { stripColor = ColorTranslator.FromHtml(project.Color); } catch { }
            }
            using (var brush = new SolidBrush(stripColor))
                e.Graphics.FillRectangle(brush, bounds.Left, bounds.Top, 4, bounds.Height);

            // 状态圆点（基于 ProjectTab.IsRunning）
            var stateDotColor = (tab != null && tab.IsRunning) ? ColorRunning : ColorStopped;
            var dotRect = new Rectangle(bounds.Left + 12, bounds.Top + (bounds.Height - 12) / 2, 12, 12);
            using (var brush = new SolidBrush(stateDotColor))
                e.Graphics.FillEllipse(brush, dotRect);

            // 标题文字
            var textRect = new Rectangle(bounds.Left + 28, bounds.Top, bounds.Width - 32, bounds.Height);
            var font = new Font("Segoe UI", isActive ? 9.5f : 9f, isActive ? FontStyle.Bold : FontStyle.Regular);
            TextRenderer.DrawText(e.Graphics, page.Text, font, textRect,
                isActive ? ColorTextMain : ColorTextWeak,
                TextFormatFlags.Left | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis);

            // AutoStart 星标（标题右侧）
            if (project != null && project.AutoStart)
            {
                var starRect = new Rectangle(bounds.Right - 16, bounds.Top + (bounds.Height - 14) / 2, 12, 14);
                TextRenderer.DrawText(e.Graphics, "★", new Font("Segoe UI", 10), starRect,
                    ColorStar, TextFormatFlags.Left | TextFormatFlags.VerticalCenter);
            }

            e.DrawFocusRectangle();
        }

        // ====================================================================
        // StatusStrip
        // ====================================================================
        private void BuildStatusStrip()
        {
            _statusStrip = new StatusStrip { BackColor = Color.FromArgb(244, 244, 244) };
            _statusLeft = new ToolStripStatusLabel("就绪") { Spring = false, ForeColor = ColorTextMain };
            _statusRight = new ToolStripStatusLabel($"Web: {_webServer.BaseUrl}")
            {
                Spring = true,
                TextAlign = ContentAlignment.MiddleRight,
                ForeColor = ColorTextWeak
            };
            _statusClock = new ToolStripStatusLabel(DateTime.Now.ToString("HH:mm:ss")) { ForeColor = ColorTextWeak };
            _statusStrip.Items.AddRange(new ToolStripItem[] { _statusLeft, _statusRight, _statusClock });
            Controls.Add(_statusStrip);

            _clockTimer = new Timer { Interval = 1000 };
            _clockTimer.Tick += (s, e) => _statusClock.Text = DateTime.Now.ToString("HH:mm:ss");
            _clockTimer.Start();
        }

        // ====================================================================
        // 快捷键
        // ====================================================================
        private void RegisterShortcuts()
        {
            KeyDown += (s, e) =>
            {
                if (e.Control && e.Shift && e.KeyCode == Keys.S) { StartAllSessions(); e.SuppressKeyPress = true; }
                else if (e.Control && e.Shift && e.KeyCode == Keys.R) { RunAllAutoStartCommands(); e.SuppressKeyPress = true; }
                else if (e.Control && e.Shift && e.KeyCode == Keys.X) { StopAllSessions(); e.SuppressKeyPress = true; }
                else if (e.Control && e.KeyCode == Keys.L) { ClearCurrentOutput(); e.SuppressKeyPress = true; }
                else if (e.Control && e.KeyCode == Keys.F) { FocusSearch(); e.SuppressKeyPress = true; }
            };
        }

        private void ClearCurrentOutput()
        {
            CurrentTab()?.ClearOutput();
        }

        private void FocusSearch()
        {
            CurrentTab()?.FocusSearch();
        }

        // ====================================================================
        // 标签页管理
        // ====================================================================
        private void LoadProjectsToTabs()
        {
            _tabs.TabPages.Clear();
            foreach (var p in _manager.GetAll())
            {
                AddOrUpdateTab(p);
            }
            RefreshSummary();
        }

        private void AddOrUpdateTab(Project p)
        {
            var existing = FindTab(p.Id);
            if (existing != null)
            {
                existing.RefreshCommandList();
                var existingPage = _tabs.TabPages.Cast<TabPage>().FirstOrDefault(pg => (pg.Tag as string) == p.Id);
                if (existingPage != null) existingPage.Text = p.Name;
                _tabs.Invalidate(false);
                return;
            }
            var tab = new ProjectTab(p, _manager);
            tab.CommandSendRequested += cmd => _statusLeft.Text = $"[已发送] {Truncate(cmd, 80)}";
            tab.CommandAddRequested += () => OnAddCommand();
            tab.CommandEditRequested += cmd => OnEditSpecificCommand(cmd);
            tab.CommandDeleteRequested += cmd => OnDeleteSpecificCommand(cmd);
            tab.SessionStateChanged += isRunning =>
            {
                if (isRunning) _runningCount++; else _runningCount = Math.Max(0, _runningCount - 1);
                BeginInvoke(new Action(() =>
                {
                    _tabs.Invalidate(false);
                    RefreshSummary();
                }));
            };

            var page = new TabPage(p.Name) { Tag = p.Id };
            page.Controls.Add(tab);
            _tabs.TabPages.Add(page);
            _tabs.Invalidate(false);
        }

        private ProjectTab FindTab(string projectId)
        {
            foreach (TabPage page in _tabs.TabPages)
            {
                foreach (Control c in page.Controls)
                {
                    if (c is ProjectTab pt && pt.ProjectId == projectId) return pt;
                }
            }
            return null;
        }

        private ProjectTab CurrentTab()
        {
            if (_tabs.SelectedTab == null) return null;
            foreach (Control c in _tabs.SelectedTab.Controls)
                if (c is ProjectTab pt) return pt;
            return null;
        }

        private void RefreshSummary()
        {
            int total = _tabs.TabPages.Count;
            int running = CountRunningTabs();
            _tbSummary.Text = total == 0
                ? "暂无项目"
                : $"{running} / {total} 个会话运行中   ·   {_tabs.SelectedTab?.Text ?? "(无选中)"}";
        }

        private int CountRunningTabs()
        {
            // 通过检测每个 tab 的 PowerShellRunner IsRunning 不可达——改用进程名匹配或反射读取 _runner
            // 简化：监听 ProjectStatusChanged 事件维护一个 running 计数 Set
            return _runningCount;
        }

        private int _runningCount;

        // ====================================================================
        // 一键启停三档动作
        // ====================================================================
        private void StartAllSessions()
        {
            int n = _manager.StartAllSessions();
            _statusLeft.Text = $"已启动 {n} 个项目会话";
        }

        private void RunAllAutoStartCommands()
        {
            int sessions = _manager.StartAllSessions();
            int cmds = _manager.RunAllAutoStartCommands();
            _statusLeft.Text = $"已执行 {cmds} 条 ★ 命令（{sessions} 个会话已启动）";
        }

        private void StopAllSessions()
        {
            int n = _manager.StopAllSessions();
            _statusLeft.Text = $"已停止 {n} 个项目会话";
            _tabs.Invalidate(false);
        }

        private void ReloadFromDisk()
        {
            // 简单方案：从磁盘重新加载并刷新所有 tab
            // 项目级重载比较复杂（涉及运行中会话），这里只刷新命令列表
            foreach (TabPage page in _tabs.TabPages)
            {
                foreach (Control c in page.Controls)
                    if (c is ProjectTab pt) pt.RefreshCommandList();
            }
            _statusLeft.Text = "已刷新命令列表";
        }

        // ====================================================================
        // 项目/命令增删改（菜单 + Tab 事件）
        // ====================================================================
        private void OnNewProject()
        {
            using (var dlg = new ProjectEditDialog(null))
            {
                if (dlg.ShowDialog(this) != DialogResult.OK) return;
                _manager.Add(dlg.Result);
                AddOrUpdateTab(_manager.Get(dlg.Result.Id));
                _statusLeft.Text = $"已新增项目：{dlg.Result.Name}";
                RefreshSummary();
            }
        }

        private void OnEditCurrentProject()
        {
            var tab = CurrentTab();
            if (tab == null) { MessageBox.Show("请先选择一个标签页"); return; }
            var p = _manager.Get(tab.ProjectId);
            using (var dlg = new ProjectEditDialog(p))
            {
                if (dlg.ShowDialog(this) != DialogResult.OK) return;
                _manager.Update(dlg.Result);
                _tabs.SelectedTab.Text = dlg.Result.Name;
                tab.RefreshCommandList();
                _tabs.Invalidate(false);
                _statusLeft.Text = $"已更新项目：{dlg.Result.Name}";
            }
        }

        private void OnDeleteCurrentProject()
        {
            var tab = CurrentTab();
            if (tab == null) { MessageBox.Show("请先选择一个标签页"); return; }
            var p = _manager.Get(tab.ProjectId);
            if (MessageBox.Show($"确定删除项目「{p.Name}」？此操作不可撤销。",
                "删除确认", MessageBoxButtons.OKCancel, MessageBoxIcon.Warning) != DialogResult.OK) return;
            tab.StopOnClose();
            _manager.Remove(p.Id);
            _tabs.TabPages.Remove(_tabs.SelectedTab);
            _statusLeft.Text = $"已删除项目：{p.Name}";
            RefreshSummary();
        }

        private void OnAddCommand()
        {
            var tab = CurrentTab();
            if (tab == null) { MessageBox.Show("请先选择一个标签页"); return; }
            var p = _manager.Get(tab.ProjectId);
            using (var dlg = new CommandEditDialog(null))
            {
                if (dlg.ShowDialog(this) != DialogResult.OK) return;
                p.Commands.Add(dlg.Result);
                _manager.Update(p);
                tab.RefreshCommandList();
                _statusLeft.Text = $"已新增命令：{dlg.Result.Name}";
            }
        }

        private void OnEditCommand()
        {
            var tab = CurrentTab();
            if (tab == null) { MessageBox.Show("请先选择一个标签页"); return; }
            var p = _manager.Get(tab.ProjectId);
            var idx = tab.SelectedCommandIndex;
            if (idx < 0 || idx >= p.Commands.Count) { MessageBox.Show("请先在左侧命令列表中选择一条命令"); return; }
            OnEditSpecificCommand(p.Commands[idx]);
        }

        private void OnEditSpecificCommand(CommandEntry cmd)
        {
            var tab = CurrentTab();
            if (tab == null) return;
            var p = _manager.Get(tab.ProjectId);
            var idx = p.Commands.FindIndex(c => c.Id == cmd.Id);
            if (idx < 0) return;
            using (var dlg = new CommandEditDialog(p.Commands[idx]))
            {
                if (dlg.ShowDialog(this) != DialogResult.OK) return;
                p.Commands[idx] = dlg.Result;
                _manager.Update(p);
                tab.RefreshCommandList();
                _statusLeft.Text = $"已更新命令：{dlg.Result.Name}";
            }
        }

        private void OnDeleteCommand()
        {
            var tab = CurrentTab();
            if (tab == null) { MessageBox.Show("请先选择一个标签页"); return; }
            var p = _manager.Get(tab.ProjectId);
            var idx = tab.SelectedCommandIndex;
            if (idx < 0 || idx >= p.Commands.Count) { MessageBox.Show("请先在左侧命令列表中选择一条命令"); return; }
            OnDeleteSpecificCommand(p.Commands[idx]);
        }

        private void OnDeleteSpecificCommand(CommandEntry cmd)
        {
            var tab = CurrentTab();
            if (tab == null) return;
            var p = _manager.Get(tab.ProjectId);
            var idx = p.Commands.FindIndex(c => c.Id == cmd.Id);
            if (idx < 0) return;
            if (MessageBox.Show($"确定删除命令「{cmd.Name}」？",
                "删除确认", MessageBoxButtons.OKCancel, MessageBoxIcon.Warning) != DialogResult.OK) return;
            p.Commands.RemoveAt(idx);
            _manager.Update(p);
            tab.RefreshCommandList();
            _statusLeft.Text = "已删除命令";
        }

        private void ShowAbout()
        {
            MessageBox.Show(this,
                "Project Controller\r\n" +
                "本地多项目 PowerShell 编排 + 远程状态面板\r\n\r\n" +
                $"Web 状态页：{_webServer.BaseUrl}\r\n" +
                $"数据文件：{_manager.Store.FilePath}\r\n" +
                $"Web 静态文件：{_webRoot}\r\n\r\n" +
                "快捷键：\r\n" +
                "  Ctrl+Shift+S  启动全部会话\r\n" +
                "  Ctrl+Shift+R  一键执行 ★ 命令\r\n" +
                "  Ctrl+Shift+X  全部停止\r\n" +
                "  Ctrl+L        清屏\r\n" +
                "  Ctrl+F        聚焦搜索",
                "关于", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }

        private void OpenUrl(string url)
        {
            try { System.Diagnostics.Process.Start(url); } catch { }
        }

        // ====================================================================
        // 关闭
        // ====================================================================
        private void OnFormClosing(object sender, FormClosingEventArgs e)
        {
            _manager.StopAllSessions();
        }

        private static string Truncate(string s, int n)
            => string.IsNullOrEmpty(s) ? "" : (s.Length <= n ? s : s.Substring(0, n) + "…");
    }

    // ============================================================================
    // 自绘 ToolStripRenderer（去掉灰色渐变，统一 Modern Flat 风格）
    // ============================================================================
    internal class FlatMenuRenderer : ToolStripProfessionalRenderer
    {
        private static readonly Color ColorBg = Color.FromArgb(250, 250, 250);
        private static readonly Color ColorBorder = Color.FromArgb(229, 229, 229);
        private static readonly Color ColorHover = Color.FromArgb(243, 243, 243);
        private static readonly Color ColorPressed = Color.FromArgb(232, 242, 252);
        private static readonly Color ColorPrimary = Color.FromArgb(0, 120, 212);

        public FlatMenuRenderer() : base(new FlatColorTable()) { }

        protected override void OnRenderToolStripBackground(ToolStripRenderEventArgs e)
        {
            e.Graphics.FillRectangle(new SolidBrush(ColorBg), e.AffectedBounds);
            // 底部一条线
            using (var pen = new Pen(ColorBorder))
                e.Graphics.DrawLine(pen, 0, e.AffectedBounds.Bottom - 1, e.AffectedBounds.Right, e.AffectedBounds.Bottom - 1);
        }

        protected override void OnRenderButtonBackground(ToolStripItemRenderEventArgs e)
        {
            var rect = new Rectangle(0, 0, e.Item.Width, e.Item.Height);
            var bg = e.Item.Pressed ? ColorPressed : (e.Item.Selected ? ColorHover : Color.Transparent);
            if (bg != Color.Transparent)
                e.Graphics.FillRectangle(new SolidBrush(bg), rect);
        }

        protected override void OnRenderMenuItemBackground(ToolStripItemRenderEventArgs e)
        {
            var rect = new Rectangle(0, 0, e.Item.Width, e.Item.Height);
            var bg = e.Item.Pressed ? ColorPressed : (e.Item.Selected ? ColorHover : Color.Transparent);
            if (bg != Color.Transparent)
                e.Graphics.FillRectangle(new SolidBrush(bg), rect);
        }

        protected override void OnRenderItemText(ToolStripItemTextRenderEventArgs e)
        {
            var color = e.Item.Enabled ? Color.FromArgb(31, 31, 31) : Color.FromArgb(160, 160, 160);
            e.TextColor = color;
            base.OnRenderItemText(e);
        }

        protected override void OnRenderSeparator(ToolStripSeparatorRenderEventArgs e)
        {
            var rect = new Rectangle(2, 3, e.Item.Width - 4, e.Item.Height - 6);
            using (var pen = new Pen(ColorBorder))
                e.Graphics.DrawLine(pen, rect.X, rect.Y + rect.Height / 2, rect.Right, rect.Y + rect.Height / 2);
        }
    }

    internal class FlatColorTable : ProfessionalColorTable
    {
        public override Color MenuItemBorder => Color.Transparent;
        public override Color MenuItemSelected => Color.FromArgb(243, 243, 243);
        public override Color MenuItemSelectedGradientBegin => Color.FromArgb(243, 243, 243);
        public override Color MenuItemSelectedGradientEnd => Color.FromArgb(243, 243, 243);
        public override Color ToolStripBorder => Color.FromArgb(229, 229, 229);
    }

    // ============================================================================
    // 自绘 ToolStripButton（Modern Flat 风格）
    // ============================================================================
    internal class FlatToolButton : ToolStripButton
    {
        private Color _baseColor;
        private Color _hoverColor;

        public FlatToolButton(string text, Color baseColor, Color hoverColor)
        {
            Text = text;
            _baseColor = baseColor;
            _hoverColor = hoverColor;
            ForeColor = Color.White;
            Font = new Font("Segoe UI", 9f, FontStyle.Bold);
            AutoSize = false;
            Size = new Size(140, 32);
            Margin = new Padding(2, 4, 2, 4);
            TextAlign = ContentAlignment.MiddleCenter;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            var rect = new Rectangle(0, 0, Width, Height);
            using (var path = RoundedRect(rect, 4))
            {
                var fill = Enabled ? (Pressed || Selected ? _hoverColor : _baseColor) : Color.FromArgb(200, 200, 200);
                if (ForeColor == Color.FromArgb(31, 31, 31))
                {
                    fill = Pressed ? Color.FromArgb(215, 215, 215) : (Selected ? Color.FromArgb(235, 235, 235) : Color.FromArgb(245, 245, 245));
                }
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
