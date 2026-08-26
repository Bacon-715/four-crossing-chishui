<template>
  <aside class="app-sidebar" :class="{ collapsed: isCollapsed }">
    <div class="sidebar-content">
      <nav class="sidebar-nav">
        <div class="nav-section">
          <div class="nav-section-title">导航</div>
          <router-link to="/" class="nav-item" :class="{ active: $route.path === '/' }">
            <span class="nav-icon">🏠</span>
            <span class="nav-label">首页</span>
          </router-link>
          <router-link to="/graph" class="nav-item" :class="{ active: $route.path === '/graph' }">
            <span class="nav-icon">🔗</span>
            <span class="nav-label">知识图谱</span>
          </router-link>
          <router-link to="/simulation" class="nav-item" :class="{ active: $route.path === '/simulation' }">
            <span class="nav-icon">🔮</span>
            <span class="nav-label">决策推演</span>
          </router-link>
          <router-link to="/archive" class="nav-item" :class="{ active: $route.path === '/archive' }">
            <span class="nav-icon">📜</span>
            <span class="nav-label">档案库</span>
          </router-link>
        </div>

        <div class="nav-section">
          <div class="nav-section-title">史料等级</div>
          <div class="grade-legend">
            <div class="grade-item">
              <span class="grade-dot grade-A"></span>
              <span class="grade-label">A级 原始档案</span>
            </div>
            <div class="grade-item">
              <span class="grade-dot grade-B"></span>
              <span class="grade-label">B级 官方汇编</span>
            </div>
            <div class="grade-item">
              <span class="grade-dot grade-C"></span>
              <span class="grade-label">C级 当事人日记</span>
            </div>
            <div class="grade-item">
              <span class="grade-dot grade-D"></span>
              <span class="grade-label">D级 回忆录</span>
            </div>
            <div class="grade-item">
              <span class="grade-dot grade-E"></span>
              <span class="grade-label">E级 二手研究</span>
            </div>
          </div>
        </div>

        <div class="nav-section">
          <div class="nav-section-title">快捷事件</div>
          <div class="quick-events">
            <button 
              v-for="event in quickEvents" 
              :key="event.id"
              class="quick-event-btn"
              @click="goToEvent(event)"
            >
              <span class="event-date">{{ event.date }}</span>
              <span class="event-name">{{ event.name }}</span>
            </button>
          </div>
        </div>
      </nav>
    </div>

    <button class="sidebar-toggle-btn" @click="toggleSidebar">
      <span class="toggle-icon">{{ isCollapsed ? '→' : '←' }}</span>
    </button>
  </aside>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const isCollapsed = ref(false)

const quickEvents = ref([
  { id: 'zunyi', name: '遵义会议', date: '1935.01.15' },
  { id: 'tucheng', name: '土城战役', date: '1935.01.28' },
  { id: 'first-crossing', name: '一渡赤水', date: '1935.01.29' },
  { id: 'second-crossing', name: '二渡赤水', date: '1935.02.18' },
  { id: 'third-crossing', name: '三渡赤水', date: '1935.03.16' },
  { id: 'fourth-crossing', name: '四渡赤水', date: '1935.03.22' }
])

const emit = defineEmits(['collapse-change'])

function toggleSidebar() {
  isCollapsed.value = !isCollapsed.value
  emit('collapse-change', isCollapsed.value)
}

function goToEvent(event) {
  router.push({ path: '/', query: { event: event.id } })
}
</script>

<style scoped>
.app-sidebar {
  position: fixed;
  top: var(--header-height);
  left: 0;
  bottom: 0;
  width: var(--sidebar-width);
  background: var(--bg-card);
  border-right: 1px solid var(--border-light);
  z-index: var(--z-sticky);
  display: flex;
  flex-direction: column;
  transition: width var(--transition-normal), transform var(--transition-normal);
  overflow: hidden;
}

.app-sidebar.collapsed {
  width: var(--sidebar-collapsed);
}

.sidebar-content {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-md);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
}

.nav-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.nav-section-title {
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding: 0 var(--space-sm);
  margin-bottom: var(--space-xs);
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  color: var(--text-primary);
  text-decoration: none;
  border-radius: var(--radius-md);
  transition: all var(--transition-fast);
  font-size: var(--text-sm);
}

.nav-item:hover {
  background: var(--bg-secondary);
}

.nav-item.active {
  background: var(--primary);
  color: var(--text-inverse);
}

.nav-icon {
  font-size: 18px;
  flex-shrink: 0;
}

.nav-label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.collapsed .nav-label {
  display: none;
}

.grade-legend {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  padding: var(--space-sm);
  background: var(--bg-secondary);
  border-radius: var(--radius-md);
}

.grade-item {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-xs);
}

.grade-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  flex-shrink: 0;
}

.grade-dot.grade-A { background: var(--grade-a); }
.grade-dot.grade-B { background: var(--grade-b); }
.grade-dot.grade-C { background: var(--grade-c); }
.grade-dot.grade-D { background: var(--grade-d); }
.grade-dot.grade-E { background: var(--grade-e); }

.grade-label {
  color: var(--text-secondary);
  white-space: nowrap;
}

.collapsed .grade-legend {
  display: none;
}

.quick-events {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
}

.quick-event-btn {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  padding: var(--space-sm);
  background: var(--bg-secondary);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
  text-align: left;
}

.quick-event-btn:hover {
  background: var(--primary);
  color: var(--text-inverse);
  border-color: var(--primary);
}

.quick-event-btn:hover .event-date {
  color: var(--accent-gold);
}

.event-date {
  font-size: var(--text-xs);
  color: var(--text-secondary);
  font-family: var(--font-serif);
}

.event-name {
  font-size: var(--text-sm);
  font-weight: 500;
}

.collapsed .quick-events {
  display: none;
}

.sidebar-toggle-btn {
  position: absolute;
  right: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  background: var(--bg-card);
  border: 1px solid var(--border-light);
  border-radius: 0 var(--radius-md) var(--radius-md) 0;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
}

.sidebar-toggle-btn:hover {
  background: var(--primary);
  color: var(--text-inverse);
  border-color: var(--primary);
}

.toggle-icon {
  font-size: 12px;
}

@media (max-width: 768px) {
  .app-sidebar {
    position: fixed;
    top: var(--header-height);
    left: 0;
    bottom: 0;
    z-index: 1000;
    transform: translateX(-100%);
    transition: transform var(--transition-normal);
  }

  .app-sidebar.mobile-open {
    transform: translateX(0);
    box-shadow: var(--shadow-xl);
  }

  .app-sidebar.collapsed {
    transform: translateX(-100%);
  }
}
</style>
