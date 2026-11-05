import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../store.dart';
import 'home_page.dart';

class AuthPage extends StatefulWidget {
  const AuthPage({super.key});

  @override
  State<AuthPage> createState() => _AuthPageState();
}

class _AuthPageState extends State<AuthPage> {
  final _formKey = GlobalKey<FormState>();
  bool _isLogin = true;
  String _username = '';
  String _password = '';
  bool _loading = false;
  String? _error;

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final store = context.read<AppStore>();
      if (_isLogin) {
        await store.login(_username, _password);
      } else {
        await store.register(_username, _password);
      }
      if (!mounted) return;
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(builder: (_) => const HomePage()),
      );
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 380),
          child: Card(
            elevation: 0,
            margin: const EdgeInsets.all(24),
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Form(
                key: _formKey,
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Icon(Icons.chat_outlined,
                        size: 56, color: Theme.of(context).colorScheme.primary),
                    const SizedBox(height: 8),
                    Text(
                      _isLogin ? '登录 AI 对话' : '注册新账号',
                      style: Theme.of(context).textTheme.headlineSmall,
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 24),
                    TextFormField(
                      decoration: const InputDecoration(
                        labelText: '用户名',
                        border: OutlineInputBorder(),
                        prefixIcon: Icon(Icons.person_outline),
                      ),
                      validator: (v) =>
                          (v == null || v.length < 3) ? '至少 3 个字符' : null,
                      onSaved: (v) => _username = v?.trim() ?? '',
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      decoration: const InputDecoration(
                        labelText: '密码',
                        border: OutlineInputBorder(),
                        prefixIcon: Icon(Icons.lock_outline),
                      ),
                      obscureText: true,
                      validator: (v) =>
                          (v == null || v.length < 6) ? '至少 6 个字符' : null,
                      onSaved: (v) => _password = v ?? '',
                    ),
                    const SizedBox(height: 16),
                    if (_error != null)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 12),
                        child: Text(
                          _error!,
                          style: TextStyle(
                              color: Theme.of(context).colorScheme.error),
                        ),
                      ),
                    FilledButton(
                      onPressed: _loading ? null : _submit,
                      child: _loading
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : Text(_isLogin ? '登录' : '注册'),
                    ),
                    TextButton(
                      onPressed: _loading
                          ? null
                          : () => setState(() {
                                _isLogin = !_isLogin;
                                _error = null;
                              }),
                      child: Text(_isLogin ? '没有账号？去注册' : '已有账号？去登录'),
                    ),
                    const Divider(),
                    const BackendUrlEditor(),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class BackendUrlEditor extends StatefulWidget {
  const BackendUrlEditor({super.key});

  @override
  State<BackendUrlEditor> createState() => _BackendUrlEditorState();
}

class _BackendUrlEditorState extends State<BackendUrlEditor> {
  late TextEditingController _c;
  bool _editing = false;

  @override
  void initState() {
    super.initState();
    final url = context.read<AppStore>().backendUrl;
    _c = TextEditingController(text: url);
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final store = context.watch<AppStore>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Icon(Icons.dns_outlined, size: 16),
            const SizedBox(width: 6),
            Expanded(
              child: !_editing
                  ? Text('后端：${store.backendUrl}',
                      style: Theme.of(context).textTheme.bodySmall)
                  : TextField(
                      controller: _c,
                      decoration: const InputDecoration(
                        isDense: true,
                        hintText: 'http://127.0.0.1:8000',
                      ),
                    ),
            ),
            IconButton(
              visualDensity: VisualDensity.compact,
              icon: Icon(_editing ? Icons.check : Icons.edit, size: 16),
              onPressed: () async {
                if (_editing) {
                  await store.setBackendUrl(_c.text.trim());
                  setState(() => _editing = false);
                } else {
                  setState(() => _editing = true);
                }
              },
            ),
          ],
        ),
      ],
    );
  }
}
