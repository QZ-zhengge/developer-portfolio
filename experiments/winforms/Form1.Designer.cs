namespace WindowsFormsApp_try
{
    partial class Form1
    {
        /// <summary>
        /// 必需的设计器变量。
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// 清理所有正在使用的资源。
        /// </summary>
        /// <param name="disposing">如果应释放托管资源，为 true；否则为 false。</param>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows 窗体设计器生成的代码

        /// <summary>
        /// 设计器支持所需的方法 - 不要修改
        /// 使用代码编辑器修改此方法的内容。
        /// </summary>
        private void InitializeComponent()
        {
            this.B_start = new System.Windows.Forms.Button();
            this.CB_start = new System.Windows.Forms.ComboBox();
            this.SuspendLayout();
            // 
            // B_start
            // 
            this.B_start.Location = new System.Drawing.Point(12, 38);
            this.B_start.Name = "B_start";
            this.B_start.Size = new System.Drawing.Size(75, 23);
            this.B_start.TabIndex = 0;
            this.B_start.Text = "开始";
            this.B_start.UseVisualStyleBackColor = true;
            this.B_start.Click += new System.EventHandler(this.B_start_Click);
            // 
            // CB_start
            // 
            this.CB_start.FormattingEnabled = true;
            this.CB_start.Location = new System.Drawing.Point(12, 12);
            this.CB_start.Name = "CB_start";
            this.CB_start.Size = new System.Drawing.Size(121, 20);
            this.CB_start.TabIndex = 1;
            this.CB_start.SelectedIndexChanged += new System.EventHandler(this.CB_start_SelectedIndexChanged);
            // 
            // Form1
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 12F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(800, 450);
            this.Controls.Add(this.CB_start);
            this.Controls.Add(this.B_start);
            this.Name = "Form1";
            this.Text = "Form1";
            this.Load += new System.EventHandler(this.Form1_Load);
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.Button B_start;
        private System.Windows.Forms.ComboBox CB_start;
    }
}

