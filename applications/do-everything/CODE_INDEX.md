# DoEverything 多工具客户端 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [backend/app/__init__.py](backend/app/__init__.py) | 该目录下的业务实现或工具代码 |
| [backend/app/auth.py](backend/app/auth.py) | 该目录下的业务实现或工具代码。可从 `hash_password` 、 `verify_password` 、 `create_access_token` 、 `decode_token` 开始 |
| [backend/app/config.py](backend/app/config.py) | 配置构建、应用启动或环境参数。可从 `Settings` 开始 |
| [backend/app/crypto.py](backend/app/crypto.py) | 该目录下的业务实现或工具代码。可从 `_get_fernet` 、 `encrypt` 、 `decrypt` 开始 |
| [backend/app/database.py](backend/app/database.py) | 处理存储连接、表结构或数据迁移。可从 `_init_pool` 、 `init_db` 、 `_Cursor` 、 `__init__` 开始 |
| [backend/app/deps.py](backend/app/deps.py) | 该目录下的业务实现或工具代码。可从 `get_current_user` 、 `get_user_used_bytes` 开始 |
| [backend/app/main.py](backend/app/main.py) | 后端装配。可从 `lifespan` 、 `root` 、 `health` 开始 |
| [backend/app/models.py](backend/app/models.py) | 定义接口或业务数据结构。可从 `RegisterIn` 、 `LoginIn` 、 `TokenOut` 、 `AIConfigIn` 开始 |
| [backend/app/routers/__init__.py](backend/app/routers/__init__.py) | 定义 HTTP 请求入口、参数或响应 |
| [backend/app/routers/ai_config.py](backend/app/routers/ai_config.py) | 定义 HTTP 请求入口、参数或响应。可从 `list_configs` 、 `create_config` 、 `get_config` 、 `update_config` 开始 |
| [backend/app/routers/auth.py](backend/app/routers/auth.py) | 定义 HTTP 请求入口、参数或响应。可从 `register` 、 `login` 、 `me` 开始 |
| [backend/app/routers/files.py](backend/app/routers/files.py) | 定义 HTTP 请求入口、参数或响应。可从 `_user_dir` 、 `_classify` 、 `list_files` 、 `quota` 开始 |
| [backend/run.py](backend/run.py) | 应用或子模块入口。可从 `main` 开始 |
| [frontend/android/app/build.gradle.kts](frontend/android/app/build.gradle.kts) | 配置构建、应用启动或环境参数 |
| [frontend/android/app/src/main/AndroidManifest.xml](frontend/android/app/src/main/AndroidManifest.xml) | 提供工程配置、界面资源或结构化数据 |
| [frontend/android/app/src/main/java/io/flutter/plugins/GeneratedPluginRegistrant.java](frontend/android/app/src/main/java/io/flutter/plugins/GeneratedPluginRegistrant.java) | 该目录下的业务实现或工具代码。可从 `GeneratedPluginRegistrant` 开始 |
| [frontend/android/app/src/main/kotlin/com/aichat/frontend/MainActivity.kt](frontend/android/app/src/main/kotlin/com/aichat/frontend/MainActivity.kt) | 应用或子模块入口。可从 `MainActivity` 开始 |
| [frontend/android/app/src/main/res/drawable-v21/launch_background.xml](frontend/android/app/src/main/res/drawable-v21/launch_background.xml) | 提供工程配置、界面资源或结构化数据 |
| [frontend/android/app/src/main/res/drawable/launch_background.xml](frontend/android/app/src/main/res/drawable/launch_background.xml) | 提供工程配置、界面资源或结构化数据 |
| [frontend/android/app/src/main/res/values-night/styles.xml](frontend/android/app/src/main/res/values-night/styles.xml) | 提供工程配置、界面资源或结构化数据 |
| [frontend/android/app/src/main/res/values/styles.xml](frontend/android/app/src/main/res/values/styles.xml) | 提供工程配置、界面资源或结构化数据 |
| [frontend/android/app/src/profile/AndroidManifest.xml](frontend/android/app/src/profile/AndroidManifest.xml) | 提供工程配置、界面资源或结构化数据 |
| [frontend/android/build.gradle.kts](frontend/android/build.gradle.kts) | 配置构建、应用启动或环境参数 |
| [frontend/android/gradlew.bat](frontend/android/gradlew.bat) | 提供运行、构建或部署辅助 |
| [frontend/android/settings.gradle.kts](frontend/android/settings.gradle.kts) | 配置构建、应用启动或环境参数 |
| [frontend/ios/Flutter/flutter_export_environment.sh](frontend/ios/Flutter/flutter_export_environment.sh) | 提供运行、构建或部署辅助 |
| [frontend/ios/Runner/AppDelegate.swift](frontend/ios/Runner/AppDelegate.swift) | 该目录下的业务实现或工具代码。可从 `application` 、 `didInitializeImplicitFlutterEngine` 开始 |
| [frontend/ios/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json](frontend/ios/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json) | 提供工程配置、界面资源或结构化数据 |
| [frontend/ios/Runner/Assets.xcassets/LaunchImage.imageset/Contents.json](frontend/ios/Runner/Assets.xcassets/LaunchImage.imageset/Contents.json) | 提供工程配置、界面资源或结构化数据 |
| [frontend/ios/Runner/GeneratedPluginRegistrant.h](frontend/ios/Runner/GeneratedPluginRegistrant.h) | 该目录下的业务实现或工具代码 |
| [frontend/ios/Runner/GeneratedPluginRegistrant.m](frontend/ios/Runner/GeneratedPluginRegistrant.m) | 该目录下的业务实现或工具代码 |
| [frontend/ios/Runner/Runner-Bridging-Header.h](frontend/ios/Runner/Runner-Bridging-Header.h) | 该目录下的业务实现或工具代码 |
| [frontend/ios/Runner/SceneDelegate.swift](frontend/ios/Runner/SceneDelegate.swift) | 该目录下的业务实现或工具代码。可从 `SceneDelegate` 开始 |
| [frontend/ios/RunnerTests/RunnerTests.swift](frontend/ios/RunnerTests/RunnerTests.swift) | 该目录下的业务实现或工具代码。可从 `RunnerTests` 、 `testExample` 开始 |
| [frontend/lib/api_client.dart](frontend/lib/api_client.dart) | 接口客户端。可从 `BackendClient` 、 `OpenAIClient` 、 `ModePrompts` 开始 |
| [frontend/lib/config.dart](frontend/lib/config.dart) | 配置构建、应用启动或环境参数。可从 `ChatMode` 、 `AppConfig` 开始 |
| [frontend/lib/main.dart](frontend/lib/main.dart) | Flutter 入口。可从 `AIChatApp` 、 `_Splash` 开始 |
| [frontend/lib/models.dart](frontend/lib/models.dart) | 定义接口或业务数据结构。可从 `AuthResult` 、 `AIConfigSummary` 、 `AIConfigFull` 、 `FileItem` 开始 |
| [frontend/lib/screens/ai_config_page.dart](frontend/lib/screens/ai_config_page.dart) | 实现页面、组件或用户交互。可从 `AIConfigPage` 、 `_AIConfigPageState` 、 `_Empty` 、 `_ConfigDialog` 开始 |
| [frontend/lib/screens/auth_page.dart](frontend/lib/screens/auth_page.dart) | 实现页面、组件或用户交互。可从 `AuthPage` 、 `_AuthPageState` 、 `BackendUrlEditor` 、 `_BackendUrlEditorState` 开始 |
| [frontend/lib/screens/chat_page.dart](frontend/lib/screens/chat_page.dart) | 实现页面、组件或用户交互。可从 `ChatPage` 、 `_ChatPageState` 、 `_EmptyChat` 、 `_Typing` 开始 |
| [frontend/lib/screens/cloud_disk_page.dart](frontend/lib/screens/cloud_disk_page.dart) | 实现页面、组件或用户交互。可从 `CloudDiskPage` 、 `_CloudDiskPageState` 、 `_QuotaCard` 开始 |
| [frontend/lib/screens/home_page.dart](frontend/lib/screens/home_page.dart) | 实现页面、组件或用户交互。可从 `HomePage` 、 `_HomePageState` 开始 |
| [frontend/lib/screens/settings_page.dart](frontend/lib/screens/settings_page.dart) | 实现页面、组件或用户交互。可从 `SettingsPage` 开始 |
| [frontend/lib/store.dart](frontend/lib/store.dart) | 管理本地状态、偏好或持久化。可从 `AppStore` 开始 |
| [frontend/lib/theme.dart](frontend/lib/theme.dart) | 该目录下的业务实现或工具代码。可从 `AppTheme` 、 `Humanize` 开始 |
| [frontend/linux/CMakeLists.txt](frontend/linux/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [frontend/linux/flutter/CMakeLists.txt](frontend/linux/flutter/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [frontend/linux/flutter/generated_plugins.cmake](frontend/linux/flutter/generated_plugins.cmake) | 提供工程配置、界面资源或结构化数据 |
| [frontend/linux/runner/CMakeLists.txt](frontend/linux/runner/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [frontend/linux/runner/my_application.h](frontend/linux/runner/my_application.h) | 该目录下的业务实现或工具代码 |
| [frontend/macos/Flutter/GeneratedPluginRegistrant.swift](frontend/macos/Flutter/GeneratedPluginRegistrant.swift) | 该目录下的业务实现或工具代码。可从 `RegisterGeneratedPlugins` 开始 |
| [frontend/macos/Runner/AppDelegate.swift](frontend/macos/Runner/AppDelegate.swift) | 该目录下的业务实现或工具代码。可从 `AppDelegate` 、 `applicationShouldTerminateAfterLastWindowClosed` 、 `applicationSupportsSecureRestorableState` 开始 |
| [frontend/macos/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json](frontend/macos/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json) | 提供工程配置、界面资源或结构化数据 |
| [frontend/macos/Runner/MainFlutterWindow.swift](frontend/macos/Runner/MainFlutterWindow.swift) | 该目录下的业务实现或工具代码。可从 `MainFlutterWindow` 、 `awakeFromNib` 开始 |
| [frontend/macos/RunnerTests/RunnerTests.swift](frontend/macos/RunnerTests/RunnerTests.swift) | 该目录下的业务实现或工具代码。可从 `RunnerTests` 、 `testExample` 开始 |
| [frontend/test/widget_test.dart](frontend/test/widget_test.dart) | 验证功能或回归场景 |
| [frontend/web/index.html](frontend/web/index.html) | 应用或子模块入口 |
| [frontend/web/manifest.json](frontend/web/manifest.json) | 提供工程配置、界面资源或结构化数据 |
| [frontend/windows/CMakeLists.txt](frontend/windows/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [frontend/windows/flutter/CMakeLists.txt](frontend/windows/flutter/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [frontend/windows/flutter/generated_plugins.cmake](frontend/windows/flutter/generated_plugins.cmake) | 提供工程配置、界面资源或结构化数据 |
| [frontend/windows/runner/CMakeLists.txt](frontend/windows/runner/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [frontend/windows/runner/Runner.rc](frontend/windows/runner/Runner.rc) | 提供工程配置、界面资源或结构化数据 |
| [frontend/windows/runner/flutter_window.cpp](frontend/windows/runner/flutter_window.cpp) | 该目录下的业务实现或工具代码 |
| [frontend/windows/runner/flutter_window.h](frontend/windows/runner/flutter_window.h) | 该目录下的业务实现或工具代码。可从 `FlutterWindow` 开始 |
| [frontend/windows/runner/main.cpp](frontend/windows/runner/main.cpp) | 应用或子模块入口 |
| [frontend/windows/runner/resource.h](frontend/windows/runner/resource.h) | 该目录下的业务实现或工具代码 |
| [frontend/windows/runner/utils.cpp](frontend/windows/runner/utils.cpp) | 该目录下的业务实现或工具代码 |
| [frontend/windows/runner/utils.h](frontend/windows/runner/utils.h) | 该目录下的业务实现或工具代码 |
| [frontend/windows/runner/win32_window.cpp](frontend/windows/runner/win32_window.cpp) | 该目录下的业务实现或工具代码。可从 `WindowClassRegistrar` 开始 |
| [frontend/windows/runner/win32_window.h](frontend/windows/runner/win32_window.h) | 该目录下的业务实现或工具代码。可从 `Win32Window` 、 `Point` 、 `Size` 开始 |

## 第三方、框架及设计器文件

这些文件主要由上游依赖、构建框架或设计器提供。面试讲解可从它们如何支撑项目入手。

- [frontend/ios/Flutter/ephemeral/flutter_lldb_helper.py](frontend/ios/Flutter/ephemeral/flutter_lldb_helper.py)
- [frontend/linux/flutter/generated_plugin_registrant.h](frontend/linux/flutter/generated_plugin_registrant.h)
- [frontend/macos/Flutter/ephemeral/flutter_export_environment.sh](frontend/macos/Flutter/ephemeral/flutter_export_environment.sh)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/binary_messenger_impl.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/binary_messenger_impl.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/byte_buffer_streams.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/byte_buffer_streams.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/basic_message_channel.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/basic_message_channel.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/binary_messenger.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/binary_messenger.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/byte_streams.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/byte_streams.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/dart_project.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/dart_project.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/encodable_value.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/encodable_value.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/engine_method_result.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/engine_method_result.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_channel.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_channel.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_sink.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_sink.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_stream_handler.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_stream_handler.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_stream_handler_functions.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/event_stream_handler_functions.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/flutter_engine.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/flutter_engine.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/flutter_view.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/flutter_view.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/flutter_view_controller.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/flutter_view_controller.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/message_codec.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/message_codec.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_call.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_call.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_channel.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_channel.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_codec.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_codec.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_result.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_result.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_result_functions.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/method_result_functions.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/plugin_registrar.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/plugin_registrar.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/plugin_registrar_windows.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/plugin_registrar_windows.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/plugin_registry.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/plugin_registry.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/standard_codec_serializer.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/standard_codec_serializer.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/standard_message_codec.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/standard_message_codec.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/standard_method_codec.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/standard_method_codec.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/texture_registrar.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/include/flutter/texture_registrar.h)
- [frontend/windows/flutter/ephemeral/cpp_client_wrapper/texture_registrar_impl.h](frontend/windows/flutter/ephemeral/cpp_client_wrapper/texture_registrar_impl.h)
- [frontend/windows/flutter/ephemeral/flutter_export.h](frontend/windows/flutter/ephemeral/flutter_export.h)
- [frontend/windows/flutter/ephemeral/flutter_messenger.h](frontend/windows/flutter/ephemeral/flutter_messenger.h)
- [frontend/windows/flutter/ephemeral/flutter_plugin_registrar.h](frontend/windows/flutter/ephemeral/flutter_plugin_registrar.h)
- [frontend/windows/flutter/ephemeral/flutter_texture_registrar.h](frontend/windows/flutter/ephemeral/flutter_texture_registrar.h)
- [frontend/windows/flutter/ephemeral/flutter_windows.h](frontend/windows/flutter/ephemeral/flutter_windows.h)
- [frontend/windows/flutter/ephemeral/generated_config.cmake](frontend/windows/flutter/ephemeral/generated_config.cmake)
- [frontend/windows/flutter/generated_plugin_registrant.h](frontend/windows/flutter/generated_plugin_registrant.h)

本页列出 72 个可阅读的项目文件，以及 39 个第三方或生成文件。
