namespace Project_Controller.Models
{
    /// <summary>
    /// 单条预设命令。点击后立即发送到所属项目的 PowerShell 会话。
    /// RunOnStartup=true 的命令会在"一键执行"时被批量触发。
    /// WorkingDirectory 留空时继承项目级 WorkingDirectory；非空时 PowerShellRunner
    /// 会在执行命令前自动注入 Set-Location 切换目录。
    /// </summary>
    public class CommandEntry
    {
        public string Id { get; set; } = System.Guid.NewGuid().ToString("N");
        public string Name { get; set; } = "";
        public string Command { get; set; } = "";
        public string Group { get; set; } = "";
        public string WorkingDirectory { get; set; } = "";
        public bool RunOnStartup { get; set; } = false;
    }
}
