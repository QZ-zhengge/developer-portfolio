using System;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using Project_Controller.Models;

namespace Project_Controller.Forms
{
    /// <summary>
    /// 新建/编辑命令对话框。字段：显示名、PowerShell 命令、工作目录(可选)、分组、RunOnStartup。
    /// WorkingDirectory 留空时继承项目级。
    /// </summary>
    public class CommandEditDialog : Form
    {  
        public CommandEntry Result { get; private set; }

        private TextBox _txtName;
        private TextBox _txtCommand;
        private TextBox _txtCwd;
        private Button _btnCwdBrowse;
        private TextBox _txtGroup;
        private CheckBox _chkAuto;
        private Button _btnOK;
        private Button _btnCancel;

        public CommandEditDialog(CommandEntry passingSource)
        {
            Text = passingSource == null ? "新增命令" : "编辑命令";
            FormBorderStyle = FormBorderStyle.FixedDialog;
            StartPosition = FormStartPosition.CenterParent;
            MinimizeBox = MaximizeBox = false;
            ShowInTaskbar = false;
            ClientSize = new Size(580, 320);
            Font = new Font("Segoe UI", 9f);

            var lblName = new Label { Text = "显示名", Left = 16, Top = 20, Width = 80 };
            _txtName = new TextBox { Left = 100, Top = 16, Width = 460 };

            var lblCmd = new Label { Text = "PowerShell 命令", Left = 16, Top = 56, Width = 100 };
            _txtCommand = new TextBox
            {
                Left = 16,
                Top = 78,
                Width = 544,
                Height = 110,
                Multiline = true,
                ScrollBars = ScrollBars.Vertical,
                Font = new Font("Cascadia Mono, Consolas, Courier New", 10f)
            };

            var lblCwd = new Label { Text = "工作目录(可选)", Left = 16, Top = 198, Width = 100 };
            _txtCwd = new TextBox { Left = 120, Top = 194, Width = 410 };
            _btnCwdBrowse = new Button { Text = "…", Left = 534, Top = 193, Width = 26 };
            _btnCwdBrowse.Click += (s, e) =>
            {
                using (var fbd = new FolderBrowserDialog())
                {
                    if (!string.IsNullOrWhiteSpace(_txtCwd.Text) && Directory.Exists(_txtCwd.Text))
                        fbd.SelectedPath = _txtCwd.Text;
                    if (fbd.ShowDialog(this) == DialogResult.OK) _txtCwd.Text = fbd.SelectedPath;
                }
            };
            var hintCwd = new Label
            {
                Text = "留空 = 继承项目工作目录。指定后仅对该命令生效。",
                Left = 120,
                Top = 218,
                ForeColor = Color.Gray,
                AutoSize = true
            };

            var lblGroup = new Label { Text = "分组(可选)", Left = 16, Top = 248, Width = 80 };
            _txtGroup = new TextBox { Left = 100, Top = 244, Width = 200 };

            _chkAuto = new CheckBox
            {
                Left = 320,
                Top = 244,
                Width = 220,
                Text = "★ 一键执行时自动运行"
            };

            _btnOK = new Button { Text = "确定", Left = 380, Top = 282, Width = 80, DialogResult = DialogResult.OK };
            _btnCancel = new Button { Text = "取消", Left = 470, Top = 282, Width = 80, DialogResult = DialogResult.Cancel };

            AcceptButton = _btnOK;
            CancelButton = _btnCancel;

            Controls.AddRange(new Control[] {
                lblName, _txtName,
                lblCmd, _txtCommand,
                lblCwd, _txtCwd, _btnCwdBrowse, hintCwd,
                lblGroup, _txtGroup, _chkAuto,
                _btnOK, _btnCancel
            });

            if (passingSource != null)
            {
                _txtName.Text = passingSource.Name;
                _txtCommand.Text = passingSource.Command;
                _txtCwd.Text = passingSource.WorkingDirectory;
                _txtGroup.Text = passingSource.Group;
                _chkAuto.Checked = passingSource.RunOnStartup;
                Result = passingSource;
            }

            _btnOK.Click += (s, e) =>
            {
                if (string.IsNullOrWhiteSpace(_txtName.Text))
                {
                    MessageBox.Show("请填写显示名"); _btnOK.DialogResult = DialogResult.None; return;
                }
                if (string.IsNullOrWhiteSpace(_txtCommand.Text))
                {
                    MessageBox.Show("请填写 PowerShell 命令"); _btnOK.DialogResult = DialogResult.None; return;
                }
                if (!string.IsNullOrWhiteSpace(_txtCwd.Text) && !Directory.Exists(_txtCwd.Text))
                {
                    if (MessageBox.Show("指定的工作目录不存在，仍要保存吗？", "提示",
                        MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                    {
                        _btnOK.DialogResult = DialogResult.None; return;
                    }
                }
                Result = new CommandEntry
                {
                    Id = passingSource?.Id,
                    Name = _txtName.Text.Trim(),
                    Command = _txtCommand.Text.Trim(),
                    WorkingDirectory = _txtCwd.Text.Trim(),
                    Group = _txtGroup.Text.Trim(),
                    RunOnStartup = _chkAuto.Checked
                };
            };
        }
    }
}
