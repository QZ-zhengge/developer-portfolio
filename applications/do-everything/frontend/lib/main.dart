import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'screens/auth_page.dart';
import 'screens/home_page.dart';
import 'store.dart';
import 'theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const AIChatApp());
}

class AIChatApp extends StatelessWidget {
  const AIChatApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => AppStore(),
      child: Consumer<AppStore>(
        builder: (context, store, _) {
          return MaterialApp(
            title: 'AI 对话',
            debugShowCheckedModeBanner: false,
            theme: AppTheme.light(),
            darkTheme: AppTheme.dark(),
            themeMode: ThemeMode.system,
            home: !store.initialized
                ? const _Splash()
                : (store.isLoggedIn ? const HomePage() : const AuthPage()),
          );
        },
      ),
    );
  }
}

class _Splash extends StatelessWidget {
  const _Splash();
  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.chat_outlined, size: 64),
            SizedBox(height: 12),
            CircularProgressIndicator(),
            SizedBox(height: 12),
            Text('正在加载…'),
          ],
        ),
      ),
    );
  }
}
