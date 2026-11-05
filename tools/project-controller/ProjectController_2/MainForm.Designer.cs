namespace Project_Controller.ProjectController_2
{
    partial class MainForm
    {
        /// <summary>
        /// Required designer variable.
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// Clean up any resources being used.
        /// </summary>
        /// <param name="disposing">true if managed resources should be disposed; otherwise, false.</param>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows Form Designer generated code

        /// <summary>
        /// Required method for Designer support - do not modify
        /// the contents of this method with the code editor.
        /// </summary>
        private void InitializeComponent()
        {
            this.components = new System.ComponentModel.Container();
            System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle1 = new System.Windows.Forms.DataGridViewCellStyle();
            this.C_ProjectTable = new System.Windows.Forms.DataGridView();
            this.COL_Name = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.COL_Executable = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.COL_Parameter = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.COL_ShowTerminal = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.C_Menu = new System.Windows.Forms.ContextMenuStrip(this.components);
            this.CMI_New = new System.Windows.Forms.ToolStripMenuItem();
            this.CMI_Edit = new System.Windows.Forms.ToolStripMenuItem();
            this.CMI_Remove = new System.Windows.Forms.ToolStripMenuItem();
            this.toolStripSeparator1 = new System.Windows.Forms.ToolStripSeparator();
            this.CMI_Start = new System.Windows.Forms.ToolStripMenuItem();
            this.CMI_Stop = new System.Windows.Forms.ToolStripMenuItem();
            this.toolStripSeparator2 = new System.Windows.Forms.ToolStripSeparator();
            this.CMI_MoveTop = new System.Windows.Forms.ToolStripMenuItem();
            this.CMI_MoveUp = new System.Windows.Forms.ToolStripMenuItem();
            this.CMI_MoveDown = new System.Windows.Forms.ToolStripMenuItem();
            this.CMI_MoveBottom = new System.Windows.Forms.ToolStripMenuItem();
            ((System.ComponentModel.ISupportInitialize)(this.C_ProjectTable)).BeginInit();
            this.C_Menu.SuspendLayout();
            this.SuspendLayout();
            // 
            // C_ProjectTable
            // 
            this.C_ProjectTable.AllowUserToAddRows = false;
            this.C_ProjectTable.AllowUserToDeleteRows = false;
            this.C_ProjectTable.Anchor = ((System.Windows.Forms.AnchorStyles)((((System.Windows.Forms.AnchorStyles.Top | System.Windows.Forms.AnchorStyles.Bottom) 
            | System.Windows.Forms.AnchorStyles.Left) 
            | System.Windows.Forms.AnchorStyles.Right)));
            this.C_ProjectTable.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.AutoSize;
            this.C_ProjectTable.Columns.AddRange(new System.Windows.Forms.DataGridViewColumn[] {
            this.COL_Name,
            this.COL_Executable,
            this.COL_Parameter,
            this.COL_ShowTerminal});
            this.C_ProjectTable.ContextMenuStrip = this.C_Menu;
            dataGridViewCellStyle1.Alignment = System.Windows.Forms.DataGridViewContentAlignment.MiddleLeft;
            dataGridViewCellStyle1.BackColor = System.Drawing.SystemColors.Window;
            dataGridViewCellStyle1.Font = new System.Drawing.Font("宋体", 9F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(134)));
            dataGridViewCellStyle1.ForeColor = System.Drawing.Color.Black;
            dataGridViewCellStyle1.SelectionBackColor = System.Drawing.Color.FromArgb(((int)(((byte)(192)))), ((int)(((byte)(255)))), ((int)(((byte)(192)))));
            dataGridViewCellStyle1.SelectionForeColor = System.Drawing.Color.Black;
            dataGridViewCellStyle1.WrapMode = System.Windows.Forms.DataGridViewTriState.False;
            this.C_ProjectTable.DefaultCellStyle = dataGridViewCellStyle1;
            this.C_ProjectTable.Location = new System.Drawing.Point(12, 12);
            this.C_ProjectTable.MultiSelect = false;
            this.C_ProjectTable.Name = "C_ProjectTable";
            this.C_ProjectTable.ReadOnly = true;
            this.C_ProjectTable.RowHeadersVisible = false;
            this.C_ProjectTable.RowTemplate.Height = 23;
            this.C_ProjectTable.SelectionMode = System.Windows.Forms.DataGridViewSelectionMode.FullRowSelect;
            this.C_ProjectTable.Size = new System.Drawing.Size(1154, 695);
            this.C_ProjectTable.TabIndex = 0;
            this.C_ProjectTable.MouseDown += new System.Windows.Forms.MouseEventHandler(this.C_ProjectTable_MouseDown);
            // 
            // COL_Name
            // 
            this.COL_Name.HeaderText = "名称";
            this.COL_Name.Name = "COL_Name";
            this.COL_Name.ReadOnly = true;
            this.COL_Name.Width = 200;
            // 
            // COL_Executable
            // 
            this.COL_Executable.HeaderText = "启动文件";
            this.COL_Executable.Name = "COL_Executable";
            this.COL_Executable.ReadOnly = true;
            this.COL_Executable.Width = 300;
            // 
            // COL_Parameter
            // 
            this.COL_Parameter.HeaderText = "启动参数";
            this.COL_Parameter.Name = "COL_Parameter";
            this.COL_Parameter.ReadOnly = true;
            this.COL_Parameter.Width = 300;
            // 
            // COL_ShowTerminal
            // 
            this.COL_ShowTerminal.HeaderText = "显示终端窗口";
            this.COL_ShowTerminal.Name = "COL_ShowTerminal";
            this.COL_ShowTerminal.ReadOnly = true;
            this.COL_ShowTerminal.Width = 200;
            // 
            // C_Menu
            // 
            this.C_Menu.Items.AddRange(new System.Windows.Forms.ToolStripItem[] {
            this.CMI_New,
            this.CMI_Edit,
            this.CMI_Remove,
            this.toolStripSeparator1,
            this.CMI_Start,
            this.CMI_Stop,
            this.toolStripSeparator2,
            this.CMI_MoveTop,
            this.CMI_MoveUp,
            this.CMI_MoveDown,
            this.CMI_MoveBottom});
            this.C_Menu.Name = "C_Menu";
            this.C_Menu.Size = new System.Drawing.Size(137, 214);
            this.C_Menu.Opening += new System.ComponentModel.CancelEventHandler(this.C_Menu_Opening);
            // 
            // CMI_New
            // 
            this.CMI_New.Name = "CMI_New";
            this.CMI_New.Size = new System.Drawing.Size(136, 22);
            this.CMI_New.Text = "新建项目";
            this.CMI_New.Click += new System.EventHandler(this.CMI_New_Click);
            // 
            // CMI_Edit
            // 
            this.CMI_Edit.Name = "CMI_Edit";
            this.CMI_Edit.Size = new System.Drawing.Size(136, 22);
            this.CMI_Edit.Text = "修改项目";
            this.CMI_Edit.Click += new System.EventHandler(this.CMI_Edit_Click);
            // 
            // CMI_Remove
            // 
            this.CMI_Remove.Name = "CMI_Remove";
            this.CMI_Remove.Size = new System.Drawing.Size(136, 22);
            this.CMI_Remove.Text = "删除项目";
            this.CMI_Remove.Click += new System.EventHandler(this.CMI_Remove_Click);
            // 
            // toolStripSeparator1
            // 
            this.toolStripSeparator1.Name = "toolStripSeparator1";
            this.toolStripSeparator1.Size = new System.Drawing.Size(133, 6);
            // 
            // CMI_Start
            // 
            this.CMI_Start.Name = "CMI_Start";
            this.CMI_Start.Size = new System.Drawing.Size(136, 22);
            this.CMI_Start.Text = "启动";
            this.CMI_Start.Click += new System.EventHandler(this.CMI_Start_Click);
            // 
            // CMI_Stop
            // 
            this.CMI_Stop.Name = "CMI_Stop";
            this.CMI_Stop.Size = new System.Drawing.Size(136, 22);
            this.CMI_Stop.Text = "停止";
            this.CMI_Stop.Click += new System.EventHandler(this.CMI_Stop_Click);
            // 
            // toolStripSeparator2
            // 
            this.toolStripSeparator2.Name = "toolStripSeparator2";
            this.toolStripSeparator2.Size = new System.Drawing.Size(133, 6);
            // 
            // CMI_MoveTop
            // 
            this.CMI_MoveTop.Name = "CMI_MoveTop";
            this.CMI_MoveTop.Size = new System.Drawing.Size(136, 22);
            this.CMI_MoveTop.Text = "移动到顶部";
            this.CMI_MoveTop.Click += new System.EventHandler(this.CMI_MoveTop_Click);
            // 
            // CMI_MoveUp
            // 
            this.CMI_MoveUp.Name = "CMI_MoveUp";
            this.CMI_MoveUp.Size = new System.Drawing.Size(136, 22);
            this.CMI_MoveUp.Text = "上移";
            this.CMI_MoveUp.Click += new System.EventHandler(this.CMI_MoveUp_Click);
            // 
            // CMI_MoveDown
            // 
            this.CMI_MoveDown.Name = "CMI_MoveDown";
            this.CMI_MoveDown.Size = new System.Drawing.Size(136, 22);
            this.CMI_MoveDown.Text = "下移";
            this.CMI_MoveDown.Click += new System.EventHandler(this.CMI_MoveDown_Click);
            // 
            // CMI_MoveBottom
            // 
            this.CMI_MoveBottom.Name = "CMI_MoveBottom";
            this.CMI_MoveBottom.Size = new System.Drawing.Size(136, 22);
            this.CMI_MoveBottom.Text = "移动到底部";
            this.CMI_MoveBottom.Click += new System.EventHandler(this.CMI_MoveBottom_Click);
            // 
            // MainForm
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 12F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(1178, 719);
            this.Controls.Add(this.C_ProjectTable);
            this.Name = "MainForm";
            this.Text = "MainForm";
            this.Load += new System.EventHandler(this.MainForm_Load);
            ((System.ComponentModel.ISupportInitialize)(this.C_ProjectTable)).EndInit();
            this.C_Menu.ResumeLayout(false);
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.DataGridView C_ProjectTable;
        private System.Windows.Forms.ContextMenuStrip C_Menu;
        private System.Windows.Forms.ToolStripMenuItem CMI_New;
        private System.Windows.Forms.ToolStripMenuItem CMI_Edit;
        private System.Windows.Forms.ToolStripMenuItem CMI_Remove;
        private System.Windows.Forms.ToolStripSeparator toolStripSeparator1;
        private System.Windows.Forms.ToolStripMenuItem CMI_Start;
        private System.Windows.Forms.ToolStripMenuItem CMI_Stop;
        private System.Windows.Forms.ToolStripSeparator toolStripSeparator2;
        private System.Windows.Forms.ToolStripMenuItem CMI_MoveTop;
        private System.Windows.Forms.ToolStripMenuItem CMI_MoveUp;
        private System.Windows.Forms.ToolStripMenuItem CMI_MoveDown;
        private System.Windows.Forms.ToolStripMenuItem CMI_MoveBottom;
        private System.Windows.Forms.DataGridViewTextBoxColumn COL_Name;
        private System.Windows.Forms.DataGridViewTextBoxColumn COL_Executable;
        private System.Windows.Forms.DataGridViewTextBoxColumn COL_Parameter;
        private System.Windows.Forms.DataGridViewTextBoxColumn COL_ShowTerminal;
    }
}