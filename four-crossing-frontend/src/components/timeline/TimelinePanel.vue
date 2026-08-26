<template>
  <div class="timeline-panel">
    <div class="timeline-track">
      <div class="timeline-line"></div>
      <div 
        v-for="(event, index) in events" 
        :key="event.id"
        class="timeline-node"
        :class="{ 
          active: index === currentIndex,
          clickable: true
        }"
        @click="selectEvent(index)"
      >
        <div class="node-dot" :class="event.type">
          <span class="dot-icon">{{ getNodeIcon(event.type) }}</span>
        </div>
        <div class="node-content">
          <div class="node-date">{{ formatDate(event.date) }}</div>
          <div class="node-name">{{ event.name }}</div>
          <div class="node-location" v-if="event.location">{{ event.location }}</div>
        </div>
      </div>
    </div>

    <!-- 事件详情预览 -->
    <div class="event-preview" v-if="currentEvent">
      <div class="preview-badge" :class="currentEvent.type">
        {{ getTypeName(currentEvent.type) }}
      </div>
      <h4 class="preview-title">{{ currentEvent.name }}</h4>
      <p class="preview-desc">{{ getEventDesc(currentEvent) }}</p>
      <button class="preview-btn" @click="viewDetails">
        查看详情 →
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  events: {
    type: Array,
    required: true
  },
  currentIndex: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['event-select', 'view-details'])

const currentEvent = computed(() => {
  return props.events[props.currentIndex] || null
})

function selectEvent(index) {
  emit('event-select', index)
}

function formatDate(dateStr) {
  const date = new Date(dateStr)
  return `${date.getFullYear()}.${String(date.getMonth() + 1).padStart(2, '0')}.${String(date.getDate()).padStart(2, '0')}`
}

function getNodeIcon(type) {
  const icons = {
    crossing: '🚣',
    battle: '⚔️',
    meeting: '📍',
    strategic: '⭐'
  }
  return icons[type] || '📌'
}

function getTypeName(type) {
  const names = {
    crossing: '渡河',
    battle: '战斗',
    meeting: '会议',
    strategic: '战略'
  }
  return names[type] || '事件'
}

function getEventDesc(event) {
  const descs = {
    'zunyi': '遵义会议确立了毛泽东的领导地位，是党的历史上一个生死攸关的转折点。',
    'tucheng': '土城战役是毛泽东重新指挥红军后的第一场恶战，敌军调动了川军郭勋祺部参战。',
    'first': '一渡赤水：红军从土城元厚渡口西渡赤水，进入川南，计划北渡长江。',
    'second': '二渡赤水：红军从太平渡、二郎滩东渡，重入黔北，取得娄山关大捷，再占遵义。',
    'loushan': '娄山关战役：红军在娄山关与黔军激战，取得长征以来第一个重大胜利。',
    'zunyi2': '再占遵义：红军在遵义城下击败吴奇伟纵队，歼灭敌军两个师。',
    'third': '三渡赤水：红军从茅台渡口西渡，摆出北渡长江的姿态，迷惑敌军。',
    'fourth': '四渡赤水：红军从太平渡东渡，秘密迅速，跳出敌军包围圈。',
    'wujiang': '南渡乌江：红军突破乌江天险，跳出国民党军的包围圈。'
  }
  return descs[event.id] || event.location || '查看详情'
}

function viewDetails() {
  emit('view-details', currentEvent.value)
}
</script>

<style scoped>
.timeline-panel {
  padding: var(--space-lg) 0;
}

.timeline-track {
  position: relative;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 0 var(--space-md);
}

.timeline-line {
  position: absolute;
  top: 20px;
  left: 40px;
  right: 40px;
  height: 3px;
  background: linear-gradient(90deg, var(--primary) 0%, var(--accent-gold) 50%, var(--primary) 100%);
  border-radius: var(--radius-full);
  z-index: 0;
}

.timeline-node {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-sm);
  z-index: 1;
  cursor: pointer;
  opacity: 0.6;
  transition: all var(--transition-normal);
  min-width: 100px;
}

.timeline-node:hover {
  opacity: 0.8;
  transform: translateY(-2px);
}

.timeline-node.active {
  opacity: 1;
}

.timeline-node.active .node-dot {
  transform: scale(1.3);
  box-shadow: 0 0 0 6px var(--primary-glow);
}

.node-dot {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-card);
  border: 3px solid var(--border-medium);
  box-shadow: var(--shadow-md);
  transition: all var(--transition-normal);
}

.node-dot.crossing {
  border-color: var(--secondary);
  background: linear-gradient(135deg, var(--secondary-light), var(--secondary));
}

.node-dot.battle {
  border-color: var(--primary);
  background: linear-gradient(135deg, var(--primary-light), var(--primary));
}

.node-dot.meeting {
  border-color: var(--accent-gold);
  background: linear-gradient(135deg, var(--accent-gold-light), var(--accent-gold));
}

.node-dot.strategic {
  border-color: var(--primary-dark);
  background: linear-gradient(135deg, var(--primary), var(--primary-dark));
}

.dot-icon {
  font-size: 18px;
}

.timeline-node.active .dot-icon {
  filter: brightness(1.2);
}

.node-content {
  text-align: center;
  padding: var(--space-sm);
  background: var(--bg-card);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  min-width: 90px;
}

.node-date {
  font-family: var(--font-serif);
  font-size: var(--text-xs);
  color: var(--text-secondary);
  margin-bottom: 2px;
}

.node-name {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
}

.node-location {
  font-size: var(--text-xs);
  color: var(--text-secondary);
  margin-top: 2px;
}

.timeline-node.active .node-content {
  background: var(--primary);
  box-shadow: var(--shadow-md);
}

.timeline-node.active .node-date,
.timeline-node.active .node-location {
  color: rgba(255, 255, 255, 0.8);
}

.timeline-node.active .node-name {
  color: var(--text-inverse);
}

/* 事件详情预览 */
.event-preview {
  margin-top: var(--space-xl);
  padding: var(--space-lg);
  background: var(--bg-secondary);
  border-radius: var(--radius-lg);
  border-left: 4px solid var(--primary);
}

.preview-badge {
  display: inline-block;
  padding: var(--space-xs) var(--space-sm);
  border-radius: var(--radius-md);
  font-size: var(--text-xs);
  font-weight: 600;
  color: white;
  margin-bottom: var(--space-sm);
}

.preview-badge.crossing { background: var(--secondary); }
.preview-badge.battle { background: var(--primary); }
.preview-badge.meeting { background: var(--accent-gold); color: var(--ink); }
.preview-badge.strategic { background: var(--primary-dark); }

.preview-title {
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  color: var(--text-primary);
  margin: 0 0 var(--space-sm) 0;
}

.preview-desc {
  font-size: var(--text-sm);
  color: var(--text-secondary);
  line-height: var(--leading-relaxed);
  margin: 0 0 var(--space-md) 0;
}

.preview-btn {
  padding: var(--space-sm) var(--space-md);
  background: var(--primary);
  color: var(--text-inverse);
  border: none;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.preview-btn:hover {
  background: var(--primary-dark);
}

/* 响应式 */
@media (max-width: 768px) {
  .timeline-track {
    flex-wrap: wrap;
    gap: var(--space-md);
    justify-content: center;
  }

  .timeline-line {
    display: none;
  }

  .timeline-node {
    min-width: 80px;
  }
}
</style>
