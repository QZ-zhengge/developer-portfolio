using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Web.Script.Serialization;
using Project_Controller.Models;

namespace Project_Controller.Services
{
    /// <summary>
    /// 负责把项目/命令数据持久化到 %APPDATA%/ProjectController/projects.json。
    /// 写入采用"先写临时文件再原子替换"以避免崩溃时损坏文件。
    /// 使用 System.Web.Extensions 内置的 JavaScriptSerializer，无需 NuGet 依赖。
    /// </summary>
    public class CommandStore
    {
        private readonly string _filePath;
        private static readonly JavaScriptSerializer _serializer = new JavaScriptSerializer
        {
            MaxJsonLength = 32 * 1024 * 1024
        };

        public string FilePath => _filePath;

        public CommandStore()
        {
            var appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            var dir = Path.Combine(appData, "ProjectController");
            Directory.CreateDirectory(dir);
            _filePath = Path.Combine(dir, "projects.json");
        }

        public List<Project> Load()
        {
            try
            {
                if (!File.Exists(_filePath)) return new List<Project>();
                var json = File.ReadAllText(_filePath, Encoding.UTF8);
                if (string.IsNullOrWhiteSpace(json)) return new List<Project>();
                var list = _serializer.Deserialize<List<Project>>(json);
                return list ?? new List<Project>();
            }
            catch (Exception ex)
            {
                // 损坏文件不抛：退化为空列表，错误日志写到 stderr
                Console.Error.WriteLine($"[CommandStore] 加载失败：{ex.Message}");
                return new List<Project>();
            }
        }

        public void Save(List<Project> projects)
        {
            try
            {
                var json = _serializer.Serialize(projects);
                var tmp = _filePath + ".tmp";
                File.WriteAllText(tmp, json, new UTF8Encoding(false));
                if (File.Exists(_filePath)) File.Replace(tmp, _filePath, null);
                else File.Move(tmp, _filePath);
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"[CommandStore] 保存失败：{ex.Message}");
            }
        }
    }
}
