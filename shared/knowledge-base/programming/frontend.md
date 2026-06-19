# 🌐 编程 - 前端领域 (Frontend)

> 最后更新: 2026-06-19

---

## 📊 前端技术栈全景 (2026)

```
                    ┌─────────────────────────────┐
                    │        前端全栈能力           │
                    ├─────────────────────────────┤
    ┌───────────────┼── 基础核心 ──┬──────────────┐
    │               │              │              │
基础三件套        框架生态       工具链         工程化
 HTML5            React 20       Vite 7         ESLint
 CSS3             Vue 4          Turbopack      Prettier
 JS/TS            Svelte 5       Webpack 6      Vitest
                  Solid          Rspack         Playwright
                  Qwik           Biome          Storybook
    │                                            │
    └───────────── 跨领域扩展 ──────────────────┘
                      │
         ┌────────────┼────────────┬───────────┐
         │            │            │           │
       移动端        桌面端        SSR/SSG     AI集成
      React Native  Tauri       Next.js      V0/Bolt
      Flutter       Electron    Remix        Cursor
      PWA           Wails       Astro        Copilot
```

---

## 🧱 HTML5 核心

### 语义化标签体系

```html
<!-- 文档大纲 -->
<header>   — 页眉/导航
<nav>      — 导航区域
<main>     — 主内容（页面上唯一）
  <article> — 独立内容块（博客/新闻）
  <section> — 主题分区
    <h1~h6> — 标题层级
  <aside>   — 侧边栏/补充内容
<footer>   — 页脚
```

### 现代 HTML 特性

```
- <dialog>: 原生弹窗，自带焦点管理 + ::backdrop
- <details>/<summary>: 原生折叠面板
- <template>/<slot>: Web Components 模板
- <picture>/<source>: 响应式图片 + WebP/AVIF 自适应
- <canvas>: 2D/WebGPU 渲染
- <progress>/<meter>: 原生进度条
- inert 属性: 禁用交互（Skeleton/Modal 场景）
- popover API: 原生弹出层（无需JS）
- View Transitions API: 页面动画过渡
- CSS Container Queries: 容器查询（组件级响应式）
```

---

## 🎨 CSS 核心体系

### 布局方案选择

| 方案 | 适合场景 | 兼容性 |
|------|---------|--------|
| Flexbox | 一维布局（行/列）、导航、居中 | ✅ 全兼容 |
| Grid | 二维布局、仪表盘、卡片网格 | ✅ 全兼容 |
| Flow + Float | 文本环绕、传统布局 | ✅ 全兼容 |
| Multi-column | 报纸排版、瀑布流 | ✅ 现代浏览器 |
| Container Queries | 组件级自适应 | ⚠️ 现代浏览器 |

### CSS 关键特性 (2026)

```css
/* Container Queries */
.card-container {
  container-type: inline-size;
}
@container (min-width: 400px) {
  .card { display: grid; grid-template-columns: 1fr 2fr; }
}

/* :has() 父选择器 */
.card:has(img:hover) { transform: scale(1.02); }
.form:has(:invalid) .submit-btn { opacity: 0.5; }

/* Nesting 嵌套 */
.card {
  & .title { font-size: 1.5rem; }
  &:hover { background: #f0f0f0; }
}

/* View Transitions */
::view-transition-old(root) { animation: fade-out 0.3s; }
::view-transition-new(root) { animation: fade-in 0.3s; }

/* Scroll-driven Animations */
@keyframes fade-in { from { opacity: 0; } }
.animated {
  animation: fade-in linear;
  animation-timeline: view();
  animation-range: entry 0% entry 100%;
}
```

### CSS 方法论对比

| 方案 | 思路 | 适合规模 |
|------|------|---------|
| CSS Modules | 组件级隔离 | 中小项目 |
| Tailwind CSS | 原子化 | 中/大型 |
| CSS-in-JS | 动态样式 | 组件库 |
| BEM | 命名约定 | 传统项目 |
| Panda CSS | 类型安全 CSS | 新项目 |

---

## ⚛️ TypeScript 核心

### 类型体操要点

```typescript
// 工具类型速查
Pick<T, K>       // 选属性
Omit<T, K>       // 排除属性
Partial<T>       // 全可选
Required<T>      // 全必选
Readonly<T>      // 只读
Record<K, V>     // 键值对象
Exclude<T, U>    // 联合类型排除
Extract<T, U>    // 联合类型提取
NonNullable<T>   // 非空
ReturnType<T>    // 函数返回值
Parameters<T>    // 函数参数类型
Awaited<T>       // Promise 展开

// 条件类型 + infer
type Unwrap<T> = T extends Promise<infer U> ? U : T;
type ArrItem<T> = T extends (infer U)[] ? U : never;

// Template Literal Types
type EventName<T extends string> = `on${Capitalize<T>}`;
// EventName<"click"> → "onClick"
```

### TS 配置推荐

```json
{
  "compilerOptions": {
    "strict": true,
    "target": "ESNext",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "lib": ["ESNext", "DOM", "DOM.Iterable"],
    "jsx": "react-jsx",
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true
  }
}
```

---

## 🔥 框架深度对比

### React 20

```tsx
// Server Components (默认)
async function Post({ id }: { id: string }) {
  const post = await db.post.findUnique({ where: { id } });
  return <article>{post.title}</article>; // 零JS输出
}

// Server Actions
function Form() {
  async function submit(formData: FormData) {
    'use server';
    await db.post.create({ data: { title: formData.get('title') } });
    revalidatePath('/posts');
  }
  return <form action={submit}>...</form>;
}

// Streaming SSR
function Page() {
  return (
    <Suspense fallback={<Skeleton />}>
      <SlowComponent />
    </Suspense>
  );
}

// 状态管理: zustand / jotai / valtio
// 数据获取: TanStack Query / SWR
// 表单: react-hook-form + zod
// 样式: tailwind / css modules
```

### Vue 4

```vue
<!-- Composition API + Vapor Mode -->
<script setup lang="ts">
import { ref, computed } from 'vue'
const count = ref(0)
const double = computed(() => count.value * 2)

// Vapor Mode 无虚拟 DOM，直接更新
defineRender(() => h('div', count.value))
</script>

<template>
  <button @click="count++">{{ count }} x2 = {{ double }}</button>
</template>
```

### Svelte 5 (Runes)

```svelte
<script>
let { name } = $props();
let count = $state(0);
let doubled = $derived(count * 2);
$effect(() => { console.log('count changed:', count); });
</script>

<button onclick={() => count++}>
  Hello {name}, clicked {count}x (doubled: {doubled})
</button>
```

### 选型建议

| 场景 | 推荐 | 原因 |
|------|------|------|
| 全栈 + SEO | Next.js (React) | SSR/SSG/ISR 最成熟 |
| 企业后台 | React + Ant Pro | 生态最大、组件丰富 |
| 快速MVP | SvelteKit | 零样板代码、打包最小 |
| 国内中后台 | Vue + Element Plus | 中文社区最强 |
| 交互密集型 | Solid | 最细粒度更新、性能最好 |
| 边缘计算 | Qwik + Partytown | 可恢复性、零JS交互 |

---

## 🛠️ 工程化配置

### Vite 7 最佳实践

```ts
// vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react-swc' // 用 SWC 替代 Babel，快10x
import tailwind from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwind()],
  build: {
    target: 'esnext',
    minify: 'esbuild',
    cssMinify: 'lightningcss',
    rollupOptions: { output: { manualChunks: { vendor: ['react', 'react-dom'] } } }
  },
  server: { port: 3000, allowedHosts: true }
})
```

### 包管理器选择

| 工具 | 速度 | 磁盘 | lock机制 | 推荐 |
|------|------|------|---------|------|
| pnpm 10 | ⭐⭐⭐⭐⭐ | ⭐ 最小 | ⭐⭐⭐⭐⭐ | ✅ 默认首选 |
| bun 2 | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | 新项目 |
| yarn 4 | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | 兼容场景 |
| npm 11 | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | 默认 |

---

## 📱 前端性能指标

| 指标 | 优秀 | 及格 | 差 |
|------|------|------|----|
| LCP (最大内容渲染) | <1.5s | <2.5s | >2.5s |
| FID/INP (交互延迟) | <100ms | <200ms | >200ms |
| CLS (布局偏移) | <0.1 | <0.25 | >0.25 |
| TTFB (首字节) | <200ms | <500ms | >500ms |
| FCP (首屏渲染) | <1s | <1.8s | >1.8s |
| 总JS大小 | <200KB | <500KB | >500KB |
| 首次交互 | <2s | <3.5s | >3.5s |

### 优化清单

```
□ 代码分割 (dynamic import)
□ 图片优化 (WebP/AVIF + srcset)
□ 字体优化 (subset + swap + preload)
□ 关键CSS内联
□ 懒加载 (Intersection Observer)
□ 预加载关键资源 (<link rel="preload">)
□ 预连接第三方 (<link rel="preconnect">)
□ 资源预取 (rel="prefetch" / rel="preload")
□ Service Worker 缓存策略
□ CDN + 边缘缓存
□ 消除渲染阻塞资源
□ Bundle 分析 + Tree Shaking
```
