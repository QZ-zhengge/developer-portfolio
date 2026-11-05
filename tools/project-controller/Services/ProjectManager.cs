using System;
using System.Collections.Generic;
using System.Linq;
using Project_Controller.Models;

namespace Project_Controller.Services
{
    /// <summary>
    /// 项目 + 会话的中心管理器：
    ///   - 持有所有 Project 定义；
    ///   - 为每个 Project 维护一个 PowerShellRunner 实例和最近输出缓冲；
    ///   - 暴露增删改、启动会话、发送命令、一键启动等；
    ///   - 状态变更通过 ProjectStatusChanged 事件广播，HTTP 服务订阅该事件来更新 API 缓存。
    /// </summary>
    public class ProjectManager : IDisposable
    {
        private readonly object _lock = new object();
        private readonly List<Project> _projects = new List<Project>();
        private readonly Dictionary<string, PowerShellRunner> _runners = new Dictionary<string, PowerShellRunner>();
        private readonly Dictionary<string, List<string>> _recentOutputs = new Dictionary<string, List<string>>();
        private const int RecentOutputLimit = 8;

        public event Action<ProjectStatus> ProjectStatusChanged;
        public event Action<Project> ProjectsChanged;

        public CommandStore Store { get; }

        public ProjectManager(CommandStore store)
        {
            Store = store ?? throw new ArgumentNullException(nameof(store));
            var loaded = Store.Load();
            lock (_lock) { _projects.AddRange(loaded); }
        }

        // ---------- 项目 CRUD ----------

        public List<Project> GetAll()
        {
            lock (_lock) { return _projects.Select(CloneProject).ToList(); }
        }

        public Project Get(string id)
        {
            lock (_lock) { return _projects.FirstOrDefault(p => p.Id == id); }
        }

        public Project Add(Project p)
        {
            lock (_lock)
            {
                if (string.IsNullOrWhiteSpace(p.Id)) p.Id = Guid.NewGuid().ToString("N");
                _projects.Add(p);
                Persist();
            }
            ProjectsChanged?.Invoke(p);
            return p;
        }

        public bool Update(Project p)
        {
            lock (_lock)
            {
                var existing = _projects.FirstOrDefault(x => x.Id == p.Id);
                if (existing == null) return false;
                existing.Name = p.Name;
                existing.WorkingDirectory = p.WorkingDirectory;
                existing.Color = p.Color;
                existing.AutoStart = p.AutoStart;
                existing.Commands = p.Commands ?? new List<CommandEntry>();
                Persist();
            }
            ProjectsChanged?.Invoke(p);
            return true;
        }

        public bool Remove(string id)
        {
            lock (_lock)
            {
                var p = _projects.FirstOrDefault(x => x.Id == id);
                if (p == null) return false;
                _projects.Remove(p);
                if (_runners.TryGetValue(id, out var r))
                {
                    try { r.Dispose(); } catch { }
                    _runners.Remove(id);
                }
                _recentOutputs.Remove(id);
                Persist();
            }
            // 删除也触发一次"停止"状态广播
            ProjectStatusChanged?.Invoke(new ProjectStatus { Id = id, Name = id, State = "stopped" });
            return true;
        }

        // ---------- 会话生命周期 ----------

        public bool StartSession(string projectId)
        {
            Project project;
            PowerShellRunner runner;
            lock (_lock)
            {
                project = _projects.FirstOrDefault(p => p.Id == projectId);
                if (project == null) return false;
                if (_runners.TryGetValue(projectId, out runner) && runner.IsRunning) return true;
                runner = new PowerShellRunner();
                WireRunner(project, runner);
                _runners[projectId] = runner;
                if (!_recentOutputs.ContainsKey(projectId)) _recentOutputs[projectId] = new List<string>();
            }
            var ok = runner.Start(project.WorkingDirectory);
            Broadcast(project);
            return ok;
        }

        public void StopSession(string projectId)
        {
            PowerShellRunner runner;
            lock (_lock)
            {
                if (!_runners.TryGetValue(projectId, out runner)) return;
            }
            runner.Stop();
        }

        /// <summary>
        /// 获取（或创建并 Wire）指定项目的共享 PowerShellRunner。
        /// UI（ProjectTab）和 Web 状态 API 共用同一个 runner 实例，避免状态分裂。
        /// ProjectTab 第一次访问时拿到 runner 引用，自己接管事件订阅以驱动 UI 刷新。
        /// </summary>
        public PowerShellRunner GetOrCreateRunner(string projectId)
        {
            Project project;
            PowerShellRunner runner;
            lock (_lock)
            {
                project = _projects.FirstOrDefault(p => p.Id == projectId);
                if (project == null) return null;
                if (_runners.TryGetValue(projectId, out runner)) return runner;
                runner = new PowerShellRunner();
                WireRunner(project, runner);
                _runners[projectId] = runner;
                if (!_recentOutputs.ContainsKey(projectId)) _recentOutputs[projectId] = new List<string>();
            }
            Broadcast(project);
            return runner;
        }

        /// <summary>查询共享 runner 的运行状态。</summary>
        public bool IsSessionRunning(string projectId)
        {
            lock (_lock)
            {
                return _runners.TryGetValue(projectId, out var r) && r.IsRunning;
            }
        }

        public bool SendCommand(string projectId, string command, string workingDirectory = null)
        {
            PowerShellRunner runner;
            lock (_lock)
            {
                if (!_runners.TryGetValue(projectId, out runner)) return false;
            }
            return runner.Send(command, workingDirectory);
        }

        /// <summary>
        /// 启动所有 AutoStart=true 项目的会话（但不执行任何命令）。
        /// </summary>
        public int StartAllSessions()
        {
            List<Project> snapshot;
            lock (_lock) { snapshot = _projects.Where(p => p.AutoStart).ToList(); }
            int n = 0;
            foreach (var p in snapshot)
            {
                if (StartSession(p.Id)) n++;
            }
            return n;
        }

        /// <summary>
        /// 对所有已启动的会话，依次发送 RunOnStartup=true 的命令。
        /// 每条命令使用自己的 WorkingDirectory（无则继承项目级）。
        /// </summary>
        public int RunAllAutoStartCommands()
        {
            List<Project> snapshot;
            lock (_lock) { snapshot = _projects.Where(p => p.AutoStart).ToList(); }
            int n = 0;
            foreach (var p in snapshot)
            {
                if (p.Commands == null) continue;
                if (!_runners.ContainsKey(p.Id)) continue; // 会话未启动则跳过
                foreach (var cmd in p.Commands.Where(c => c.RunOnStartup))
                {
                    var dir = string.IsNullOrWhiteSpace(cmd.WorkingDirectory)
                        ? p.WorkingDirectory
                        : cmd.WorkingDirectory;
                    if (SendCommand(p.Id, cmd.Command, dir)) n++;
                }
            }
            return n;
        }

        /// <summary>
        /// 停止所有项目会话。会话未启动的项目会被忽略。
        /// </summary>
        public int StopAllSessions()
        {
            List<string> ids;
            lock (_lock) { ids = _runners.Keys.ToList(); }
            int n = 0;
            foreach (var id in ids)
            {
                StopSession(id); n++;
            }
            return n;
        }

        // ---------- 状态快照 ----------

        public StatusSnapshot BuildSnapshot()
        {
            var snap = new StatusSnapshot
            {
                GeneratedAt = DateTime.Now.ToString("o"),  // ISO 8601 字符串，避免序列化踩坑
                TotalProjects = 0,
                RunningProjects = 0
            };
            List<Project> projects;
            lock (_lock) { projects = _projects.ToList(); }

            foreach (var p in projects)
            {
                PowerShellRunner r;
                List<string> outputs;
                lock (_lock)
                {
                    _runners.TryGetValue(p.Id, out r);
                    _recentOutputs.TryGetValue(p.Id, out outputs);
                }
                var status = new ProjectStatus
                {
                    Id = p.Id,
                    Name = p.Name,
                    Color = p.Color,
                    WorkingDirectory = p.WorkingDirectory,
                    AutoStart = p.AutoStart,
                    State = "stopped",
                    CommandCount = p.Commands?.Count ?? 0,
                    AutoStartCount = p.Commands?.Count(c => c.RunOnStartup) ?? 0
                };
                if (r != null && r.IsRunning)
                {
                    status.State = "running";
                    status.ProcessId = r.ProcessId;
                }
                if (outputs != null && outputs.Count > 0)
                {
                    // .NET Framework 4.7.2 的 Enumerable 没有 TakeLast，用 Skip(GetRange 更稳)
                    int tail = Math.Min(6, outputs.Count);
                    status.LastOutput = string.Join("\n", outputs.GetRange(outputs.Count - tail, tail));
                }
                snap.Projects.Add(status);
            }
            snap.TotalProjects = snap.Projects.Count;
            snap.RunningProjects = snap.Projects.Count(s => s.State == "running");
            return snap;
        }

        // ---------- 内部辅助 ----------

        private void WireRunner(Project p, PowerShellRunner runner)
        {
            runner.OutputLine += line =>
            {
                AppendRecent(p.Id, line);
                ProjectStatusChanged?.Invoke(new ProjectStatus { Id = p.Id, Name = p.Name, State = "running" });
            };
            runner.ErrorLine += line =>
            {
                AppendRecent(p.Id, "[err] " + line);
                ProjectStatusChanged?.Invoke(new ProjectStatus { Id = p.Id, Name = p.Name, State = "error" });
            };
            runner.Exited += _ =>
            {
                AppendRecent(p.Id, "[exited]");
                ProjectStatusChanged?.Invoke(new ProjectStatus { Id = p.Id, Name = p.Name, State = "stopped" });
            };
        }

        private void AppendRecent(string projectId, string line)
        {
            lock (_lock)
            {
                if (!_recentOutputs.TryGetValue(projectId, out var list))
                {
                    list = new List<string>();
                    _recentOutputs[projectId] = list;
                }
                list.Add(line);
                if (list.Count > RecentOutputLimit) list.RemoveRange(0, list.Count - RecentOutputLimit);
            }
        }

        private void Broadcast(Project p)
        {
            ProjectStatusChanged?.Invoke(new ProjectStatus
            {
                Id = p.Id,
                Name = p.Name,
                Color = p.Color,
                WorkingDirectory = p.WorkingDirectory
            });
        }

        private void Persist()
        {
            Store.Save(_projects.ToList());
        }

        public void Dispose()
        {
            lock (_lock)
            {
                foreach (var r in _runners.Values)
                {
                    try { r.Dispose(); } catch { }
                }
                _runners.Clear();
            }
        }

        private static Project CloneProject(Project src)
        {
            return new Project
            {
                Id = src.Id,
                Name = src.Name,
                WorkingDirectory = src.WorkingDirectory,
                Color = src.Color,
                AutoStart = src.AutoStart,
                Commands = src.Commands?.Select(c => new CommandEntry
                {
                    Id = c.Id,
                    Name = c.Name,
                    Command = c.Command,
                    Group = c.Group,
                    WorkingDirectory = c.WorkingDirectory,
                    RunOnStartup = c.RunOnStartup
                }).ToList() ?? new List<CommandEntry>()
            };
        }
    }
}
