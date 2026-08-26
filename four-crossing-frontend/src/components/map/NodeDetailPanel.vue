<template>
  <div class="node-detail-panel">
    <div class="node-header">
      <div class="node-type-badge" :class="node.type">
        {{ typeName }}
      </div>
      <div class="node-coords">
        经度: {{ node.lng }} | 纬度: {{ node.lat }}
      </div>
    </div>

    <div class="node-content">
      <h3 class="node-name">{{ node.name }}</h3>
      <p class="node-desc">{{ node.desc }}</p>

      <!-- 相关事件 -->
      <div class="section" v-if="relatedEvents.length > 0">
        <h4 class="section-title">相关事件</h4>
        <div class="event-list">
          <div 
            v-for="event in relatedEvents" 
            :key="event.id"
            class="event-item"
          >
            <span class="event-date">{{ formatDate(event.date) }}</span>
            <span class="event-name">{{ event.name }}</span>
            <span class="event-badge" :class="event.type">{{ getTypeName(event.type) }}</span>
          </div>
        </div>
      </div>

      <!-- 相关人物 -->
      <div class="section" v-if="relatedPersons.length > 0">
        <h4 class="section-title">相关人物</h4>
        <div class="person-list">
          <div 
            v-for="person in relatedPersons" 
            :key="person.id"
            class="person-item"
          >
            <span class="person-faction" :class="person.camp"></span>
            <span class="person-name">{{ person.name }}</span>
            <span class="person-position">{{ person.position }}</span>
          </div>
        </div>
      </div>

      <!-- 档案依据 -->
      <div class="section" v-if="evidences.length > 0">
        <h4 class="section-title">📜 档案依据</h4>
        <div class="evidence-list">
          <div 
            v-for="ev in evidences" 
            :key="ev.id"
            class="evidence-item"
          >
            <div class="evidence-header">
              <span class="evidence-doc">{{ ev.docId }}</span>
              <span class="grade-badge" :class="'grade-' + ev.grade">{{ ev.grade }}级</span>
            </div>
            <p class="evidence-excerpt">"{{ ev.excerpt }}"</p>
            <div class="evidence-confidence">
              <span class="confidence-label">可信度:</span>
              <div class="confidence-bar">
                <div class="confidence-fill" :style="{ width: ev.confidence * 100 + '%' }"></div>
              </div>
              <span class="confidence-value">{{ (ev.confidence * 100).toFixed(0) }}%</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  node: {
    type: Object,
    required: true
  }
})

const typeName = computed(() => {
  const names = {
    crossing: '渡口',
    battle: '战场',
    meeting: '会议',
    strategic: '战略点'
  }
  return names[props.node.type] || '未知'
})

const relatedEvents = computed(() => {
  const eventMap = {
    'zunyi': [
      { id: 'zunyi-meeting', name: '遵义会议', date: '1935-01-15', type: 'meeting' }
    ],
    'tucheng': [
      { id: 'tucheng-battle', name: '土城战役', date: '1935-01-28', type: 'battle' },
      { id: 'first-crossing', name: '一渡赤水', date: '1935-01-29', type: 'crossing' }
    ],
    'taipingdu': [
      { id: 'first-crossing', name: '一渡赤水', date: '1935-01-29', type: 'crossing' },
      { id: 'fourth-crossing', name: '四渡赤水', date: '1935-03-21', type: 'crossing' }
    ],
    'maotai': [
      { id: 'third-crossing', name: '三渡赤水', date: '1935-03-16', type: 'crossing' }
    ],
    'loushan': [
      { id: 'loushan-battle', name: '娄山关战役', date: '1935-02-25', type: 'battle' }
    ],
    'gouba': [
      { id: 'gouba-meeting', name: '苟坝会议', date: '1935-03-10', type: 'meeting' }
    ],
    'wujiang': [
      { id: 'wujiang-crossing', name: '南渡乌江', date: '1935-03-29', type: 'crossing' }
    ]
  }
  return eventMap[props.node.id] || []
})

const relatedPersons = computed(() => {
  const personMap = {
    'zunyi': [
      { id: 'maozedong', name: '毛泽东', position: '前敌司令部政治委员', camp: 'red' },
      { id: 'zhude', name: '朱德', position: '中革军委主席', camp: 'red' },
      { id: 'zhouenlai', name: '周恩来', position: '三人团成员', camp: 'red' }
    ],
    'tucheng': [
      { id: 'pengdehuai', name: '彭德怀', position: '红三军团军团长', camp: 'red' },
      { id: 'linbiao', name: '林彪', position: '红一军团军团长', camp: 'red' }
    ],
    'maotai': [
      { id: 'maozedong', name: '毛泽东', position: '前敌司令部政治委员', camp: 'red' },
      { id: 'zhuque', name: '朱德', position: '中革军委主席', camp: 'red' }
    ]
  }
  return personMap[props.node.id] || []
})

const evidences = computed(() => {
  const evidenceMap = {
    'zunyi': [
      { id: 'ev-1', docId: 'A-001', grade: 'A', excerpt: '遵义会议确立了毛泽东的领导地位...', confidence: 1.0 }
    ],
    'tucheng': [
      { id: 'ev-2', docId: '军委-1935-0128-001', grade: 'A', excerpt: '我野战军决于土城、赤水方向转移...', confidence: 0.98 }
    ],
    'taipingdu': [
      { id: 'ev-3', docId: 'A-001', grade: 'A', excerpt: '限二十一日夜由太平渡渡河...', confidence: 1.0 }
    ],
    'maotai': [
      { id: 'ev-4', docId: '军委-1935-0316', grade: 'A', excerpt: '我野战军决由茅台附近渡河...', confidence: 0.98 }
    ]
  }
  return evidenceMap[props.node.id] || []
})

function formatDate(dateStr) {
  const date = new Date(dateStr)
  return `${date.getFullYear()}.${String(date.getMonth() + 1).padStart(2, '0')}.${String(date.getDate()).padStart(2, '0')}`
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
</script>

<style scoped>
.node-detail-panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.node-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: var(--space-md);
  border-bottom: 1px solid var(--border-light);
}

.node-type-badge {
  padding: var(--space-xs) var(--space-sm);
  border-radius: var(--radius-md);
  font-size: var(--text-xs);
  font-weight: 600;
  color: white;
}

.node-type-badge.crossing { background: var(--secondary); }
.node-type-badge.battle { background: var(--primary); }
.node-type-badge.meeting { background: var(--accent-gold); color: var(--ink); }
.node-type-badge.strategic { background: var(--primary-dark); }

.node-coords {
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.node-name {
  font-family: var(--font-serif);
  font-size: var(--text-2xl);
  color: var(--primary);
  margin: 0 0 var(--space-sm) 0;
}

.node-desc {
  font-size: var(--text-base);
  color: var(--text-secondary);
  line-height: var(--leading-relaxed);
  margin: 0;
}

.section {
  margin-top: var(--space-lg);
}

.section-title {
  font-family: var(--font-serif);
  font-size: var(--text-base);
  color: var(--text-primary);
  margin: 0 0 var(--space-sm) 0;
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--border-light);
}

.event-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.event-item {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-sm);
  background: var(--bg-secondary);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
}

.event-date {
  color: var(--text-secondary);
  font-family: var(--font-serif);
  min-width: 80px;
}

.event-name {
  flex: 1;
  font-weight: 500;
}

.event-badge {
  padding: 2px 6px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  color: white;
}

.event-badge.crossing { background: var(--secondary); }
.event-badge.battle { background: var(--primary); }
.event-badge.meeting { background: var(--accent-gold); color: var(--ink); }

.person-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.person-item {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-sm);
  background: var(--bg-secondary);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
}

.person-faction {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.person-faction.red { background: var(--primary); }
.person-faction.blue { background: var(--secondary); }

.person-name {
  font-weight: 500;
  min-width: 80px;
}

.person-position {
  color: var(--text-secondary);
  font-size: var(--text-xs);
}

.evidence-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.evidence-item {
  padding: var(--space-md);
  background: var(--paper-light);
  border-radius: var(--radius-md);
  border-left: 3px solid var(--primary);
}

.evidence-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-sm);
}

.evidence-doc {
  font-family: var(--font-serif);
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

.grade-badge {
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
}

.grade-badge.grade-A { background: var(--grade-a-bg); color: var(--grade-a); }
.grade-badge.grade-B { background: var(--grade-b-bg); color: var(--grade-b); }
.grade-badge.grade-C { background: var(--grade-c-bg); color: var(--grade-c); }
.grade-badge.grade-D { background: var(--grade-d-bg); color: var(--grade-d); }
.grade-badge.grade-E { background: var(--grade-e-bg); color: var(--grade-e); }

.evidence-excerpt {
  font-family: var(--font-document);
  font-size: var(--text-sm);
  color: var(--ink);
  margin: 0 0 var(--space-sm) 0;
  line-height: var(--leading-relaxed);
}

.evidence-confidence {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-xs);
}

.confidence-label {
  color: var(--text-secondary);
}

.confidence-bar {
  flex: 1;
  height: 6px;
  background: var(--bg-tertiary);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.confidence-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--success), var(--accent-gold));
  border-radius: var(--radius-full);
}

.confidence-value {
  color: var(--success);
  font-weight: 600;
  min-width: 35px;
  text-align: right;
}
</style>
