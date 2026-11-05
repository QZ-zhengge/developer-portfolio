import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;

import 'config.dart';
import 'models.dart';

/// 后端 API 客户端：账号、AI 配置、云盘。
/// 对话请求不经过本客户端，见 [OpenAIClient]。
class BackendClient {
  BackendClient(this.baseUrl, this.token);
  final String baseUrl;
  final String? token;

  Map<String, String> get _authHeaders => {
        if (token != null) 'Authorization': 'Bearer $token',
      };

  Uri _u(String path) => Uri.parse('$baseUrl$path');

  void setToken(String? t) {
    // token 不可变字段，调用方应重建实例
    throw UnimplementedError('请重建 BackendClient 实例');
  }

  // ---------- auth ----------

  Future<AuthResult> register(String username, String password) async {
    final r = await http.post(
      _u('/api/auth/register'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username, 'password': password}),
    );
    if (r.statusCode >= 400) {
      throw _err(r);
    }
    return AuthResult.fromJson(jsonDecode(r.body));
  }

  Future<AuthResult> login(String username, String password) async {
    final r = await http.post(
      _u('/api/auth/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username, 'password': password}),
    );
    if (r.statusCode >= 400) {
      throw _err(r);
    }
    return AuthResult.fromJson(jsonDecode(r.body));
  }

  Future<AuthResult> me() async {
    final r = await http.get(_u('/api/auth/me'), headers: _authHeaders);
    if (r.statusCode >= 400) {
      throw _err(r);
    }
    return AuthResult.fromJson(jsonDecode(r.body));
  }

  // ---------- ai configs ----------

  Future<List<AIConfigSummary>> listConfigs() async {
    final r = await http.get(_u('/api/ai-configs'), headers: _authHeaders);
    if (r.statusCode >= 400) throw _err(r);
    final list = jsonDecode(r.body) as List;
    return list.map((e) => AIConfigSummary.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<AIConfigSummary> createConfig({
    required String name,
    required String baseUrl,
    required String apiKey,
    required String model,
    Map<String, dynamic>? extra,
  }) async {
    final r = await http.post(
      _u('/api/ai-configs'),
      headers: {
        'Content-Type': 'application/json',
        ..._authHeaders,
      },
      body: jsonEncode({
        'name': name,
        'base_url': baseUrl,
        'api_key': apiKey,
        'model': model,
        'extra': extra,
      }),
    );
    if (r.statusCode >= 400) throw _err(r);
    return AIConfigSummary.fromJson(jsonDecode(r.body));
  }

  Future<AIConfigFull> getConfig(int id) async {
    final r = await http.get(_u('/api/ai-configs/$id'), headers: _authHeaders);
    if (r.statusCode >= 400) throw _err(r);
    return AIConfigFull.fromJson(jsonDecode(r.body));
  }

  Future<AIConfigSummary> updateConfig({
    required int id,
    required String name,
    required String baseUrl,
    required String apiKey,
    required String model,
    Map<String, dynamic>? extra,
  }) async {
    final r = await http.put(
      _u('/api/ai-configs/$id'),
      headers: {
        'Content-Type': 'application/json',
        ..._authHeaders,
      },
      body: jsonEncode({
        'name': name,
        'base_url': baseUrl,
        'api_key': apiKey,
        'model': model,
        'extra': extra,
      }),
    );
    if (r.statusCode >= 400) throw _err(r);
    return AIConfigSummary.fromJson(jsonDecode(r.body));
  }

  Future<void> deleteConfig(int id) async {
    final r = await http.delete(_u('/api/ai-configs/$id'), headers: _authHeaders);
    if (r.statusCode >= 400) throw _err(r);
  }

  // ---------- files ----------

  Future<List<FileItem>> listFiles() async {
    final r = await http.get(_u('/api/files'), headers: _authHeaders);
    if (r.statusCode >= 400) throw _err(r);
    final list = jsonDecode(r.body) as List;
    return list.map((e) => FileItem.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<QuotaInfo> quota() async {
    final r = await http.get(_u('/api/files/quota'), headers: _authHeaders);
    if (r.statusCode >= 400) throw _err(r);
    return QuotaInfo.fromJson(jsonDecode(r.body));
  }

  Future<FileItem> uploadFile(File file) async {
    final req = http.MultipartRequest('POST', _u('/api/files'))
      ..headers.addAll(_authHeaders)
      ..files.add(await http.MultipartFile.fromPath(
        'file',
        file.path,
        filename: file.path.split(Platform.pathSeparator).last,
      ));
    final resp = await req.send();
    final body = await resp.stream.bytesToString();
    if (resp.statusCode >= 400) {
      throw Exception('上传失败 (${resp.statusCode}): $body');
    }
    return FileItem.fromJson(jsonDecode(body));
  }

  /// 下载文件到本地 [targetPath]。
  Future<void> downloadFile(int id, String targetPath) async {
    final r = await http.get(_u('/api/files/$id/download'), headers: _authHeaders);
    if (r.statusCode >= 400) throw _err(r);
    final f = File(targetPath);
    await f.parent.create(recursive: true);
    await f.writeAsBytes(r.bodyBytes);
  }

  Future<void> deleteFile(int id) async {
    final r = await http.delete(_u('/api/files/$id'), headers: _authHeaders);
    if (r.statusCode >= 400) throw _err(r);
  }

  Exception _err(http.Response r) {
    String detail = r.body;
    try {
      final j = jsonDecode(r.body);
      if (j is Map && j['detail'] != null) detail = j['detail'].toString();
    } catch (_) {}
    return Exception('HTTP ${r.statusCode}: $detail');
  }
}

/// OpenAI 兼容对话客户端。
///
/// 设计要点：
/// - 请求由前端**直接**通过 HTTPS 发往用户配置的 base_url，不经过我们后端，
///   避免用户对话内容与 API key 在我们服务器明文流转。
/// - API key 仅在内存中临时持有，不持久化到磁盘。
/// - 仅支持 https:// 与 http://（开发期）；生产环境强烈建议仅 https。
class OpenAIClient {
  OpenAIClient({required this.baseUrl, required this.apiKey});
  final String baseUrl;
  final String apiKey;

  Uri _chatUri() {
    final base = baseUrl.endsWith('/') ? baseUrl.substring(0, baseUrl.length - 1) : baseUrl;
    return Uri.parse('$base/chat/completions');
  }

  /// 非流式补全。
  Future<String> chat({
    required String model,
    required List<ChatMessage> messages,
    double? temperature,
    int? maxTokens,
  }) async {
    final body = <String, dynamic>{
      'model': model,
      'messages': messages.map((m) => m.toApiJson()).toList(),
      'stream': false,
    };
    if (temperature != null) body['temperature'] = temperature;
    if (maxTokens != null) body['max_tokens'] = maxTokens;

    final r = await http.post(
      _chatUri(),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $apiKey',
      },
      body: jsonEncode(body),
    );
    if (r.statusCode >= 400) {
      throw Exception('对话失败 (${r.statusCode}): ${r.body}');
    }
    final data = jsonDecode(r.body) as Map<String, dynamic>;
    final choices = data['choices'] as List;
    if (choices.isEmpty) throw Exception('对话返回为空');
    final msg = (choices.first as Map<String, dynamic>)['message'] as Map<String, dynamic>;
    return msg['content'] as String;
  }

  /// 流式补全（SSE）。返回一个 Stream，每次 yield 一段增量文本。
  Stream<String> chatStream({
    required String model,
    required List<ChatMessage> messages,
    double? temperature,
    int? maxTokens,
  }) async* {
    final body = <String, dynamic>{
      'model': model,
      'messages': messages.map((m) => m.toApiJson()).toList(),
      'stream': true,
    };
    if (temperature != null) body['temperature'] = temperature;
    if (maxTokens != null) body['max_tokens'] = maxTokens;

    final req = http.Request('POST', _chatUri())
      ..headers.addAll({
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $apiKey',
        'Accept': 'text/event-stream',
      })
      ..body = jsonEncode(body);

    final client = http.Client();
    try {
      final resp = await client.send(req);
      if (resp.statusCode >= 400) {
        final bodyStr = await resp.stream.bytesToString();
        throw Exception('对话失败 (${resp.statusCode}): $bodyStr');
      }
      // 解析 SSE：行以 "data: " 开头，结束标记 "[DONE]"。
      final buffer = StringBuffer();
      await for (final chunk in resp.stream.transform(utf8.decoder)) {
        buffer.write(chunk);
        final raw = buffer.toString();
        buffer.clear();
        final lines = raw.split('\n');
        // 若最后一段不含换行，留到下次
        if (!raw.endsWith('\n') && lines.isNotEmpty) {
          buffer.write(lines.removeLast());
        }
        for (final line in lines) {
          final s = line.trim();
          if (s.isEmpty || s.startsWith(':')) continue;
          if (!s.startsWith('data:')) continue;
          final payload = s.substring(5).trim();
          if (payload == '[DONE]') return;
          try {
            final j = jsonDecode(payload) as Map<String, dynamic>;
            final choices = j['choices'] as List?;
            if (choices == null || choices.isEmpty) continue;
            final delta = (choices.first as Map<String, dynamic>)['delta'] as Map<String, dynamic>?;
            final piece = delta?['content'];
            if (piece is String && piece.isNotEmpty) yield piece;
          } catch (_) {
            // 忽略单行解析错误
          }
        }
      }
    } finally {
      client.close();
    }
  }
}

/// Work/Code 模式的系统提示词。
class ModePrompts {
  static const String workSystem = '''
你是一个高效的工作助手。回答需简洁、结构清晰、可执行。
优先给出结论，再补充必要的背景与步骤。
如需产出文档，请使用 Markdown 格式，并在文末以单独一段标注：
[FILE: 建议文件名.扩展名]
''';

  static const String codeSystem = '''
你是一个资深编程助手。请遵循以下规则：
1. 代码需带语言标签的 Markdown 代码块。
2. 关键逻辑加注释，避免无谓的冗长解释。
3. 若涉及多文件，请分别给出，并以单独一段标注：
[FILE: 相对路径/文件名]
4. 默认考虑可读性、错误处理与最小依赖。
''';
}
