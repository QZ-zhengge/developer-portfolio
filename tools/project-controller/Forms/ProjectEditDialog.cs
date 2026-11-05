using System;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using Project_Controller.Models;

namespace Project_Controller.Forms
{
    /// <summary>
    /// 新建/编辑项目对话框。字段：名称、工作目录、标签色、是否参与一键启动。
    /// passingSource 为 null → 新建；否则编辑。
    /// </summary>
    public class ProjectEditDialog : Form
    {
        public Project Result { get; private set; }

        private TextBox _txtName;
        private TextBox _txtDir;
        private CueTextBox _txtColor;
        private CheckBox _chkAutoStart;
        private Button _btnBrowse;
        private Button _btnOK;
        private Button _btnCancel;

        public ProjectEditDialog(Project passingSource)
        {
            Text = passingSource == null ? "新建项目" : "编辑项目";
            FormBorderStyle = FormBorderStyle.FixedDialog;
            StartPosition = FormStartPosition.CenterParent;
            MinimizeBox = MaximizeBox = false;
            ShowInTaskbar = false;
            ClientSize = new Size(540, 240);
            Font = new Font("Segoe UI", 9f);

            var lblName = new Label { Text = "名称", Left = 16, Top = 20, Width = 80 };
            _txtName = new TextBox { Left = 100, Top = 16, Width = 400 };

            var lblDir = new Label { Text = "工作目录", Left = 16, Top = 60, Width = 80 };
            _txtDir = new TextBox { Left = 100, Top = 56, Width = 370 };
            _btnBrowse = new Button { Text = "…", Left = 474, Top = 55, Width = 26 };
            _btnBrowse.Click += (s, e) =>
            {
                using (var fbd = new FolderBrowserDialog())
                {
                    if (!string.IsNullOrWhiteSpace(_txtDir.Text) && Directory.Exists(_txtDir.Text))
                        fbd.SelectedPath = _txtDir.Text;
                    if (fbd.ShowDialog(this) == DialogResult.OK) _txtDir.Text = fbd.SelectedPath;
                }
            };

            var lblColor = new Label { Text = "标签颜色", Left = 16, Top = 100, Width = 80 };
            _txtColor = new CueTextBox { Left = 100, Top = 96, Width = 120, PlaceholderText = "#RRGGBB" };
            var hint = new Label { Text = "（HEX 颜色，仅用于标签页前的小圆点提示）", Left = 230, Top = 100, ForeColor = Color.Gray, AutoSize = true };

            _chkAutoStart = new CheckBox
            {
                Left = 100,
                Top = 130,
                Width = 400,
                Text = "✓ 参与一键启动（取消则该项目在批量动作里被跳过）",
                Checked = true
            };

            _btnOK = new Button { Text = "确定", Left = 340, Top = 180, Width = 80, DialogResult = DialogResult.OK };
            _btnCancel = new Button { Text = "取消", Left = 430, Top = 180, Width = 80, DialogResult = DialogResult.Cancel };

            AcceptButton = _btnOK;
            CancelButton = _btnCancel;

            Controls.AddRange(new Control[] {
                lblName, _txtName,
                lblDir, _txtDir, _btnBrowse,
                lblColor, _txtColor, hint,
                _chkAutoStart,
                _btnOK, _btnCancel
            });

            if (passingSource != null)
            {
                _txtName.Text = passingSource.Name;
                _txtDir.Text = passingSource.WorkingDirectory;
                _txtColor.Text = passingSource.Color;
                _chkAutoStart.Checked = passingSource.AutoStart;
                Result = passingSource;
            }
            else
            {
                _txtColor.Text = "#0078D4";
            }

            _btnOK.Click += (s, e) =>
            {
                if (string.IsNullOrWhiteSpace(_txtName.Text))
                {
                    MessageBox.Show("请填写名称"); _btnOK.DialogResult = DialogResult.None; return;
                }
                if (string.IsNullOrWhiteSpace(_txtDir.Text) || !Directory.Exists(_txtDir.Text))
                {
                    if (MessageBox.Show("工作目录不存在或为空，仍要保存？", "提示",
                        MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                    {
                        _btnOK.DialogResult = DialogResult.None; return;
                    }
                }
                Result = new Project
                {
                    Id = passingSource?.Id,
                    Name = _txtName.Text.Trim(),
                    WorkingDirectory = _txtDir.Text.Trim(),
                    Color = _txtColor.Text.Trim(),
                    AutoStart = _chkAutoStart.Checked,
                    Commands = passingSource?.Commands ?? new System.Collections.Generic.List<CommandEntry>()
                };
            };
        }
    }
}

