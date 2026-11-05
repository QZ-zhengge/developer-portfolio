namespace Project_Controller.ProjectController_2
{
    partial class ProjectEdit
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
            this.BTN_CLOSE = new System.Windows.Forms.Button();
            this.BTN_OK = new System.Windows.Forms.Button();
            this.C_ShowTerminal = new System.Windows.Forms.CheckBox();
            this.C_Parameter = new System.Windows.Forms.TextBox();
            this.C_Executable = new System.Windows.Forms.TextBox();
            this.C_Name = new System.Windows.Forms.TextBox();
            this.label4 = new System.Windows.Forms.Label();
            this.label3 = new System.Windows.Forms.Label();
            this.label1 = new System.Windows.Forms.Label();
            this.SuspendLayout();
            // 
            // BTN_CLOSE
            // 
            this.BTN_CLOSE.DialogResult = System.Windows.Forms.DialogResult.Cancel;
            this.BTN_CLOSE.Location = new System.Drawing.Point(605, 157);
            this.BTN_CLOSE.Name = "BTN_CLOSE";
            this.BTN_CLOSE.Size = new System.Drawing.Size(75, 23);
            this.BTN_CLOSE.TabIndex = 5;
            this.BTN_CLOSE.Text = "关闭";
            this.BTN_CLOSE.UseVisualStyleBackColor = true;
            this.BTN_CLOSE.Click += new System.EventHandler(this.BTN_CLOSE_Click);
            // 
            // BTN_OK
            // 
            this.BTN_OK.Location = new System.Drawing.Point(468, 157);
            this.BTN_OK.Name = "BTN_OK";
            this.BTN_OK.Size = new System.Drawing.Size(124, 23);
            this.BTN_OK.TabIndex = 4;
            this.BTN_OK.Text = "确定";
            this.BTN_OK.UseVisualStyleBackColor = true;
            this.BTN_OK.Click += new System.EventHandler(this.BTN_OK_Click);
            // 
            // C_ShowTerminal
            // 
            this.C_ShowTerminal.AutoSize = true;
            this.C_ShowTerminal.Location = new System.Drawing.Point(90, 141);
            this.C_ShowTerminal.Name = "C_ShowTerminal";
            this.C_ShowTerminal.Size = new System.Drawing.Size(132, 16);
            this.C_ShowTerminal.TabIndex = 3;
            this.C_ShowTerminal.Text = "启动时显示终端窗口";
            this.C_ShowTerminal.UseVisualStyleBackColor = true;
            // 
            // C_Parameter
            // 
            this.C_Parameter.Location = new System.Drawing.Point(90, 66);
            this.C_Parameter.Multiline = true;
            this.C_Parameter.Name = "C_Parameter";
            this.C_Parameter.Size = new System.Drawing.Size(590, 69);
            this.C_Parameter.TabIndex = 2;
            // 
            // C_Executable
            // 
            this.C_Executable.Location = new System.Drawing.Point(90, 39);
            this.C_Executable.Name = "C_Executable";
            this.C_Executable.ReadOnly = true;
            this.C_Executable.Size = new System.Drawing.Size(590, 21);
            this.C_Executable.TabIndex = 1;
            this.C_Executable.MouseClick += new System.Windows.Forms.MouseEventHandler(this.C_Executable_MouseClick);
            // 
            // C_Name
            // 
            this.C_Name.Location = new System.Drawing.Point(90, 12);
            this.C_Name.Name = "C_Name";
            this.C_Name.Size = new System.Drawing.Size(590, 21);
            this.C_Name.TabIndex = 0;
            // 
            // label4
            // 
            this.label4.AutoSize = true;
            this.label4.Location = new System.Drawing.Point(19, 69);
            this.label4.Name = "label4";
            this.label4.Size = new System.Drawing.Size(65, 12);
            this.label4.TabIndex = 7;
            this.label4.Text = "启动参数：";
            // 
            // label3
            // 
            this.label3.AutoSize = true;
            this.label3.Location = new System.Drawing.Point(19, 42);
            this.label3.Name = "label3";
            this.label3.Size = new System.Drawing.Size(65, 12);
            this.label3.TabIndex = 8;
            this.label3.Text = "程序文件：";
            // 
            // label1
            // 
            this.label1.AutoSize = true;
            this.label1.Location = new System.Drawing.Point(19, 15);
            this.label1.Name = "label1";
            this.label1.Size = new System.Drawing.Size(65, 12);
            this.label1.TabIndex = 9;
            this.label1.Text = "项目名称：";
            // 
            // ProjectEdit
            // 
            this.AcceptButton = this.BTN_OK;
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 12F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.CancelButton = this.BTN_CLOSE;
            this.ClientSize = new System.Drawing.Size(702, 193);
            this.Controls.Add(this.BTN_CLOSE);
            this.Controls.Add(this.BTN_OK);
            this.Controls.Add(this.C_ShowTerminal);
            this.Controls.Add(this.C_Parameter);
            this.Controls.Add(this.C_Executable);
            this.Controls.Add(this.C_Name);
            this.Controls.Add(this.label4);
            this.Controls.Add(this.label3);
            this.Controls.Add(this.label1);
            this.FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedToolWindow;
            this.Name = "ProjectEdit";
            this.ShowInTaskbar = false;
            this.StartPosition = System.Windows.Forms.FormStartPosition.CenterParent;
            this.Text = "ProjectEdit";
            this.Load += new System.EventHandler(this.ProjectEdit_Load);
            this.ResumeLayout(false);
            this.PerformLayout();

        }

        #endregion

        private System.Windows.Forms.Button BTN_CLOSE;
        private System.Windows.Forms.Button BTN_OK;
        private System.Windows.Forms.CheckBox C_ShowTerminal;
        private System.Windows.Forms.TextBox C_Parameter;
        private System.Windows.Forms.TextBox C_Executable;
        private System.Windows.Forms.TextBox C_Name;
        private System.Windows.Forms.Label label4;
        private System.Windows.Forms.Label label3;
        private System.Windows.Forms.Label label1;
    }
}