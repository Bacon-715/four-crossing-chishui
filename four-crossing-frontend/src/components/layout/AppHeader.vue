<template>
  <header class="app-header">
    <div class="header-left">
      <button class="sidebar-toggle" @click="toggleSidebar" aria-label="切换侧边栏">
        <span class="toggle-icon">☰</span>
      </button>
      <router-link to="/" class="logo-link">
        <div class="logo">
          <span class="logo-icon">🎗️</span>
          <div class="logo-text">
            <span class="logo-title">四渡赤水</span>
            <span class="logo-subtitle">档案证据约束型知识图谱</span>
          </div>
        </div>
      </router-link>
    </div>

    <nav class="header-nav">
      <router-link to="/" class="nav-link" :class="{ active: $route.path === '/' }">
        <span class="nav-icon">🏠</span>
        <span class="nav-text">首页</span>
      </router-link>
      <router-link to="/graph" class="nav-link" :class="{ active: $route.path === '/graph' }">
        <span class="nav-icon">🔗</span>
        <span class="nav-text">知识图谱</span>
      </router-link>
      <router-link to="/simulation" class="nav-link" :class="{ active: $route.path === '/simulation' }">
        <span class="nav-icon">🔮</span>
        <span class="nav-text">决策推演</span>
      </router-link>
      <router-link to="/archive" class="nav-link" :class="{ active: $route.path === '/archive' }">
        <span class="nav-icon">📜</span>
        <span class="nav-text">档案库</span>
      </router-link>
    </nav>

    <div class="header-right">
      <button class="header-btn" @click="toggleTheme" :title="isDark ? '切换亮色主题' : '切换暗色主题'">
        <span class="theme-icon">{{ isDark ? '☀️' : '🌙' }}</span>
      </button>
      <router-link to="/about" class="header-btn" title="关于">
        <span>ℹ️</span>
      </router-link>
    </div>
  </header>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const emit = defineEmits(['toggle-sidebar'])

const isDark = ref(false)

function toggleSidebar() {
  emit('toggle-sidebar')
}

function toggleTheme() {
  isDark.value = !isDark.value
  document.documentElement.setAttribute('data-theme', isDark.value ? 'dark' : 'light')
  localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
}

onMounted(() => {
  const savedTheme = localStorage.getItem('theme')
  if (savedTheme === 'dark') {
    isDark.value = true
    document.documentElement.setAttribute('data-theme', 'dark')
  }
})
</script>

<style scoped>
.app-header {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--header-height);
  background: linear-gradient(135deg, var(--primary-dark) 0%, var(--primary) 100%);
  box-shadow: var(--shadow-lg);
  z-index: var(--z-fixed);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--space-lg);
  border-bottom: 2px solid var(--accent-gold);
}

.header-left {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.sidebar-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: rgba(255, 255, 255, 0.1);
  border: none;
  border-radius: var(--radius-md);
  color: var(--text-inverse);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.sidebar-toggle:hover {
  background: rgba(255, 255, 255, 0.2);
}

.toggle-icon {
  font-size: 20px;
}

.logo-link {
  text-decoration: none;
}

.logo {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.logo-icon {
  font-size: 32px;
}

.logo-text {
  display: flex;
  flex-direction: column;
}

.logo-title {
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--text-inverse);
  letter-spacing: 0.1em;
  line-height: 1.2;
}

.logo-subtitle {
  font-size: var(--text-xs);
  color: var(--accent-gold);
  letter-spacing: 0.05em;
}

.header-nav {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
}

.nav-link {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-md);
  color: rgba(255, 255, 255, 0.8);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition: all var(--transition-fast);
  font-size: var(--text-sm);
  font-weight: 500;
}

.nav-link:hover {
  background: rgba(255, 255, 255, 0.1);
  color: var(--text-inverse);
}

.nav-link.active {
  background: rgba(255, 255, 255, 0.2);
  color: var(--text-inverse);
}

.nav-icon {
  font-size: 16px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.header-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background: rgba(255, 255, 255, 0.1);
  border: none;
  border-radius: var(--radius-md);
  color: var(--text-inverse);
  cursor: pointer;
  transition: background var(--transition-fast);
  text-decoration: none;
  font-size: 18px;
}

.header-btn:hover {
  background: rgba(255, 255, 255, 0.2);
}

.theme-icon {
  font-size: 18px;
}

/* 响应式 */
@media (max-width: 768px) {
  .header-nav {
    display: none;
  }

  .logo-subtitle {
    display: none;
  }
}
</style>
