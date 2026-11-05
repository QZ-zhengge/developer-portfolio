using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Windows.Forms;

namespace Project_Controller.ProjectController_2
{
    public partial class MainForm : Form
    {
        /// <summary>
        /// 构造器
        /// </summary>
        public MainForm()
        {
            InitializeComponent();
        }

        /// <summary>
        /// 加载窗体
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void MainForm_Load(object sender, EventArgs e)
        {
            StoreManager.Load();
            foreach (ProjectInfo info in StoreManager.ProjectInfoList)
                AddProjectInfoRow(info);
        }

        private void AddProjectInfoRow(ProjectInfo info)
        {
            int index = C_ProjectTable.Rows.Add(info.Name, info.Executable, info.Parameter, info.ShowTerminal);
            C_ProjectTable.Rows[index].Tag = info;
        }

        /// <summary>
        /// 按下鼠标事件
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void C_ProjectTable_MouseDown(object sender, MouseEventArgs e)
        {
            SelectRowOnMouseRightDown(C_ProjectTable, e);
        }

        /// <summary>
        /// 打开菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void C_Menu_Opening(object sender, CancelEventArgs e)
        {
            CMI_New.Enabled = true;
            CMI_Edit.Enabled = false;
            CMI_Remove.Enabled = false;
            CMI_Start.Enabled = false;
            CMI_Stop.Enabled = false;
            CMI_MoveTop.Enabled = false;
            CMI_MoveUp.Enabled = false;
            CMI_MoveDown.Enabled = false;
            CMI_MoveBottom.Enabled = false;
            if (C_ProjectTable.SelectedRows.Count > 0)
            {
                ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
                CMI_Edit.Enabled = true;
                CMI_Remove.Enabled = true;
                if (StoreManager.AllowMoveUp(info))
                {
                    CMI_MoveTop.Enabled = true;
                    CMI_MoveUp.Enabled = true;
                }
                if (StoreManager.AllowMoveDown(info))
                {
                    CMI_MoveDown.Enabled = true;
                    CMI_MoveBottom.Enabled = true;
                }
                if (info.ProcessId != -1)
                    CMI_Stop.Enabled = true;
                else
                    CMI_Start.Enabled = true;
            }
        }

        /// <summary>
        /// 点击新建项目菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_New_Click(object sender, EventArgs e)
        {
            ProjectNew workForm = new ProjectNew();
            if (workForm.ShowDialog() == DialogResult.OK)
            {
                AddProjectInfoRow(workForm.NewInfo);
                StoreManager.Save(workForm.NewInfo);
            }
        }

        /// <summary>
        /// 点击编辑项目菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_Edit_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            ProjectEdit workForm = new ProjectEdit(info);
            if (workForm.ShowDialog() == DialogResult.OK)
            {
                StoreManager.Save(workForm.NewInfo);
                C_ProjectTable.SelectedRows[0].Tag = workForm.NewInfo;
                C_ProjectTable.SelectedRows[0].Cells[0].Value = workForm.NewInfo.Name;
                C_ProjectTable.SelectedRows[0].Cells[1].Value = workForm.NewInfo.Executable;
                C_ProjectTable.SelectedRows[0].Cells[2].Value = workForm.NewInfo.Parameter;
                C_ProjectTable.SelectedRows[0].Cells[3].Value = workForm.NewInfo.ShowTerminal;
            }
        }

        /// <summary>
        /// 点击删除菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_Remove_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            StoreManager.Remove(info);
            C_ProjectTable.Rows.Remove(C_ProjectTable.SelectedRows[0]);
        }

        /// <summary>
        /// 点击启动菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_Start_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            info.ProcessId = Start(info.Executable,info.Parameter, info.ShowTerminal);
            StoreManager.Save(info);
        }

        /// <summary>
        /// 点击停止菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_Stop_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            Stop(info.ProcessId);
            info.ProcessId = -1;
            StoreManager.Save(info);
        }

        /// <summary>
        /// 点击移动到顶部菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_MoveTop_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            StoreManager.MoveTop(info);
            C_ProjectTable.Rows.Clear();
            foreach (ProjectInfo tempInfo in StoreManager.ProjectInfoList)
                AddProjectInfoRow(tempInfo);
        }

        /// <summary>
        /// 点击上移一位菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_MoveUp_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            StoreManager.MoveUp(info);
            C_ProjectTable.Rows.Clear();
            foreach (ProjectInfo tempInfo in StoreManager.ProjectInfoList)
                AddProjectInfoRow(tempInfo);
        }

        /// <summary>
        /// 点击下移一位菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_MoveDown_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            StoreManager.MoveDown(info);
            C_ProjectTable.Rows.Clear();
            foreach (ProjectInfo tempInfo in StoreManager.ProjectInfoList)
                AddProjectInfoRow(tempInfo);
        }

        /// <summary>
        /// 点击移动到底部菜单
        /// </summary>
        /// <param name="sender"></param>
        /// <param name="e"></param>
        private void CMI_MoveBottom_Click(object sender, EventArgs e)
        {
            ProjectInfo info = (ProjectInfo)C_ProjectTable.SelectedRows[0].Tag;
            StoreManager.MoveBottom(info);
            C_ProjectTable.Rows.Clear();
            foreach (ProjectInfo tempInfo in StoreManager.ProjectInfoList)
                AddProjectInfoRow(tempInfo);
        }


        /// <summary>
        /// 鼠标右键按下，选中所在的行
        /// </summary>
        /// <param name="dgv"></param>
        /// <param name="e"></param>
        /// <returns></returns>
        public bool SelectRowOnMouseRightDown(DataGridView dgv, MouseEventArgs e)
        {
            bool rev = true;

            //按下的不是右键
            if (e.Button != MouseButtons.Right) return rev;
            else
            {
                DataGridView.HitTestInfo hitTestInfo = dgv.HitTest(e.X, e.Y);
                //点击了空白部分
                if (hitTestInfo.Type == DataGridViewHitTestType.None)
                {
                    dgv.ClearSelection();
                    rev = false;
                }
                //点击行列的头部或滚动条
                else if (hitTestInfo.Type == DataGridViewHitTestType.ColumnHeader ||
                         hitTestInfo.Type == DataGridViewHitTestType.RowHeader ||
                         hitTestInfo.Type == DataGridViewHitTestType.HorizontalScrollBar ||
                         hitTestInfo.Type == DataGridViewHitTestType.VerticalScrollBar)
                {
                    rev = false;
                }
                else if (dgv.SelectedRows.Count > 1)
                {
                    rev = false;
                }
                else
                {
                    dgv.CurrentCell = dgv.Rows[hitTestInfo.RowIndex].Cells[hitTestInfo.ColumnIndex];
                }
            }
            return rev;
        }


        /// <summary>
        /// 执行一个系统命令
        /// </summary>
        /// <param name="command">命令</param>
        /// <param name="args">参数</param>
        /// <param name="runas">使用管理员身份执行</param>
        /// <returns>进程ID</returns>
        private int Start(string command, string args, bool terminal)
        {
            int rev = -1;
            try
            {
                ProcessStartInfo startInfo = new ProcessStartInfo
                {
                    FileName = command,             // 命令或程序路径
                    Arguments = args,               // 命令参数
                    CreateNoWindow = terminal,      // 设置为false显示命令行窗口
                };

                // 提权为管理员
                // startInfo.Verb = "runas";

                using (Process process = new Process() { StartInfo = startInfo })
                {
                    process.Start();
                    rev = process.Id;
                }
            }
            catch { }
            return rev;
        }

        private void Stop(int processId)
        {
            try
            {
                Process process = Process.GetProcessById(processId);
                process.Close();
            }
            catch { }
        }
    }
}
