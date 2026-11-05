using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace Project_Controller.ProjectController_2
{
    /// <summary>
    /// 存储管理器
    /// </summary>
    public static class StoreManager
    {
        /// <summary>
        /// 项目信息列表
        /// </summary>
        public static List<ProjectInfo> ProjectInfoList = new List<ProjectInfo>();

        /// <summary>
        /// 数据文件存储位置
        /// </summary>
        public static string StoreFile
        {
            get
            {
                string rev = null;
                try
                {
                    FileInfo fi = new FileInfo(AppDomain.CurrentDomain.BaseDirectory);
                    if (fi != null && fi.DirectoryName != null)
                    {
                        string path = fi.DirectoryName;
                        if (path.Last() != '\\' && path.Last() != '/')
                        {
                            if (path.Contains('\\')) rev = path + '\\';
                            else if (path.Contains('/')) rev = path + "/";
                            else rev += '\\';
                        }
                        rev += "datafile.json";
                    }
                }
                catch { rev = null; }
                return rev;
            }
        }

        /// <summary>
        /// 加载所有项目信息
        /// </summary>
        /// <returns></returns>
        public static List<ProjectInfo> Load()
        {
            List<ProjectInfo> rev = new List<ProjectInfo>();
            if (File.Exists(StoreFile))
                ProjectInfoList = JSON.FromFile<List<ProjectInfo>>(StoreFile);
            else
                JSON.ToFile(ProjectInfoList, StoreFile);
            return rev;
        }

        /// <summary>
        /// 保存项目信息
        /// </summary>
        /// <param name="info"></param>
        public static void Save(ProjectInfo info)
        {
            //没有ID，添加到列表并保存
            if (info.Id.Length == 0)
            {
                info.Id = Guid.NewGuid().ToString();
                ProjectInfoList.Add(info);
                JSON.ToFile(ProjectInfoList, StoreFile);
            }
            //含有ID
            else
            {
                //查找匹配的项目信息，替换后保存
                int index = Find(info);
                if (index >= 0 &&
                    ProjectInfoList[index].Id.Equals(info.Id))
                {
                    ProjectInfoList[index] = info;
                    JSON.ToFile(ProjectInfoList, StoreFile);
                }
                //若没有找到匹配的项目，则判断为新项目
                else
                {
                    ProjectInfoList.Add(info);
                    JSON.ToFile(info, StoreFile);
                }
            }
        }


        /// <summary>
        /// 删除项目信息
        /// </summary>
        /// <param name="info"></param>
        public static void Remove(ProjectInfo info)
        {
            int index = Find(info);
            if (index >= 0 &&
                ProjectInfoList[index].Id.Equals(info.Id))
            {
                ProjectInfoList.RemoveAt(index);
                JSON.ToFile(ProjectInfoList, StoreFile);
            }
        }

        /// <summary>
        /// 查找指定项目信息在列表中的位置
        /// </summary>
        /// <param name="info"></param>
        /// <returns></returns>
        private static int Find(ProjectInfo info)
        {
            int rev = -1;
            for (int index = 0; index < ProjectInfoList.Count; index++)
            {
                if (ProjectInfoList[index].Id.Equals(info.Id))
                {
                    rev = index;
                    break;
                }
            }
            return rev;
        }

        /// <summary>
        /// 向上移动到列表顶部
        /// </summary>
        /// <param name="info"></param>
        public static void MoveTop(ProjectInfo info)
        {
            if (AllowMoveUp(info))
            {
                int index = Find(info);
                ProjectInfoList.RemoveAt(index);
                ProjectInfoList.Insert(0, info);
                JSON.ToFile(ProjectInfoList, StoreFile);
            }
        }

        /// <summary>
        /// 向上移动一位
        /// </summary>
        /// <param name="info"></param>
        public static void MoveUp(ProjectInfo info)
        {
            if (AllowMoveUp(info))
            {
                int index = Find(info);
                ProjectInfoList[index] = ProjectInfoList[index - 1];
                ProjectInfoList[index - 1] = info;
                JSON.ToFile(ProjectInfoList, StoreFile);
            }
        }

        /// <summary>
        /// 向下移动一位
        /// </summary>
        /// <param name="info"></param>
        public static void MoveDown(ProjectInfo info)
        {
            if (AllowMoveDown(info))
            {
                int index = Find(info);
                ProjectInfoList[index] = ProjectInfoList[index + 1];
                ProjectInfoList[index + 1] = info;
                JSON.ToFile(ProjectInfoList, StoreFile);
            }
        }
        
        /// <summary>
        /// 向下移动到列表底部
        /// </summary>
        /// <param name="info"></param>
        public static void MoveBottom(ProjectInfo info) 
        {
            if (AllowMoveDown(info))
            {
                int index = Find(info);
                ProjectInfoList.RemoveAt(index);
                ProjectInfoList.Add(info);
                JSON.ToFile(ProjectInfoList, StoreFile);
            }
        }

        /// <summary>
        /// 检查是否允许向上移动
        /// </summary>
        /// <param name="info"></param>
        /// <returns></returns>
        public static bool AllowMoveUp(ProjectInfo info) { return Find(info) > 0; }

        /// <summary>
        /// 检查是否允许向下移动
        /// </summary>
        /// <param name="info"></param>
        /// <returns></returns>
        public static bool AllowMoveDown(ProjectInfo info) { return Find(info) < ProjectInfoList.Count - 1; }
    }
}
