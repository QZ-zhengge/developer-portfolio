using System;
using System.Windows.Forms;

namespace Project_Controller.ProjectController_2
{
    public partial class ProjectEdit : Form
    {
        public ProjectInfo NewInfo { get; set; }

        /// <summary>
        /// 构造器
        /// </summary>
        public ProjectEdit(ProjectInfo info)
        {
            NewInfo = info;
            InitializeComponent();
        }

        /// <summary>
        /// 加载窗体
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void ProjectEdit_Load(object sender, EventArgs e)
        {
            C_Name.Text = NewInfo.Name;
            C_Executable.Text = NewInfo.Executable;
            C_Parameter.Text = NewInfo.Parameter;
            C_ShowTerminal.Checked = NewInfo.ShowTerminal;
        }

        /// <summary>
        /// 点击确定按钮
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void BTN_OK_Click(object sender, EventArgs e)
        {
            NewInfo.Name = C_Name.Text;
            NewInfo.Executable = C_Executable.Text;
            NewInfo.Parameter = C_Parameter.Text;
            NewInfo.ShowTerminal = C_ShowTerminal.Checked;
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
