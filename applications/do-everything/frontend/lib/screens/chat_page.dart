import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../config.dart';
import '../models.dart';
import '../store.dart';

class ChatPage extends StatefulWidget {
  const ChatPage({super.key});

  @override
  State<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends State<ChatPage> {
  final List<ChatMessage> _messages = [];
  final _inputCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();
  ChatMode _mode = ChatMode.work;
  bool _sending = false;
  String? _statusError;

  Future<void> _send() async {
    final text = _inputCtrl.text.trim();
    if (text.isEmpty || _sending) return;
    _inputCtrl.clear();

    final store = context.read<AppStore>();
    final activeId = store.activeConfigId;
    if (activeId == null) {
      setState(() => _statusError = '请先在「AI 配置」中选择一个配置');
      return;
    }

    setState(() {
      _statusError = null;
      _messages.add(ChatMessage(role: 'user', content: text, ts: DateTime.now()));
      _messages.add(ChatMessage(role: 'assistant', content: '', ts: DateTime.now()));
      _sending = true;
    });
    _scrollToBottom();

    try {
      final cfg = await store.backend.getConfig(activeId);
      final client = OpenAIClient(baseUrl: cfg.baseUrl, apiKey: cfg.apiKey);
      final systemPrompt =
          _mode == ChatMode.code ? ModePrompts.codeSystem : ModePrompts.workSystem;

      final history = <ChatMessage>[
        ChatMessage(role: 'system', content: systemPrompt, ts: DateTime.now()),
        ..._messages
            .where((m) => m.role != 'system' && m.content.isNotEmpty)
            .toList()
            .reversed
            .skip(1) // 最后一条 assistant 占位
            .toList()
            .reversed,
      ];

      final tempVal = cfg.extra?['temperature'];
      final temperature = tempVal is num ? tempVal.toDouble() : null;

      final buffer = StringBuffer();
      await for (final piece in client.chatStream(
        model: cfg.model,
        messages: history,
        temperature: temperature,
      )) {
        buffer.write(piece);
        setState(() {
          _messages.last.content = buffer.toString();
        });
        _scrollToBottom();
      }
      if (buffer.isEmpty) {
        // 流式无内容，回退非流式
        final reply = await client.chat(
          model: cfg.model,
          messages: history,
          temperature: temperature,
        );
        setState(() {
          _messages.last.content = reply;
        });
      }
      // 自动保存生成的文档/代码到云盘
      await _maybeAutoSave(buffer.toString());
    } catch (e) {
      setState(() {
        _messages.last.content = '⚠️ 请求失败：$e';
      });
    } finally {
      if (mounted) {
        setState(() => _sending = false);
        _scrollToBottom();
      }
    }
  }

  /// 解析 [FILE: 名称] 标记并自动保存到云盘。
  Future<void> _maybeAutoSave(String content) async {
    final reg = RegExp(r'\[FILE:\s*([^\]\n]+?)\s*\]');
    final matches = reg.allMatches(content);
    if (matches.isEmpty) return;
    final store = context.read<AppStore>();
    int saved = 0;
    for (final m in matches) {
      final filename = m.group(1)!.trim();
      // 提取紧随其后的代码块作为文件内容
      final after = content.substring(m.end);
      final codeReg = RegExp(r'```[^\n]*\n([\s\S]*?)```');
      final cm = codeReg.firstMatch(after);
      final fileContent = cm?.group(1) ?? '';
      try {
        final tmpDir = await Directory.systemTemp.createTemp('aichat_');
        final path = '${tmpDir.path}/$filename';
        await File(path).writeAsString(fileContent);
        await store.backend.uploadFile(File(path));
        saved++;
      } catch (_) {
        // 静默失败，不打扰对话流
      }
    }
    if (saved > 0 && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('已自动保存 $saved 个文件到云盘')),
      );
    }
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 120),
          curve: Curves.easeOut,
        );
      }
    });
  }

  void _clear() {
    setState(() {
      _messages.clear();
      _statusError = null;
    });
  }

  @override
  void dispose() {
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        // 顶部模式切换
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          child: Row(
            children: [
              SegmentedButton<ChatMode>(
                segments: const [
                  ButtonSegment(
                    value: ChatMode.work,
                    icon: Icon(Icons.work_outline),
                    label: Text('Work'),
                  ),
                  ButtonSegment(
                    value: ChatMode.code,
                    icon: Icon(Icons.code),
                    label: Text('Code'),
                  ),
                ],
                selected: {_mode},
                onSelectionChanged: (s) => setState(() => _mode = s.first),
              ),
              const Spacer(),
              if (_messages.isNotEmpty)
                IconButton(
                  tooltip: '清空对话',
                  icon: const Icon(Icons.delete_sweep_outlined),
                  onPressed: _sending ? null : _clear,
                ),
            ],
          ),
        ),
        if (_statusError != null)
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: Row(
              children: [
                Expanded(
                  child: Text(_statusError!,
                      style: TextStyle(color: Theme.of(context).colorScheme.error)),
                ),
                TextButton(onPressed: () => setState(() => _statusError = null), child: const Text('关闭')),
              ],
            ),
          ),
        Expanded(
          child: _messages.isEmpty
              ? const _EmptyChat()
              : ListView.builder(
                  controller: _scrollCtrl,
                  padding: const EdgeInsets.all(12),
                  itemCount: _messages.length,
                  itemBuilder: (_, i) {
                    final m = _messages[i];
                    final isUser = m.role == 'user';
                    return Align(
                      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                      child: ConstrainedBox(
                        constraints: BoxConstraints(
                          maxWidth: MediaQuery.of(context).size.width * 0.78,
                        ),
                        child: Card(
                          color: isUser
                              ? Theme.of(context).colorScheme.primaryContainer
                              : null,
                          child: Padding(
                            padding: const EdgeInsets.all(10),
                            child: isUser
                                ? Text(m.content)
                                : m.content.isEmpty && _sending && i == _messages.length - 1
                                    ? const _Typing()
                                    : MarkdownBody(
                                        data: m.content,
                                        selectable: true,
                                      ),
                          ),
                        ),
                      ),
                    );
                  },
                ),
        ),
        const Divider(height: 1),
        Padding(
          padding: const EdgeInsets.all(8),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _inputCtrl,
                  minLines: 1,
                  maxLines: 6,
                  decoration: const InputDecoration(
                    hintText: '输入消息，回车发送（Shift+回车换行）',
                    border: OutlineInputBorder(),
                    isDense: true,
                  ),
                  onSubmitted: (_) => _send(),
                  textInputAction: TextInputAction.send,
                ),
              ),
              const SizedBox(width: 8),
              FilledButton(
                onPressed: _sending ? null : _send,
                child: _sending
                    ? const SizedBox(
                        width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.send),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _EmptyChat extends StatelessWidget {
  const _EmptyChat();

  @override
  Widget build(BuildContext context) {
    final store = context.watch<AppStore>();
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(Icons.chat_outlined, size: 64, color: Theme.of(context).disabledColor),
          const SizedBox(height: 12),
          Text(
            store.activeConfigId == null ? '请先在「AI 配置」中选一个配置' : '开始对话吧',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 4),
          const Text('Work 模式：通用工作助手 · Code 模式：编程助手（自动保存代码块到云盘）'),
        ],
      ),
    );
  }
}

class _Typing extends StatelessWidget {
  const _Typing();
  @override
  Widget build(BuildContext context) {
    return const Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
        SizedBox(width: 8),
        Text('思考中…'),
      ],
    );
  }
}
