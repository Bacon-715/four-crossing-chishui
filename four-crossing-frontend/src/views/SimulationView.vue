<template>
  <div class="simulation-view">
    <section class="page-header">
      <div class="header-content">
        <h1 class="page-title">
          <span class="title-icon">🔮</span>
          决策推演
        </h1>
        <p class="page-desc">
          基于档案证据的历史分支推演 | 自定义假设场景，分析决策可能性
        </p>
      </div>
    </section>

    <div class="simulation-container">
      <!-- 左侧：时间节点选择 -->
      <div class="time-selector">
        <h3 class="section-title">选择推演时间点</h3>
        <div class="time-nodes">
          <div 
            v-for="node in timeNodes" 
            :key="node.id"
            class="time-node-card"
            :class="{ active: selectedTimeNode?.id === node.id }"
            @click="selectTimeNode(node)"
          >
            <div class="node-date">{{ node.date }}</div>
            <div class="node-event">{{ node.event }}</div>
            <div class="node-type-badge" :class="node.type">{{ node.typeName }}</div>
          </div>
        </div>

        <!-- 提示说明 -->
        <div class="hint-box">
          <h4>💡 使用说明</h4>
          <ul>
            <li>选择时间节点查看历史事实</li>
            <li>输入假设条件进行推演</li>
            <li>推演结果仅供参考研究</li>
          </ul>
        </div>
      </div>

      <!-- 中间：推演主区域 -->
      <div class="simulation-main">
        <!-- 历史事实 -->
        <div class="fact-section" v-if="selectedTimeNode">
          <div class="section-header confirmed">
            <span class="badge">✅ 已证实历史事实</span>
            <span class="grade-badge grade-A">A级档案</span>
          </div>
          <div class="fact-content">
            <div class="fact-date">{{ selectedTimeNode.date }}</div>
            <h4 class="fact-title">{{ selectedTimeNode.event }}</h4>
            <p class="fact-desc">{{ selectedTimeNode.historicalFact }}</p>
            <div class="fact-evidence">
              <span class="evidence-label">📜 档案依据:</span>
              <span class="evidence-text">{{ selectedTimeNode.source }}</span>
            </div>
          </div>
        </div>

        <!-- 自定义推演对话 -->
        <div class="simulation-chat" v-if="selectedTimeNode">
          <div class="section-header">
            <span class="badge">🔮 假设性推演</span>
          </div>
          
          <div class="chat-messages" ref="chatMessages">
            <!-- 欢迎提示 -->
            <div class="welcome-message" v-if="messages.length === 0">
              <div class="welcome-icon">💬</div>
              <p>基于当前时间点的历史背景，您可以输入假设条件进行推演分析</p>
              <div class="suggestion-list">
                <button 
                  v-for="suggestion in getSuggestions()"
                  :key="suggestion"
                  class="suggestion-btn"
                  @click="inputQuestion(suggestion)"
                >
                  {{ suggestion }}
                </button>
              </div>
            </div>

            <!-- 消息列表 -->
            <div 
              v-for="msg in messages" 
              :key="msg.id"
              class="chat-message"
              :class="msg.type"
            >
              <div class="message-avatar">
                {{ msg.type === 'question' ? '❓' : '🤖' }}
              </div>
              <div class="message-content">
                <div class="message-text">{{ msg.content }}</div>
                
                <!-- 推演回复详情 -->
                <template v-if="msg.type === 'answer' && msg.details">
                  <div class="simulation-result">
                    <div class="result-header">
                      <span class="result-label">推演分析</span>
                      <span class="confidence-badge" :class="getConfidenceClass(msg.details.confidence)">
                        {{ ((msg.details.confidence ?? 0.5) * 100).toFixed(0) }}% 可信度
                      </span>
                    </div>

                    <div class="result-body">
                      <!-- 推演结论 -->
                      <div class="conclusion-box" v-if="msg.details.outcome">
                        <div class="conclusion-label">📌 推演结论</div>
                        <div class="conclusion-text">{{ msg.details.outcome }}</div>
                      </div>

                      <!-- 详细分析（带结构化显示） -->
                      <div class="analysis-section" v-if="msg.details.analysis">
                        <div class="analysis-label">📋 详细分析</div>
                        <div class="analysis-content" v-html="formatAnalysis(msg.details.analysis)"></div>
                      </div>

                      <!-- 档案依据 -->
                      <div class="reference-box" v-if="msg.details.reference">
                        <div class="reference-label">📖 档案依据</div>
                        <div class="reference-text">{{ msg.details.reference }}</div>
                      </div>

                      <!-- 后端检索到的证据链 -->
                      <div class="evidence-chain" v-if="msg.details.evidenceChain?.length">
                        <div class="evidence-chain-label">🔎 检索证据链</div>
                        <div
                          v-for="evidence in msg.details.evidenceChain"
                          :key="`${evidence.archive_id}-${evidence.quote}`"
                          class="evidence-item"
                        >
                          <div class="evidence-item-header">
                            <span class="evidence-grade">{{ evidence.source_type }}级</span>
                            <span class="evidence-title">{{ evidence.title }}</span>
                            <span class="evidence-relevance">
                              相关度 {{ (evidence.relevance * 100).toFixed(0) }}%
                            </span>
                          </div>
                          <div class="evidence-quote">{{ evidence.quote }}</div>
                        </div>
                      </div>

                      <div class="kg-facts" v-if="msg.details.knowledgeGraph?.length">
                        <div class="kg-facts-label">🕸️ 知识图谱关系</div>
                        <div
                          v-for="fact in msg.details.knowledgeGraph"
                          :key="`${fact.subject}-${fact.predicate}-${fact.object}`"
                          class="kg-fact"
                        >
                          <span>{{ fact.subject }}</span>
                          <strong>{{ fact.predicate }}</strong>
                          <span>{{ fact.object }}</span>
                          <small>{{ fact.evidence_level }}级 / {{ (fact.confidence * 100).toFixed(0) }}%</small>
                        </div>
                      </div>

                      <div class="warning-box" v-if="msg.details.warnings?.length">
                        <div v-for="warning in msg.details.warnings" :key="warning">⚠️ {{ warning }}</div>
                      </div>
                    </div>
                  </div>
                </template>
              </div>
            </div>

            <!-- 加载状态 -->
            <div class="chat-message loading" v-if="isLoading">
              <div class="message-avatar">🤔</div>
              <div class="message-content">
                <div class="loading-dots">
                  <span></span><span></span><span></span>
                </div>
                <p class="loading-text">正在分析档案证据...</p>
              </div>
            </div>
          </div>

          <!-- 输入区域 -->
          <div class="chat-input-area">
            <div class="input-wrapper">
              <textarea
                v-model="inputText"
                class="chat-input"
                placeholder="输入您的假设条件，如：如果当时红军不撤退..."
                rows="2"
                :disabled="isLoading"
                @keydown.enter.exact.prevent="sendQuestion"
              ></textarea>
              <button 
                class="send-btn"
                :disabled="!inputText.trim() || isLoading"
                @click="sendQuestion"
              >
                发起推演
              </button>
            </div>
            <div class="input-hint">
              <span>💡 按 Enter 发送，Shift+Enter 换行</span>
            </div>
          </div>
        </div>

        <!-- 未选择时间节点 -->
        <div class="empty-state" v-if="!selectedTimeNode">
          <div class="empty-icon">📅</div>
          <h3>请选择推演时间点</h3>
          <p>从左侧选择一个历史节点，了解当时的历史背景后进行假设性推演</p>
        </div>

        <!-- 推演警示 -->
        <div class="speculation-banner">
          <span class="banner-icon">⚠️</span>
          <div class="banner-content">
            <strong>重要提示</strong>
            <p>所有推演结果属于历史模拟，基于规则引擎计算，并非真实历史事实，仅供研究参考。</p>
          </div>
        </div>
      </div>

      <!-- 右侧：推演历史 -->
      <div class="simulation-history">
        <div class="history-header">
          <h3 class="section-title">推演历史</h3>
          <button 
            class="clear-btn" 
            v-if="history.length > 0"
            @click="clearHistory"
          >
            清空
          </button>
        </div>
        
        <div class="history-list" v-if="history.length > 0">
          <div 
            v-for="item in history" 
            :key="item.id"
            class="history-item"
            @click="loadHistory(item)"
          >
            <div class="history-time">
              <span class="history-date">{{ item.date }}</span>
              <span class="history-node">{{ item.nodeEvent }}</span>
            </div>
            <div class="history-question">{{ item.question }}</div>
          </div>
        </div>
        
        <div class="empty-history" v-else>
          <div class="empty-icon">📋</div>
          <p>暂无推演历史</p>
          <span class="empty-hint">开始推演后会显示在这里</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { simulationApi } from '@/api'
import { escapeHtml } from '@/utils/html'

const selectedTimeNode = ref(null)
const inputText = ref('')
const messages = ref([])
const history = ref([])
const isLoading = ref(false)
const chatMessages = ref(null)

const timeNodes = [
  {
    id: 'zunyi',
    date: '1935-01-15',
    event: '遵义会议',
    type: 'meeting',
    typeName: '会议',
    historicalFact: '遵义会议是党的历史上一个生死攸关的转折点。会议结束了"左"倾教条主义错误在中央的统治，确立了毛泽东在党中央和红军的领导地位。',
    source: '中央档案馆藏《遵义会议记录》'
  },
  {
    id: 'tucheng',
    date: '1935-01-28',
    event: '土城战役',
    type: 'battle',
    typeName: '战斗',
    historicalFact: '土城战役是毛泽东重新指挥红军后的第一场恶战。由于对敌情判断失误，川军郭勋祺部增援，红军被迫撤出战斗，西渡赤水。',
    source: '《朱德选集》《军委电报档案》'
  },
  {
    id: 'erciguoshui',
    date: '1935-02-18',
    event: '二渡赤水',
    type: 'crossing',
    typeName: '渡河',
    historicalFact: '红军从太平渡、二郎滩东渡赤水，重入黔北，取得娄山关大捷，再占遵义。歼灭敌军两个师，缴获大量武器物资。',
    source: '《军委电报1935-02-18》A-001'
  },
  {
    id: 'sanciguoshui',
    date: '1935-03-16',
    event: '三渡赤水',
    type: 'crossing',
    typeName: '渡河',
    historicalFact: '红军从茅台渡口西渡，摆出北渡长江的姿态，实际上是调敌向西，为四渡创造条件。',
    source: '《军委命令1935-03-16》A-001'
  },
  {
    id: 'siciguoshui',
    date: '1935-03-21',
    event: '四渡赤水',
    type: 'crossing',
    typeName: '渡河',
    historicalFact: '红军从太平渡东渡，跳出敌军包围圈，随后南渡乌江，跳出蒋介石精心布置的包围圈。',
    source: '《四渡赤水河的行动部署》朱德电报 A-001'
  },
  {
    id: 'nandugu',
    date: '1935-03-29',
    event: '南渡乌江',
    type: 'crossing',
    typeName: '渡河',
    historicalFact: '红军突破乌江天险，跳出国民党军的包围圈，直插贵阳，迫使蒋介石调滇军入黔。',
    source: '《关于我军南渡乌江给九军团的指示》A-002'
  }
]

function getSuggestions() {
  if (!selectedTimeNode.value) return []
  const suggestionsMap = {
    'zunyi': [
      '如果博古李德继续指挥会怎样？',
      '毛泽东的战术思想如何形成？'
    ],
    'tucheng': [
      '如果土城战役不撤退会怎样？',
      '红军如何应对川军增援？'
    ],
    'erciguoshui': [
      '二渡赤水的决策依据是什么？',
      '为何选择重入黔北？'
    ],
    'sanciguoshui': [
      '三渡的目的是什么？',
      '如何迷惑敌军判断？'
    ],
    'siciguoshui': [
      '四渡成功的关键因素？',
      '为何选择太平渡渡河？'
    ],
    'nandugu': [
      '南渡乌江的战略意义？',
      '佯攻贵阳的决策过程？'
    ]
  }
  return suggestionsMap[selectedTimeNode.value.id] || [
    '如果改变这个决策会怎样？',
    '当时还有其他选择吗？'
  ]
}

function inputQuestion(text) {
  inputText.value = text
}

function selectTimeNode(node) {
  selectedTimeNode.value = node
  messages.value = []
}

async function sendQuestion() {
  const question = inputText.value.trim()
  if (!question || isLoading.value) return

  inputText.value = ''
  isLoading.value = true

  messages.value.push({
    id: Date.now(),
    type: 'question',
    content: question
  })

  await scrollToBottom()

  try {
    const resp = await simulationApi.ask({
      scenario_id: selectedTimeNode.value.id,
      question,
      historical_fact: selectedTimeNode.value.historicalFact,
      source: selectedTimeNode.value.source,
      date: selectedTimeNode.value.date,
      event: selectedTimeNode.value.event
    })

    messages.value.push({
      id: Date.now() + 1,
      type: 'answer',
      content: resp.answer || resp.conclusion || '未获取到推演结论',
      details: {
        ...(resp.trace || {}),
        ...(resp.details || {}),
        analysis: resp.details?.analysis || resp.trace?.analysis || resp.analysis,
        reference: resp.details?.reference || resp.trace?.reference || resp.reference,
        confidence: resp.details?.confidence ?? resp.trace?.confidence ?? resp.confidence ?? 0.5,
        outcome: resp.details?.outcome || resp.trace?.outcome || resp.outcome || resp.conclusion,
        evidenceChain: resp.evidence_chain || resp.details?.evidence_chain || [],
        knowledgeGraph: resp.knowledge_graph || resp.details?.knowledge_graph || [],
        warnings: resp.warnings || resp.details?.warnings || []
      }
    })

    history.value.unshift({
      id: Date.now(),
      date: new Date().toLocaleDateString(),
      nodeEvent: selectedTimeNode.value.event,
      question
    })
  } catch (e) {
    messages.value.push({
      id: Date.now() + 1,
      type: 'answer',
      content: '推演服务异常，请稍后重试。',
      details: {
        analysis: e?.response?.data?.detail || e?.message || '请求失败',
        factors: [],
        reference: ''
      }
    })
  } finally {
    isLoading.value = false
    scrollToBottom()
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (chatMessages.value) {
      chatMessages.value.scrollTop = chatMessages.value.scrollHeight
    }
  })
}

function loadHistory(item) {
  const node = timeNodes.find(n => n.event === item.nodeEvent)
  if (node) {
    selectedTimeNode.value = node
  }
  inputText.value = item.question
}

function clearHistory() {
  history.value = []
}

function getScoreClass(score) {
  if (score >= 0.7) return 'high'
  if (score >= 0.5) return 'medium'
  return 'low'
}

function getConfidenceClass(confidence) {
  if (confidence >= 0.7) return 'high'
  if (confidence >= 0.5) return 'medium'
  return 'low'
}

function formatAnalysis(text) {
  if (!text) return ''
  // 模型输出是不可信文本；转义后再添加受控的展示标签。
  let html = escapeHtml(text).replace(/\n/g, '<br>')
  // 高亮标记关键部分
  html = html.replace(/【([^】]+)】/g, '<span class="mark-title">【$1】</span>')
  return html
}
</script>

<style scoped>
.simulation-view {
  padding: var(--space-md);
  max-width: 1600px;
  margin: 0 auto;
}

.page-header {
  background: linear-gradient(135deg, var(--primary-dark) 0%, var(--primary) 100%);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  margin-bottom: var(--space-md);
  color: var(--text-inverse);
}

.page-title {
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  margin: 0 0 var(--space-xs) 0;
}

.page-desc {
  font-size: var(--text-base);
  color: rgba(255, 255, 255, 0.8);
  margin: 0;
}

.simulation-container {
  display: grid;
  grid-template-columns: 280px 1fr 280px;
  gap: var(--space-md);
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

/* 左侧时间节点 */
.time-selector {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border-light);
  display: flex;
  flex-direction: column;
}

.section-title {
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  margin: 0 0 var(--space-md) 0;
  color: var(--text-primary);
}

.time-nodes {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  flex: 1;
  overflow-y: auto;
}

.time-node-card {
  padding: var(--space-md);
  background: var(--bg-secondary);
  border: 2px solid var(--border-light);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.time-node-card:hover {
  border-color: var(--primary);
}

.time-node-card.active {
  border-color: var(--primary);
  background: var(--primary);
  color: var(--text-inverse);
}

.node-date {
  font-family: var(--font-serif);
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.time-node-card.active .node-date {
  color: rgba(255, 255, 255, 0.8);
}

.node-event {
  font-weight: 600;
  margin: var(--space-xs) 0;
  font-size: var(--text-sm);
}

.node-type-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  background: var(--bg-tertiary);
}

.time-node-card.active .node-type-badge {
  background: rgba(255, 255, 255, 0.2);
}

.hint-box {
  margin-top: var(--space-lg);
  padding: var(--space-md);
  background: var(--info-bg);
  border-radius: var(--radius-md);
  border-left: 3px solid var(--info);
}

.hint-box h4 {
  font-size: var(--text-sm);
  margin: 0 0 var(--space-sm) 0;
  color: var(--info);
}

.hint-box ul {
  margin: 0;
  padding-left: var(--space-md);
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.hint-box li {
  margin-bottom: var(--space-xs);
}

/* 中间推演区域 */
.simulation-main {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  overflow: hidden;
  min-height: 0;
  flex: 1;
}

/* 历史事实 */
.fact-section {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border-light);
  overflow: hidden;
  flex-shrink: 0;
  max-height: 200px;
  overflow-y: auto;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-md) var(--space-lg);
  background: var(--bg-secondary);
  border-bottom: 1px solid var(--border-light);
}

.section-header.confirmed {
  background: var(--success-bg);
  border-left: 4px solid var(--success);
}

.badge {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--text-primary);
}

.grade-badge {
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
}

.grade-badge.grade-A {
  background: var(--grade-a-bg);
  color: var(--grade-a);
}

.fact-content {
  padding: var(--space-md);
}

.fact-date {
  font-family: var(--font-serif);
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

.fact-title {
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  color: var(--text-primary);
  margin: var(--space-sm) 0;
}

.fact-desc {
  font-size: var(--text-base);
  color: var(--text-secondary);
  line-height: var(--leading-relaxed);
  margin: 0 0 var(--space-md) 0;
}

.fact-evidence {
  display: flex;
  gap: var(--space-sm);
  font-size: var(--text-sm);
}

.evidence-label {
  color: var(--text-secondary);
}

.evidence-text {
  color: var(--primary);
  font-weight: 500;
}

/* 推演对话 */
.simulation-chat {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border-light);
  display: flex;
  flex-direction: column;
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-md);
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  max-height: 380px;
}

.welcome-message {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: var(--space-md);
  color: var(--text-secondary);
}

.welcome-icon {
  font-size: 36px;
  margin-bottom: var(--space-sm);
}

.welcome-message p {
  margin: 0 0 var(--space-sm) 0;
  font-size: var(--text-xs);
}

.suggestion-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-xs);
  justify-content: center;
}

.suggestion-btn {
  padding: var(--space-sm) var(--space-md);
  background: var(--bg-secondary);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-full);
  font-size: var(--text-sm);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.suggestion-btn:hover {
  background: var(--primary);
  color: var(--text-inverse);
  border-color: var(--primary);
}

.chat-message {
  display: flex;
  gap: var(--space-sm);
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.chat-message.question {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--bg-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

.chat-message.answer .message-avatar {
  background: var(--secondary);
  color: var(--text-inverse);
}

.message-content {
  flex: 1;
  max-width: 85%;
}

.message-text {
  padding: var(--space-md);
  border-radius: var(--radius-lg);
  font-size: var(--text-sm);
  line-height: var(--leading-relaxed);
  word-break: break-word;
}

.chat-message.question .message-text {
  background: var(--primary);
  color: var(--text-inverse);
  border-bottom-right-radius: var(--radius-sm);
}

.chat-message.answer .message-text {
  background: var(--bg-secondary);
  border-bottom-left-radius: var(--radius-sm);
}

/* 推演结果 */
.simulation-result {
  margin-top: var(--space-sm);
  padding: var(--space-sm);
  background: var(--bg-card);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  max-height: 300px;
  overflow-y: auto;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-sm);
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--border-light);
}

.result-label {
  font-weight: 600;
  color: var(--text-primary);
  font-size: var(--text-xs);
}

.confidence-badge {
  padding: 2px 8px;
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  font-weight: 600;
}

.confidence-badge.high {
  background: var(--success-bg);
  color: var(--success);
}

.confidence-badge.medium {
  background: var(--warning-bg);
  color: var(--warning);
}

.confidence-badge.low {
  background: var(--danger-bg);
  color: var(--danger);
}

.result-body {
  font-size: var(--text-sm);
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.conclusion-box {
  padding: var(--space-md);
  background: linear-gradient(135deg, var(--primary-bg) 0%, var(--bg-secondary) 100%);
  border-radius: var(--radius-md);
  border-left: 3px solid var(--primary);
}

.conclusion-label {
  font-size: var(--text-xs);
  color: var(--primary);
  font-weight: 600;
  margin-bottom: var(--space-xs);
}

.conclusion-text {
  color: var(--text-primary);
  line-height: var(--leading-relaxed);
}

.analysis-section {
  padding: var(--space-sm);
  background: var(--bg-secondary);
  border-radius: var(--radius-md);
}

.analysis-label {
  font-size: var(--text-xs);
  color: var(--text-secondary);
  font-weight: 600;
  margin-bottom: var(--space-xs);
}

.analysis-content {
  color: var(--text-secondary);
  line-height: var(--leading-relaxed);
  font-size: var(--text-xs);
}

:deep(.analysis-content .mark-title) {
  color: var(--primary);
  font-weight: 600;
}

.reference-box {
  padding: var(--space-sm);
  background: var(--info-bg);
  border-radius: var(--radius-md);
  border-left: 3px solid var(--info);
}

.reference-label {
  font-size: var(--text-xs);
  color: var(--info);
  font-weight: 600;
  margin-bottom: var(--space-xs);
}

.reference-text {
  font-size: var(--text-xs);
  color: var(--text-secondary);
  font-style: italic;
}

.evidence-chain {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  padding: var(--space-sm);
  background: var(--bg-secondary);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
}

.evidence-chain-label {
  font-size: var(--text-xs);
  color: var(--text-primary);
  font-weight: 600;
}

.evidence-item {
  padding: var(--space-xs) 0;
  border-top: 1px solid var(--border-light);
}

.evidence-item-header {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  font-size: var(--text-xs);
}

.evidence-grade {
  color: var(--primary-dark);
  font-weight: 700;
}

.evidence-title {
  flex: 1;
  color: var(--text-primary);
  font-weight: 600;
}

.evidence-relevance {
  color: var(--text-secondary);
  white-space: nowrap;
}

.evidence-quote {
  margin-top: 4px;
  color: var(--text-secondary);
  font-size: var(--text-xs);
  line-height: var(--leading-relaxed);
}

.kg-facts {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: var(--space-sm);
  background: var(--bg-card);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
}

.kg-facts-label {
  font-size: var(--text-xs);
  color: var(--text-primary);
  font-weight: 600;
}

.kg-fact {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--text-secondary);
  font-size: var(--text-xs);
  line-height: var(--leading-normal);
}

.kg-fact strong {
  color: var(--primary);
  font-weight: 600;
}

.kg-fact small {
  margin-left: auto;
  color: var(--text-secondary);
  white-space: nowrap;
}

.warning-box {
  padding: var(--space-sm);
  background: var(--warning-bg);
  border-left: 3px solid var(--warning);
  border-radius: var(--radius-md);
  color: var(--text-secondary);
  font-size: var(--text-xs);
  line-height: var(--leading-relaxed);
}

/* 加载状态 */
.chat-message.loading .message-content {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.loading-dots {
  display: flex;
  gap: 4px;
}

.loading-dots span {
  width: 8px;
  height: 8px;
  background: var(--primary);
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
}

.loading-dots span:nth-child(1) { animation-delay: -0.32s; }
.loading-dots span:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

.loading-text {
  font-size: var(--text-sm);
  color: var(--text-secondary);
  margin: 0;
}

/* 输入区域 */
.chat-input-area {
  padding: var(--space-md);
  background: var(--bg-secondary);
  border-top: 1px solid var(--border-light);
}

.input-wrapper {
  display: flex;
  gap: var(--space-sm);
  align-items: flex-end;
}

.chat-input {
  flex: 1;
  padding: var(--space-sm) var(--space-md);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  font-family: inherit;
  resize: none;
  background: var(--bg-card);
  color: var(--text-primary);
}

.chat-input:focus {
  outline: none;
  border-color: var(--primary);
}

.chat-input:disabled {
  background: var(--bg-tertiary);
}

.send-btn {
  padding: var(--space-sm) var(--space-lg);
  background: var(--primary);
  color: var(--text-inverse);
  border: none;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
  white-space: nowrap;
}

.send-btn:hover:not(:disabled) {
  background: var(--primary-dark);
}

.send-btn:disabled {
  background: var(--border-medium);
  cursor: not-allowed;
}

.input-hint {
  margin-top: var(--space-sm);
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

/* 空状态 */
.empty-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: var(--space-2xl);
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  color: var(--text-secondary);
}

.empty-icon {
  font-size: 64px;
  margin-bottom: var(--space-md);
  opacity: 0.5;
}

.empty-state h3 {
  font-family: var(--font-serif);
  margin: 0 0 var(--space-sm) 0;
  color: var(--text-primary);
}

.empty-state p {
  margin: 0;
  font-size: var(--text-sm);
}

/* 推演警示 */
.speculation-banner {
  padding: var(--space-sm);
  background: var(--warning-bg);
  border: 1px solid var(--warning);
  border-radius: var(--radius-md);
  display: flex;
  gap: var(--space-sm);
  color: var(--warning);
  margin-top: var(--space-sm);
}

.banner-icon {
  font-size: 24px;
  flex-shrink: 0;
}

.banner-content strong {
  display: block;
  margin-bottom: var(--space-xs);
}

.banner-content p {
  margin: 0;
  font-size: var(--text-sm);
  color: var(--text-primary);
}

/* 右侧推演历史 */
.simulation-history {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border-light);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-md);
}

.history-header .section-title {
  margin: 0;
}

.clear-btn {
  padding: var(--space-xs) var(--space-sm);
  background: transparent;
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: var(--text-xs);
  color: var(--text-secondary);
  cursor: pointer;
}

.clear-btn:hover {
  background: var(--danger);
  color: var(--text-inverse);
  border-color: var(--danger);
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
  overflow-y: auto;
  flex: 1;
}

.history-item {
  padding: var(--space-md);
  background: var(--bg-secondary);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.history-item:hover {
  background: var(--bg-tertiary);
}

.history-time {
  display: flex;
  justify-content: space-between;
  margin-bottom: var(--space-xs);
}

.history-date {
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.history-node {
  font-size: var(--text-xs);
  color: var(--primary);
}

.history-question {
  font-size: var(--text-sm);
  color: var(--text-primary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.empty-history {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--space-2xl);
  color: var(--text-secondary);
  text-align: center;
}

.empty-history .empty-icon {
  font-size: 36px;
  margin-bottom: var(--space-sm);
  opacity: 0.5;
}

.empty-history p {
  margin: 0;
  font-size: var(--text-sm);
}

.empty-hint {
  font-size: var(--text-xs);
  margin-top: var(--space-xs);
}

/* 响应式 */
@media (max-width: 1200px) {
  .simulation-container {
    grid-template-columns: 1fr;
  }

  .time-selector,
  .simulation-history {
    order: 2;
  }

  .simulation-main {
    order: 1;
  }

  .time-nodes {
    flex-direction: row;
    flex-wrap: wrap;
    max-height: none;
  }

  .time-node-card {
    flex: 1;
    min-width: 150px;
  }
}
</style>
