import 'dart:io';

import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:provider/provider.dart';

import '../models.dart';
import '../store.dart';
import '../theme.dart';

class CloudDiskPage extends StatefulWidget {
  const CloudDiskPage({super.key});

  @override
  State<CloudDiskPage> createState() => _CloudDiskPageState();
}

class _CloudDiskPageState extends State<CloudDiskPage> {
  List<FileItem> _files = [];
  QuotaInfo? _quota;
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
      final f = store.backend.listFiles();
      final q = store.backend.quota();
      _files = await f;
      _quota = await q;
      // 同步到全局 store
      if (_quota != null) {
        // ignore: use_build_context_synchronously
        context.read<AppStore>().refreshQuota();
      }
    } catch (e) {
      _error = e.toString();
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _upload() async {
    final result = await FilePicker.platform.pickFiles(allowMultiple: false);
    if (result == null || result.files.isEmpty) return;
    final path = result.files.first.path;
    if (path == null) return;
    try {
      await context.read<AppStore>().backend.uploadFile(File(path));
      _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('上传失败：$e')));
      }
    }
  }

  Future<void> _download(FileItem f) async {
    try {
      final store = context.read<AppStore>();
      final savePath = await store.resolveDownloadPath(f.filename);
      await store.backend.downloadFile(f.id, savePath);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('已下载到：$savePath'), duration: const Duration(seconds: 5)),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('下载失败：$e')));
      }
    }
  }

  Future<void> _delete(FileItem f) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('删除文件'),
        content: Text('确认删除「${f.filename}」？'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('取消')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('删除')),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await context.read<AppStore>().backend.deleteFile(f.id);
      _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('删除失败：$e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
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
        onPressed: _upload,
        icon: const Icon(Icons.upload_file),
        label: const Text('上传文件'),
      ),
      body: Column(
        children: [
          if (_quota != null) _QuotaCard(quota: _quota!),
          const Divider(height: 1),
          Expanded(
            child: _files.isEmpty
                ? const Center(child: Text('云盘为空'))
                : ListView.separated(
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    itemCount: _files.length,
                    separatorBuilder: (_, __) => const Divider(height: 1),
                    itemBuilder: (_, i) {
                      final f = _files[i];
                      final iconData = _iconForKind(f.kind);
                      return ListTile(
                        leading: Icon(iconData),
                        title: Text(f.filename, overflow: TextOverflow.ellipsis),
                        subtitle: Text(
                          '${Humanize.bytes(f.size)} · ${f.kind ?? '文件'} · ${f.createdAt}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        trailing: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            IconButton(
                              tooltip: '下载',
                              icon: const Icon(Icons.download_outlined),
                              onPressed: () => _download(f),
                            ),
                            IconButton(
                              tooltip: '删除',
                              icon: const Icon(Icons.delete_outline),
                              onPressed: () => _delete(f),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }

  IconData _iconForKind(String? kind) {
    switch (kind) {
      case 'image':
        return Icons.image_outlined;
      case 'document':
        return Icons.description_outlined;
      case 'code':
        return Icons.code;
      default:
        return Icons.insert_drive_file_outlined;
    }
  }
}

class _QuotaCard extends StatelessWidget {
  const _QuotaCard({required this.quota});
  final QuotaInfo quota;

  @override
  Widget build(BuildContext context) {
    final usedPct = quota.quotaBytes <= 0
        ? 0.0
        : (quota.usedBytes / quota.quotaBytes).clamp(0.0, 1.0);
    return Padding(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.cloud_outlined, size: 18),
              const SizedBox(width: 6),
              Text('云盘容量', style: Theme.of(context).textTheme.titleSmall),
              const Spacer(),
              Text(
                '${Humanize.bytes(quota.usedBytes)} / ${Humanize.bytes(quota.quotaBytes)}'
                '（剩余 ${Humanize.bytes(quota.freeBytes)}）',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ),
          const SizedBox(height: 8),
          LinearProgressIndicator(value: usedPct),
          const SizedBox(height: 4),
          Text(
            '${(usedPct * 100).toStringAsFixed(1)}% 已使用',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}
