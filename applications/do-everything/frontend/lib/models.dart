import 'dart:convert';

/// 数据模型。

class AuthResult {
  final String accessToken;
  final String username;
  final int quotaBytes;
  final int usedBytes;
  AuthResult({
    required this.accessToken,
    required this.username,
    required this.quotaBytes,
    required this.usedBytes,
  });
  factory AuthResult.fromJson(Map<String, dynamic> j) => AuthResult(
        accessToken: j['access_token'] as String,
        username: j['username'] as String,
        quotaBytes: j['quota_bytes'] as int,
        usedBytes: j['used_bytes'] as int,
      );
}

class AIConfigSummary {
  final int id;
  final String name;
  final String baseUrl;
  final String model;
  final String createdAt;
  AIConfigSummary({
    required this.id,
    required this.name,
    required this.baseUrl,
    required this.model,
    required this.createdAt,
  });
  factory AIConfigSummary.fromJson(Map<String, dynamic> j) => AIConfigSummary(
        id: j['id'] as int,
        name: j['name'] as String,
        baseUrl: j['base_url'] as String,
        model: j['model'] as String,
        createdAt: j['created_at'] as String,
      );
}

class AIConfigFull {
  final int id;
  final String name;
  final String baseUrl;
  final String apiKey;
  final String model;
  final Map<String, dynamic>? extra;
  final String createdAt;
  AIConfigFull({
    required this.id,
    required this.name,
    required this.baseUrl,
    required this.apiKey,
    required this.model,
    required this.extra,
    required this.createdAt,
  });
  factory AIConfigFull.fromJson(Map<String, dynamic> j) => AIConfigFull(
        id: j['id'] as int,
        name: j['name'] as String,
        baseUrl: j['base_url'] as String,
        apiKey: j['api_key'] as String,
        model: j['model'] as String,
        extra: j['extra'] is Map ? Map<String, dynamic>.from(j['extra'] as Map) : null,
        createdAt: j['created_at'] as String,
      );
}

class FileItem {
  final int id;
  final String filename;
  final int size;
  final String? mimeType;
  final String? kind;
  final String createdAt;
  FileItem({
    required this.id,
    required this.filename,
    required this.size,
    required this.mimeType,
    required this.kind,
    required this.createdAt,
  });
  factory FileItem.fromJson(Map<String, dynamic> j) => FileItem(
        id: j['id'] as int,
        filename: j['filename'] as String,
        size: j['size'] as int,
        mimeType: j['mime_type'] as String?,
        kind: j['kind'] as String?,
        createdAt: j['created_at'] as String,
      );
}

class QuotaInfo {
  final int quotaBytes;
  final int usedBytes;
  final int freeBytes;
  QuotaInfo({
    required this.quotaBytes,
    required this.usedBytes,
    required this.freeBytes,
  });
  factory QuotaInfo.fromJson(Map<String, dynamic> j) => QuotaInfo(
        quotaBytes: j['quota_bytes'] as int,
        usedBytes: j['used_bytes'] as int,
        freeBytes: j['free_bytes'] as int,
      );
}

/// 对话消息（OpenAI 兼容格式）。
class ChatMessage {
  final String role; // system | user | assistant
  String content;
  final DateTime ts;
  ChatMessage({required this.role, required this.content, required this.ts});

  Map<String, dynamic> toApiJson() => {'role': role, 'content': content};
}

/// 序列化辅助。
String encodeJson(Map<String, dynamic> m) => jsonEncode(m);
Map<String, dynamic> decodeJson(String s) =>
    Map<String, dynamic>.from(jsonDecode(s) as Map);
