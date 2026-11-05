using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace Project_Controller.ProjectController_2
{
    /// <summary>
    /// 项目信息
    /// </summary>
    public class ProjectInfo
    {
        public string Id { get; set; } = "";
        public string Name { get; set; } = "";
        public string Color { get; set; } = "#0078D4";
        public string WorkingDirectory { get; set; } = "";
        public string Executable { get; set; } = "";
        public string Parameter { get; set; } = "";
        public bool ShowTerminal { get; set; } = false;
        public bool AutoStart { get; set; } = true;
        /// <summary>stopped | starting | running | error</summary>
        public string State { get; set; } = "stopped";
        public int ProcessId { get; set; } = -1;
        /// <summary>运行时填充为 ISO 8601 字符串。</summary>
        public string StartedAt { get; set; } = "";
        public long ElapsedSeconds { get; set; }
        public string LastOutput { get; set; } = "";
        public int CommandCount { get; set; }
        public int AutoStartCount { get; set; }
    }
}
