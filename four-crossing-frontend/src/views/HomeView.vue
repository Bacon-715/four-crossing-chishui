<template>
  <div class="home-view">
    <!-- 页面标题区 -->
    <section class="page-header">
      <div class="header-content">
        <h1 class="page-title">
          <span class="title-icon">🎗️</span>
          四渡赤水 · 时序知识图谱
        </h1>
        <p class="page-desc">
          基于档案证据约束的历史决策推演系统 | Agent只能总结证据，不能创造史实
        </p>
      </div>
      <div class="header-stats">
        <div class="stat-item">
          <span class="stat-value">{{ stats.events }}</span>
          <span class="stat-label">历史事件</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ stats.persons }}</span>
          <span class="stat-label">历史人物</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ stats.documents }}</span>
          <span class="stat-label">档案文献</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ stats.relations }}</span>
          <span class="stat-label">知识关系</span>
        </div>
      </div>
    </section>

    <!-- 主内容区 -->
    <section class="main-content">
      <!-- 左侧：地图区域 -->
      <div class="map-section">
        <div class="section-card">
          <div class="card-header">
            <h3 class="card-title">
              <span class="title-icon">🗺️</span>
              战役地图
            </h3>
            <div class="map-controls">
              <button 
                class="control-btn" 
                :class="{ active: showRoutes.red }"
                @click="toggleRoute('red')"
              >
                <span class="route-dot red"></span>
                红军路线
              </button>
              <button 
                class="control-btn"
                :class="{ active: showRoutes.blue }"
                @click="toggleRoute('blue')"
              >
                <span class="route-dot blue"></span>
                国军路线
              </button>
            </div>
          </div>
          <div class="card-body map-card-body">
            <BattleMap 
              :selected-node="selectedNode"
              :current-index="currentIndex"
              :show-red-route="showRoutes.red"
              :show-blue-route="showRoutes.blue"
              @node-click="onNodeClick"
            />
          </div>
        </div>

        <!-- 时间轴 -->
        <div class="section-card timeline-card">
          <div class="card-header">
            <h3 class="card-title">
              <span class="title-icon">📅</span>
              历史时间轴
            </h3>
            <div class="timeline-controls">
              <button class="control-btn" @click="prevEvent" :disabled="currentIndex <= 0">
                ◀ 上一事件
              </button>
              <span class="timeline-indicator">{{ currentIndex + 1 }} / {{ timelineEvents.length }}</span>
              <button class="control-btn" @click="nextEvent" :disabled="currentIndex >= timelineEvents.length - 1">
                下一事件 ▶
              </button>
            </div>
          </div>
          <div class="card-body">
            <TimelinePanel 
              :events="timelineEvents"
              :current-index="currentIndex"
              @event-select="onTimelineSelect"
              @view-details="onTimelineDetails"
            />
          </div>
        </div>
      </div>

      <!-- 右侧：问答区域 -->
      <div class="chat-section">
        <div class="section-card chat-card">
          <div class="card-header">
            <h3 class="card-title">
              <span class="title-icon">💬</span>
              历史问答
            </h3>
            <button class="clear-btn" @click="clearChat" v-if="chatStore.hasMessages">
              清空对话
            </button>
          </div>
          <div class="card-body chat-body">
            <ChatPanel />
          </div>
        </div>

        <!-- 节点详情 -->
        <div class="section-card node-detail-card" v-if="selectedNode">
          <div class="card-header">
            <h3 class="card-title">
              <span class="title-icon">📍</span>
              {{ selectedNode.name }}
            </h3>
            <button class="close-btn" @click="closeNodeDetail">×</button>
          </div>
          <div class="card-body">
            <NodeDetailPanel :node="selectedNode" />
          </div>
        </div>
      </div>
    </section>

    <!-- 底部：快捷入口 -->
    <section class="quick-links">
      <router-link to="/graph" class="quick-link">
        <span class="link-icon">🔗</span>
        <span class="link-text">知识图谱</span>
        <span class="link-desc">探索实体关系网络</span>
      </router-link>
      <router-link to="/simulation" class="quick-link">
        <span class="link-icon">🔮</span>
        <span class="link-text">决策推演</span>
        <span class="link-desc">假设性分支推演</span>
      </router-link>
      <router-link to="/archive" class="quick-link">
        <span class="link-icon">📜</span>
        <span class="link-text">档案库</span>
        <span class="link-desc">查阅原始档案</span>
      </router-link>
    </section>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import BattleMap from '@/components/map/BattleMap.vue'
import TimelinePanel from '@/components/timeline/TimelinePanel.vue'
import ChatPanel from '@/components/chat/ChatPanel.vue'
import NodeDetailPanel from '@/components/map/NodeDetailPanel.vue'
import { useChatStore } from '@/stores/chatStore'
import { useMapStore } from '@/stores/mapStore'
import { knowledgeApi } from '@/api'

const route = useRoute()
const chatStore = useChatStore()
const mapStore = useMapStore()

const stats = reactive({
  events: 0,
  persons: 0,
  documents: 0,
  relations: 0
})

onMounted(async () => {
  try {
    const data = await knowledgeApi.getStatistics()
    const byType = data.by_type || {}
    stats.events = (byType.EVENT || 0) + (byType.BATTLE || 0)
    stats.persons = byType.PERSON || 0
    stats.documents = byType.DOCUMENT || 0
    stats.relations = data.total_relations || 0
  } catch (e) {
    // 回退到默认值
    stats.events = 24
    stats.persons = 48
    stats.documents = 156
    stats.relations = 892
  }
})

const timelineEvents = ref([
  { id: 'zunyi', mapNodeId: 'zunyi', name: '遵义会议', date: '1935-01-15', type: 'meeting', location: '遵义' },
  { id: 'tucheng', mapNodeId: 'tucheng', name: '土城战役', date: '1935-01-28', type: 'battle', location: '土城' },
  { id: 'first', mapNodeId: 'yuanhou', name: '一渡赤水', date: '1935-01-29', type: 'crossing', location: '土城-扎西' },
  { id: 'second', mapNodeId: 'taipingdu', name: '二渡赤水', date: '1935-02-18', type: 'crossing', location: '太平渡-遵义' },
  { id: 'loushan', mapNodeId: 'loushan', name: '娄山关战役', date: '1935-02-25', type: 'battle', location: '娄山关' },
  { id: 'zunyi2', mapNodeId: 'zunyi', name: '再占遵义', date: '1935-02-28', type: 'battle', location: '遵义' },
  { id: 'third', mapNodeId: 'maotai', name: '三渡赤水', date: '1935-03-16', type: 'crossing', location: '茅台' },
  { id: 'fourth', mapNodeId: 'taipingdu', name: '四渡赤水', date: '1935-03-21', type: 'crossing', location: '太平渡' },
  { id: 'wujiang', mapNodeId: 'wujiang', name: '南渡乌江', date: '1935-03-29', type: 'crossing', location: '乌江' }
])

const currentIndex = ref(0)
const selectedNode = ref(null)

const showRoutes = reactive({
  red: true,
  blue: false
})

function toggleRoute(type) {
  showRoutes[type] = !showRoutes[type]
}

function onNodeClick(node) {
  selectedNode.value = node
}

function closeNodeDetail() {
  selectedNode.value = null
}

function onTimelineSelect(index) {
  currentIndex.value = index
  const event = timelineEvents.value[index]
  if (event) {
    mapStore.selectNode(event)
    selectedNode.value = { ...event, id: event.mapNodeId || event.id }
  }
}

function onTimelineDetails(event) {
  if (event) selectedNode.value = { ...event, id: event.mapNodeId || event.id }
}

function prevEvent() {
  if (currentIndex.value > 0) {
    currentIndex.value--
    onTimelineSelect(currentIndex.value)
  }
}

function nextEvent() {
  if (currentIndex.value < timelineEvents.value.length - 1) {
    currentIndex.value++
    onTimelineSelect(currentIndex.value)
  }
}

function clearChat() {
  chatStore.clearMessages()
}

onMounted(() => {
  const eventId = route.query.event
  if (eventId) {
    const index = timelineEvents.value.findIndex(e => e.id === eventId)
    if (index !== -1) {
      onTimelineSelect(index)
    }
  }
})
</script>

<style scoped>
.home-view {
  padding: var(--space-lg);
  max-width: 1600px;
  margin: 0 auto;
}

/* 页面标题区 */
.page-header {
  background: linear-gradient(135deg, var(--primary-dark) 0%, var(--primary) 100%);
  border-radius: var(--radius-lg);
  padding: var(--space-xl);
  margin-bottom: var(--space-lg);
  color: var(--text-inverse);
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-lg);
}

.header-content {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.page-title {
  font-family: var(--font-serif);
  font-size: var(--text-3xl);
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin: 0;
}

.title-icon {
  font-size: 36px;
}

.page-desc {
  font-size: var(--text-base);
  color: rgba(255, 255, 255, 0.8);
  margin: 0;
}

.header-stats {
  display: flex;
  gap: var(--space-xl);
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-xs);
}

.stat-value {
  font-family: var(--font-serif);
  font-size: var(--text-3xl);
  font-weight: 700;
  color: var(--accent-gold);
}

.stat-label {
  font-size: var(--text-sm);
  color: rgba(255, 255, 255, 0.7);
}

/* 主内容区 */
.main-content {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: var(--space-lg);
  margin-bottom: var(--space-lg);
}

.section-card {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border-light);
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-md) var(--space-lg);
  background: var(--bg-secondary);
  border-bottom: 1px solid var(--border-light);
}

.card-title {
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  font-weight: 600;
  margin: 0;
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.card-body {
  padding: var(--space-md);
}

.map-card-body {
  padding: 0 !important;
  height: 450px;
  overflow: hidden;
}

/* 地图区域 */
.map-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
}

.map-controls,
.timeline-controls {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.control-btn {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-xs) var(--space-sm);
  background: var(--bg-card);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.control-btn:hover {
  background: var(--bg-tertiary);
}

.control-btn.active {
  background: var(--primary);
  color: var(--text-inverse);
  border-color: var(--primary);
}

.route-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.route-dot.red {
  background: var(--map-route-red);
}

.route-dot.blue {
  background: var(--map-route-blue);
}

.timeline-card .card-body {
  padding: var(--space-md) var(--space-lg);
}

.timeline-indicator {
  font-size: var(--text-sm);
  color: var(--text-secondary);
  min-width: 60px;
  text-align: center;
}

/* 问答区域 */
.chat-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
}

.chat-card {
  flex: 1;
}

.chat-body {
  padding: 0;
  min-height: 400px;
}

.clear-btn {
  padding: var(--space-xs) var(--space-sm);
  background: transparent;
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: var(--text-xs);
  color: var(--text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.clear-btn:hover {
  background: var(--danger);
  color: var(--text-inverse);
  border-color: var(--danger);
}

.close-btn {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  font-size: 20px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.close-btn:hover {
  background: var(--danger);
  color: var(--text-inverse);
}

/* 快捷入口 */
.quick-links {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-lg);
}

.quick-link {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-xl);
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border-light);
  text-decoration: none;
  color: var(--text-primary);
  transition: all var(--transition-normal);
}

.quick-link:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
  border-color: var(--primary);
}

.link-icon {
  font-size: 36px;
}

.link-text {
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  font-weight: 600;
}

.link-desc {
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

/* 响应式 */
@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: 1fr;
  }

  .header-stats {
    width: 100%;
    justify-content: space-around;
  }
}

@media (max-width: 768px) {
  .home-view {
    padding: var(--space-md);
  }

  .page-title {
    font-size: var(--text-2xl);
  }

  .quick-links {
    grid-template-columns: 1fr;
  }
}
</style>
