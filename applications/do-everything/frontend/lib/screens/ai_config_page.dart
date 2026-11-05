import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models.dart';
import '../store.dart';

class AIConfigPage extends StatefulWidget {
  const AIConfigPage({super.key});

  @override
  State<AIConfigPage> createState() => _AIConfigPageState();
}

class _AIConfigPageState extends State<AIConfigPage> {
  List<AIConfigSummary> _list = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final store = context.read<AppStore>();
      _list = await store.backend.listConfigs();
    } catch (e) {
      _error = e.toString();
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openEditor([AIConfigSummary? existing]) async {
    final result = await showDialog<bool>(
      context: context,
      builder: (_) => _ConfigDialog(existing: existing),
    );
    if (result == true) _load();
  }

  Future<void> _delete(AIConfigSummary c) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('删除配置'),
        content: Text('确认删除「${c.name}」？'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('取消')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('删除')),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await context.read<AppStore>().backend.deleteConfig(c.id);
      _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('删除失败：$e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final store = context.watch<AppStore>();
    final activeId = store.activeConfigId;
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            const SizedBox(height: 12),
            FilledButton(onPressed: _load, child: const Text('重试')),
          ],
        ),
      );
    }
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openEditor(),
        icon: const Icon(Icons.add),
        label: const Text('新建配置'),
      ),
      body: _list.isEmpty
          ? const _Empty()
          : ListView.separated(
              padding: const EdgeInsets.all(12),
              itemCount: _list.length,
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemBuilder: (_, i) {
                final c = _list[i];
                final active = c.id == activeId;
                return ListTile(
                  leading: Icon(active ? Icons.star : Icons.star_border,
                      color: active ? Theme.of(context).colorScheme.primary : null),
                  title: Text(c.name),
                  subtitle: Text('${c.model}\n${c.baseUrl}',
                      maxLines: 2, overflow: TextOverflow.ellipsis),
                  isThreeLine: true,
                  trailing: PopupMenuButton<String>(
                    onSelected: (v) async {
                      if (v == 'edit') {
                        _openEditor(c);
                      } else if (v == 'delete') {
                        _delete(c);
                      } else if (v == 'activate') {
                        await store.setActiveConfig(c.id);
                      }
                    },
                    itemBuilder: (_) => [
                      const PopupMenuItem(value: 'activate', child: Text('设为当前使用')),
                      const PopupMenuItem(value: 'edit', child: Text('编辑')),
                      const PopupMenuItem(value: 'delete', child: Text('删除')),
                    ],
                  ),
                  onTap: () => store.setActiveConfig(c.id),
                );
              },
            ),
    );
  }
}

class _Empty extends StatelessWidget {
  const _Empty();

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(Icons.tune_outlined, size: 64, color: Theme.of(context).disabledColor),
          const SizedBox(height: 8),
          const Text('还没有 AI 配置，点击右下角新建'),
        ],
      ),
    );
  }
}

class _ConfigDialog extends StatefulWidget {
  const _ConfigDialog({this.existing});
  final AIConfigSummary? existing;

  @override
  State<_ConfigDialog> createState() => _ConfigDialogState();
}

class _ConfigDialogState extends State<_ConfigDialog> {
  final _formKey = GlobalKey<FormState>();
  late TextEditingController _name;
  late TextEditingController _baseUrl;
  late TextEditingController _apiKey;
  late TextEditingController _model;
  late TextEditingController _temperature;
  bool _loading = false;
  String? _error;
  bool _fetchingKey = false;

  @override
  void initState() {
    super.initState();
    _name = TextEditingController(text: widget.existing?.name ?? '');
    _baseUrl = TextEditingController(text: widget.existing?.baseUrl ?? 'https://api.openai.com/v1');
    _model = TextEditingController(text: widget.existing?.model ?? 'gpt-4o');
    _apiKey = TextEditingController();
    _temperature = TextEditingController(text: '0.7');
    if (widget.existing != null) _prefillKey();
  }

  Future<void> _prefillKey() async {
    setState(() => _fetchingKey = true);
    try {
      final full = await context.read<AppStore>().backend.getConfig(widget.existing!.id);
      _apiKey.text = full.apiKey;
      if (full.extra != null && full.extra!['temperature'] is num) {
        _temperature.text = full.extra!['temperature'].toString();
      }
    } catch (_) {}
    if (mounted) setState(() => _fetchingKey = false);
  }

  @override
  void dispose() {
    _name.dispose();
    _baseUrl.dispose();
    _apiKey.dispose();
    _model.dispose();
    _temperature.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final store = context.read<AppStore>();
      final temp = double.tryParse(_temperature.text.trim());
      final extra = temp == null ? null : {'temperature': temp};
      if (widget.existing == null) {
        await store.backend.createConfig(
          name: _name.text.trim(),
          baseUrl: _baseUrl.text.trim(),
          apiKey: _apiKey.text,
          model: _model.text.trim(),
          extra: extra,
        );
      } else {
        await store.backend.updateConfig(
          id: widget.existing!.id,
          name: _name.text.trim(),
          baseUrl: _baseUrl.text.trim(),
          apiKey: _apiKey.text,
          model: _model.text.trim(),
          extra: extra,
        );
      }
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(widget.existing == null ? '新建 AI 配置' : '编辑 AI 配置'),
      content: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 480),
        child: SingleChildScrollView(
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextFormField(
                  controller: _name,
                  decoration: const InputDecoration(labelText: '配置名称 *'),
                  validator: (v) => (v == null || v.isEmpty) ? '必填' : null,
                ),
                TextFormField(
                  controller: _baseUrl,
                  decoration: const InputDecoration(
                    labelText: 'Base URL *',
                    helperText: 'OpenAI 兼容地址，如 https://api.openai.com/v1',
                  ),
                  validator: (v) => (v == null || v.isEmpty) ? '必填' : null,
                ),
                TextFormField(
                  controller: _model,
                  decoration: const InputDecoration(labelText: '模型 *'),
                  validator: (v) => (v == null || v.isEmpty) ? '必填' : null,
                ),
                TextFormField(
                  controller: _apiKey,
                  decoration: InputDecoration(
                    labelText: 'API Key *',
                    helperText: '上传后由后端 AES 加密存储',
                    suffixIcon: _fetchingKey
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(strokeWidth: 2))
                        : null,
                  ),
                  obscureText: true,
                  validator: (v) => (v == null || v.isEmpty) ? '必填' : null,
                ),
                TextFormField(
                  controller: _temperature,
                  decoration: const InputDecoration(labelText: 'Temperature (可选)'),
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                ),
                if (_error != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(_error!,
                        style: TextStyle(color: Theme.of(context).colorScheme.error)),
                  ),
              ],
            ),
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: _loading ? null : () => Navigator.pop(context, false),
          child: const Text('取消'),
        ),
        FilledButton(
          onPressed: _loading ? null : _save,
          child: _loading
              ? const SizedBox(
                  width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Text('保存'),
        ),
      ],
    );
  }
}
