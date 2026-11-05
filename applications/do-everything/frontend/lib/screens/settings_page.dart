import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../store.dart';
import '../theme.dart';

class SettingsPage extends StatelessWidget {
  const SettingsPage({super.key});

  @override
  Widget build(BuildContext context) {
    final store = context.watch<AppStore>();
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text('账号', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(Icons.person_outline),
                title: const Text('用户名'),
                subtitle: Text(store.username ?? '-'),
              ),
              ListTile(
                leading: const Icon(Icons.storage_outlined),
                title: const Text('配额'),
                subtitle: Text(
                  '${Humanize.bytes(store.usedBytes)} / ${Humanize.bytes(store.quotaBytes)}'
                  '（${Humanize.percent(store.usedBytes, store.quotaBytes)}）',
                ),
              ),
              ListTile(
                leading: const Icon(Icons.refresh),
                title: const Text('刷新配额'),
                onTap: () => store.refreshQuota(),
              ),
            ],
          ),
        ),
        const SizedBox(height: 24),
        Text('后端', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        Card(
          child: ListTile(
            leading: const Icon(Icons.dns_outlined),
            title: const Text('后端地址'),
            subtitle: Text(store.backendUrl),
            onTap: () => _editBackendUrl(context, store),
          ),
        ),
        const SizedBox(height: 24),
        Text('关于', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        const Card(
          child: Column(
            children: [
              ListTile(
                leading: Icon(Icons.info_outline),
                title: Text('AI 对话工具'),
                subtitle: Text('Flutter 全平台 · OpenAI 兼容 · 端到端加密'),
              ),
              ListTile(
                leading: Icon(Icons.lock_outline),
                title: Text('隐私说明'),
                subtitle: Text(
                  '对话请求由前端直接通过 HTTPS 发往用户配置的 AI 服务，'
                  '不经过本后端。API key 由后端 AES 加密存储，仅用户本人可解密获取。',
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 24),
        FilledButton.tonalIcon(
          onPressed: () async {
            await store.logout();
          },
          icon: const Icon(Icons.logout),
          label: const Text('退出登录'),
        ),
      ],
    );
  }

  Future<void> _editBackendUrl(BuildContext context, AppStore store) async {
    final ctrl = TextEditingController(text: store.backendUrl);
    final url = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('后端地址'),
        content: TextField(
          controller: ctrl,
          decoration: const InputDecoration(hintText: 'http://127.0.0.1:8000'),
          autofocus: true,
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('取消')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('保存')),
        ],
      ),
    );
    if (url != null && url.isNotEmpty) {
      await store.setBackendUrl(url);
    }
  }
}
