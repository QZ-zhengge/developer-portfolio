using System;
using System.IO;
using System.Windows.Forms;
using Project_Controller.Forms;
using Project_Controller.Services;

namespace Project_Controller
{
    internal static class Program
    {
        /// <summary>
        /// 应用程序的主入口点。
        /// 启动顺序：CommandStore → ProjectManager → WebServer(9000) → MainForm。
        /// </summary>
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            var store = new CommandStore();
            var manager = new ProjectManager(store);

            // web/ 与 exe 位于同一目录
            var exeDir = AppDomain.CurrentDomain.BaseDirectory;
            var webRoot = Path.Combine(exeDir, "web");

            var web = new WebServer(manager, webRoot, port: 9000);
            try
            {
                web.Start();
                Console.WriteLine($"[WebServer] 已启动：{web.BaseUrl}");
            }
            catch (Exception ex)
            {
                // 端口被占用等场景不阻塞主窗口的启动，但要在状态栏/About 中可见
                Console.Error.WriteLine($"[WebServer] 启动失败：{ex.Message}");
                MessageBox.Show(
                    $"内置 Web 服务无法启动：{ex.Message}\n\n可能端口 9000 被占用，或缺少 URL ACL。\n主窗口仍可正常使用。",
                    "Project Controller",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning);
            }

            try
            {
                //Application.Run(new MainForm(manager, web, webRoot));

                //使用以下语句启动ProjectController_2
                Application.Run(new ProjectController_2.MainForm());
            }
            finally
            {
                manager.Dispose();
                web.Dispose();
            }
        }
    }
}
