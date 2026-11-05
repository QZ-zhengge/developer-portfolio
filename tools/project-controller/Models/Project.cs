using System.Collections.Generic;

namespace Project_Controller.Models
{
    /// <summary>
    /// 项目定义。一个项目对应一个 PowerShell 终端会话和一张标签页。
    /// AutoStart=false 的项目在"一键启动全部"动作里被跳过——保留这条线是为了
    /// 把"大项目（依赖很多、跑得慢）"从批量动作里摘出去。
    /// </summary>
    public class Project
    {
        public string Id { get; set; } = System.Guid.NewGuid().ToString("N");
        public string Name { get; set; } = "";
        public string WorkingDirectory { get; set; } = "";
        public string Color { get; set; } = "#0078D4";
        public bool AutoStart { get; set; } = true;
        public List<CommandEntry> Commands { get; set; } = new List<CommandEntry>();
    }
}
