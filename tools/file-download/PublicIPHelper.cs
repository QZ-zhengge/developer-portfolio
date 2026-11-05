using System;
using System.Net;
using System.Net.Http;
using System.Threading.Tasks;

namespace Download
{
    /// <summary>
    /// 获取本机公网IP地址的工具类
    /// </summary>
    public static class PublicIPHelper
    {
        // 多个备用API，确保稳定性
        private static readonly string[] IP_CHECK_URLS = new[]
        {
            "https://api.ipify.org",
            "https://icanhazip.com",
            "https://checkip.amazonaws.com",
            "https://ipinfo.io/ip"
        };

        // HttpClient单例，避免频繁创建销毁
        private static readonly HttpClient _httpClient = new HttpClient()
        {
            Timeout = TimeSpan.FromSeconds(10)
        };

        static PublicIPHelper()
        {
            // 设置默认请求头
            _httpClient.DefaultRequestHeaders.UserAgent.ParseAdd("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36");
        }

        /// <summary>
        /// 异步获取本机公网IP地址
        /// </summary>
        /// <returns>公网IP地址，获取失败返回null</returns>
        public static async Task<string> GetPublicIPAsync()
        {
            foreach (var url in IP_CHECK_URLS)
            {
                try
                {
                    var ip = await _httpClient.GetStringAsync(url);
                    ip = ip.Trim();

                    // 简单验证是否为有效的IPv4地址
                    if (IsValidIPv4(ip))
                    {
                        return ip;
                    }
                }
                catch
                {
                    // 当前API失败，尝试下一个
                    continue;
                }
            }

            return null;
        }

        /// <summary>
        /// 同步获取本机公网IP地址
        /// </summary>
        /// <returns>公网IP地址，获取失败返回null</returns>
        public static string GetPublicIP()
        {
            try
            {
                return GetPublicIPAsync().GetAwaiter().GetResult();
            }
            catch
            {
                return null;
            }
        }

        /// <summary>
        /// 验证是否为有效的IPv4地址
        /// </summary>
        private static bool IsValidIPv4(string ip)
        {
            if (string.IsNullOrWhiteSpace(ip))
                return false;

            var parts = ip.Split('.');
            if (parts.Length != 4)
                return false;

            foreach (var part in parts)
            {
                if (!int.TryParse(part, out int num) || num < 0 || num > 255)
                    return false;
            }

            return true;
        }
    }
}