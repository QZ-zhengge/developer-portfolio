using System;
using System.Windows.Forms;

namespace Project_Controller.ProjectController_2
{
    public partial class ProjectNew : Form
    {
        /// <summary>
        /// 新的项目信息
        /// </summary>
        public ProjectInfo NewInfo { get; set; }

        /// <summary>
        /// 构造器
        /// </summary>
        public ProjectNew()
        {
            InitializeComponent();
        }

        /// <summary>
        /// 点击确定按钮
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void BTN_OK_Click(object sender, EventArgs e)
        {
            ProjectInfo info = new ProjectInfo();
            info.Name = C_Name.Text;
            info.Executable = C_Executable.Text;
            info.Parameter = C_Parameter.Text;
            info.ShowTerminal = C_ShowTerminal.Checked;
            NewInfo = info;
            DialogResult = DialogResult.OK;
            Close();
        }

        /// <summary>
        /// 点击关闭按钮
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void BTN_CLOSE_Click(object sender, EventArgs e)
        {
            DialogResult = DialogResult.Cancel;
            Close();
        }

        private void C_Executable_MouseClick(object sender, MouseEventArgs e)
        {
            OpenFileDialog ofd = new OpenFileDialog();
            ofd.Filter = "程序|*.exe|批处理|*.bat|全部|*.*";
            ofd.Multiselect = false;
            if (ofd.ShowDialog() == DialogResult.OK)
            {
                C_Executable.Text = ofd.FileName;
            }
        }
    }
}
