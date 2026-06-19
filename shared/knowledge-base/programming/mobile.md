# 📱 编程 - 移动端开发 (Mobile)

> 最后更新: 2026-06-19

---

## 📊 移动端技术全景

```
                    App 开发
         ┌──────────────┼──────────────┐
         │              │              │
      原生开发       跨平台        新兴方案
    ┌───┼───┐     ┌───┼───┐     ┌───┼───┐
    │   │   │     │   │   │     │   │   │
 Android iOS  Flutter RN  KMP  PWA  Tauri  .NET MAUI
(Kotlin) (Swift)      │    
                  Compose Multiplatform
```

## Android 开发 (Kotlin + Jetpack Compose)

```kotlin
// Compose UI — 声明式
@Composable
fun Greeting(name: String) {
    var count by remember { mutableStateOf(0) }
    Column(modifier = Modifier.padding(16.dp)) {
        Text("Hello, $name! Count: $count")
        Button(onClick = { count++ }) { Text("Click me") }
    }
}

// 架构推荐: MVI (Model-View-Intent)
// 依赖注入: Hilt / Koin
// 网络: Ktor / Retrofit + OkHttp
// 本地: Room (SQLite) / DataStore (Preference)
// 异步: Kotlin Coroutines + Flow
// 图片: Coil 3 (Compose 原生)
// 导航: Navigation Compose
```

## iOS 开发 (Swift + SwiftUI)

```swift
// SwiftUI
struct GreetingView: View {
    @State private var count = 0
    var body: some View {
        VStack(spacing: 16) {
            Text("Hello! Count: \(count)")
            Button("Click me") { count += 1 }
        }
        .padding()
    }
}

// 架构: MVVM + Swift Concurrency (async/await)
// 网络: URLSession / Alamofire
// 本地: SwiftData / CoreData / UserDefaults
// 依赖: SPM (Swift Package Manager)
```

## Flutter 4 (Dart 4)

```dart
class GreetingWidget extends StatelessWidget {
  final String name;
  const GreetingWidget({super.key, required this.name});
  
  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text('Hello, $name!'),
        FilledButton(onPressed: () {}, child: const Text('Click me')),
      ],
    );
  }
}

// 推荐: Riverpod (状态管理) / go_router (导航) / Dio (网络)
// 桌面: Flutter Desktop (Windows/Mac/Linux) 已经稳定
// Web: Wasm 编译支持
```

## 跨平台方案对比

| 方案 | 性能 | 代码复用 | UI原生度 | 生态 | 适合场景 |
|------|------|---------|---------|------|---------|
| Flutter 4 | ⭐⭐⭐⭐⭐ | 95% | ❌ 自绘 | ⭐⭐⭐⭐ | UI复杂/跨平台 |
| React Native | ⭐⭐⭐⭐ | 85% | ✅ 原生桥接 | ⭐⭐⭐⭐⭐ | 全栈团队 |
| Kotlin Multiplatform | ⭐⭐⭐⭐⭐ | 60% | ✅ 原生UI | ⭐⭐⭐ | 共享逻辑 |
| Tauri 2 | ⭐⭐⭐⭐⭐ | 90% | Web+原生 | ⭐⭐⭐ | 轻量应用 |
| PWA | ⭐⭐⭐ | 100% | 浏览器 | ⭐⭐⭐ | 内容型应用 |
| .NET MAUI | ⭐⭐⭐⭐ | 90% | ✅ 原生 | ⭐⭐⭐ | 企业/微软生态 |
