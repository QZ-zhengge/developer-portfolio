import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api_client.dart';
import 'config.dart';
import 'models.dart';

/// 全局应用状态。
class AppStore extends ChangeNotifier {
  AppStore() {
    _init();
  }

  final _secure = const FlutterSecureStorage();

  bool _initialized = false;
  bool get initialized => _initialized;

  String _backendUrl = AppConfig.defaultBackendUrl;
  String get backendUrl => _backendUrl;

  String? _token;
  String? get token => _token;

  String? _username;
  String? get username => _username;

  int? _userId;
  int? get userId => _userId;

  int _quotaBytes = AppConfig.defaultQuotaBytes;
  int get quotaBytes => _quotaBytes;

  int _usedBytes = 0;
  int get usedBytes => _usedBytes;

  int? _activeConfigId;
  int? get activeConfigId => _activeConfigId;

  BackendClient get backend => BackendClient(_backendUrl, _token);

  bool get isLoggedIn => _token != null && _token!.isNotEmpty;

  Future<void> _init() async {
    final prefs = await SharedPreferences.getInstance();
    _backendUrl = prefs.getString(AppConfig.kPrefBackendUrl) ?? AppConfig.defaultBackendUrl;
    _activeConfigId = prefs.getInt(AppConfig.kPrefActiveConfigId);

    final savedToken = await _secure.read(key: 'token');
    final savedUser = await _secure.read(key: 'username');
    final savedUid = await _secure.read(key: 'user_id');
    if (savedToken != null && savedToken.isNotEmpty) {
      _token = savedToken;
      _username = savedUser;
      _userId = savedUid == null ? null : int.tryParse(savedUid);
      // 尝试拉取最新配额
      try {
        final me = await backend.me();
        _token = me.accessToken;
        _quotaBytes = me.quotaBytes;
        _usedBytes = me.usedBytes;
        await _secure.write(key: 'token', value: _token);
      } catch (_) {
        // 拉取失败保留本地 token
      }
    }
    _initialized = true;
    notifyListeners();
  }

  Future<void> setBackendUrl(String url) async {
    _backendUrl = url;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(AppConfig.kPrefBackendUrl, url);
    notifyListeners();
  }

  Future<void> _persistAuth(AuthResult r) async {
    _token = r.accessToken;
    _username = r.username;
    _quotaBytes = r.quotaBytes;
    _usedBytes = r.usedBytes;
    await _secure.write(key: 'token', value: r.accessToken);
    await _secure.write(key: 'username', value: r.username);
    notifyListeners();
  }

  Future<void> register(String username, String password) async {
    final r = await backend.register(username, password);
    await _persistAuth(r);
  }

  Future<void> login(String username, String password) async {
    final r = await backend.login(username, password);
    await _persistAuth(r);
  }

  Future<void> logout() async {
    _token = null;
    _username = null;
    _userId = null;
    _activeConfigId = null;
    await _secure.delete(key: 'token');
    await _secure.delete(key: 'username');
    await _secure.delete(key: 'user_id');
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(AppConfig.kPrefActiveConfigId);
    notifyListeners();
  }

  Future<void> refreshQuota() async {
    if (!isLoggedIn) return;
    try {
      final q = await backend.quota();
      _quotaBytes = q.quotaBytes;
      _usedBytes = q.usedBytes;
      notifyListeners();
    } catch (_) {}
  }

  Future<void> setActiveConfig(int? id) async {
    _activeConfigId = id;
    final prefs = await SharedPreferences.getInstance();
    if (id == null) {
      await prefs.remove(AppConfig.kPrefActiveConfigId);
    } else {
      await prefs.setInt(AppConfig.kPrefActiveConfigId, id);
    }
    notifyListeners();
  }

  /// 下载用本地保存目录（桌面端：Downloads/aichat；移动端：app 文档目录）。
  Future<String> _localDownloadDir() async {
    // 简化处理：用 Directory.current 下的 downloads 子目录
    // 生产可换 path_provider
    final dir = Directory('${Directory.current.path}/downloads');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    return dir.path;
  }

  Future<String> resolveDownloadPath(String filename) async {
    final dir = await _localDownloadDir();
    return '$dir/$filename';
  }
}
