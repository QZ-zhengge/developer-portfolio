using System.IO;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Project_Controller.ProjectController_2
{
    public static class JSON
    {
        private static readonly JsonSerializerOptions m_Options = new JsonSerializerOptions()
        {
            Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
            WriteIndented = true,
            NumberHandling = JsonNumberHandling.AllowNamedFloatingPointLiterals
        };


        /// <summary>
        /// 加载存储在指定位置的数据对象
        /// </summary>
        /// <param name="fileName">文件位置及名称</param>
        /// <returns>正常返回已加载的数据，否则返回null</returns>
        public static T FromFile<T>(string fileName)
        {
            T rev = default;
            try
            {
                if (File.Exists(fileName) == false) return rev;
                string jsonString = File.ReadAllText(fileName);
                rev = JsonSerializer.Deserialize<T>(jsonString, m_Options);
            }
            catch { }
            return rev;
        }

        /// <summary>
        /// 保存数据对象到指定的位置
        /// </summary>
        /// <param name="dataObject">数据对象</param>
        /// <param name="fileName">文件位置的及名称</param>
        /// <returns>成功返回true，否则返回false</returns>
        public static bool ToFile<T>(T dataObject, string fileName)
        {
            bool rev = false;
            try
            {
                if (dataObject == null) return rev;
                string jsonString = JsonSerializer.Serialize(dataObject, m_Options);
                File.WriteAllText(fileName, jsonString);
                rev = true;
            }
            catch { }
            return rev;
        }

        /// <summary>
        /// 加载存储在文本数据中的数据对象
        /// </summary>
        /// <param name="text">文本数据</param>
        /// <returns>正常返回已加载的数据，否则返回null</returns>
        public static T FromText<T>(string text)
        {
            T rev = default;
            try
            {
                if (text == null) return rev;
                rev = JsonSerializer.Deserialize<T>(text, m_Options);
            }
            catch { }
            return rev;
        }

        /// <summary>
        /// 保存数据对象到文本数据
        /// </summary>
        /// <param name="dataObject">数据对象</param>
        /// <returns></returns>
        public static string ToText<T>(T dataObject)
        {
            string rev = string.Empty;
            try
            {
                if (dataObject == null) return rev;
                rev = JsonSerializer.Serialize(dataObject, m_Options);
            }
            catch { }
            return rev;
        }
    }
}
