using System;
using System.Collections.Generic;

namespace Project_Controller.Models
{
    /// <summary>
    /// 项目运行时的状态快照，供 HTTP /api/status 返回给前端。
    /// 注：DateTime 统一用字符串字段，避免 JavaScriptSerializer 输出 MicrosoftAjax 的 \/Date(...)\/ 格式。
    /// </summary>
    public class ProjectStatus
    {
        public string Id { get; set; } = "";
        public string Name { get; set; } = "";
        public string Color { get; set; } = "#0078D4";
        public string WorkingDirectory { get; set; } = "";
        public bool AutoStart { get; set; } = true;
        /// <summary>stopped | starting | running | error</summary>
        public string State { get; set; } = "stopped";
        public int? ProcessId { get; set; }
        /// <summary>运行时填充为 ISO 8601 字符串。</summary>
        public string StartedAt { get; set; } = "";
        public long ElapsedSeconds { get; set; }
        public string LastOutput { get; set; } = "";
        public int CommandCount { get; set; }
        public int AutoStartCount { get; set; }
    }

    /// <summary>/api/status 接口的整体响应。</summary>
    public class StatusSnapshot
    {
        /// <summary>ISO 8601 字符串，避免日期格式兼容问题。</summary>
        public string GeneratedAt { get; set; } = DateTime.Now.ToString("o");
        public int TotalProjects { get; set; }
        public int RunningProjects { get; set; }
        public List<ProjectStatus> Projects { get; set; } = new List<ProjectStatus>();
    }
}
