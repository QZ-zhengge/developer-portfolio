// 全局配置：后端地址、常量。

/// 对话模式
enum ChatMode { work, code }

class AppConfig {
  // 后端 API 基址。桌面调试默认本机；部署到移动设备时需改为可访问的后端地址。
  // 可在设置页临时修改并持久化到 SharedPreferences。
  static const String defaultBackendUrl = 'http://127.0.0.1:8000';

  static const String kPrefBackendUrl = 'backend_url';
  static const String kPrefActiveConfigId = 'active_ai_config_id';

  // 单用户配额（仅用于本地预估显示，以服务端返回为准）
  static const int defaultQuotaBytes = 2 * 1024 * 1024 * 1024; // 2GB
}
