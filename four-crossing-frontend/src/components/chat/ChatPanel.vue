<template>
  <div class="chat-panel">
    <!-- 欢迎信息 -->
    <div class="chat-welcome" v-if="!chatStore.hasMessages && !chatStore.isLoading">
      <div class="welcome-icon">💬</div>
      <h3 class="welcome-title">历史问答</h3>
      <p class="welcome-desc">
        询问关于四渡赤水战役的问题<br>
        系统将基于档案证据进行回答
      </p>
      <div class="suggestion-list">
        <button 
          v-for="suggestion in suggestions" 
          :key="suggestion"
          class="suggestion-btn"
          @click="askSuggestion(suggestion)"
        >
          {{ suggestion }}
        </button>
      </div>
    </div>

    <!-- 消息列表 -->
    <div class="chat-messages" ref="messagesContainer">
      <div 
        v-for="message in chatStore.messages" 
        :key="message.id"
        class="message"
        :class="message.type"
      >
        <div class="message-avatar">
          {{ message.type === 'question' ? '❓' : message.type === 'answer' ? '📚' : '⚠️' }}
        </div>
        <div class="message-content">
          <div class="message-text">{{ message.content }}</div>
          
          <!-- 答案详情 -->
          <template v-if="message.type === 'answer'">
            <!-- 可信度 -->
            <div class="confidence-section" v-if="message.confidence">
              <div class="confidence-header">
                <span class="confidence-label">综合可信度</span>
                <span class="confidence-value" :class="getConfidenceClass(message.confidence)">
                  {{ (message.confidence * 100).toFixed(0) }}%
                </span>
              </div>
              <div class="confidence-bar">
                <div 
                  class="confidence-fill" 
                  :class="getConfidenceClass(message.confidence)"
                  :style="{ width: message.confidence * 100 + '%' }"
                ></div>
              </div>
            </div>

            <!-- 证据链 -->
            <div class="evidence-section" v-if="message.evidenceChain && message.evidenceChain.length > 0">
              <h5 class="section-title">📜 证据链</h5>
              <div class="evidence-list">
                <div 
                  v-for="(evidence, idx) in message.evidenceChain" 
                  :key="idx"
                  class="evidence-item"
                >
                  <div class="evidence-header">
                    <span class="evidence-text">{{ evidence.evidence || evidence.summary }}</span>
                    <span class="grade-badge" :class="'grade-' + (evidence.source_type || evidence.grade)">
                      {{ evidence.source_type || evidence.grade }}级
                    </span>
                  </div>
                  <div class="evidence-source">
                    <span class="source-name">{{ evidence.source }}</span>
                    <span class="source-confidence">{{ ((evidence.confidence || 0.9) * 100).toFixed(0) }}%</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- 档案原文 -->
            <div class="quotes-section" v-if="message.quotes && message.quotes.length > 0">
              <h5 class="section-title">📄 档案原文</h5>
              <div class="quotes-list">
                <div 
                  v-for="(quote, idx) in message.quotes" 
                  :key="idx"
                  class="quote-item"
                >
                  "{{ quote }}"
                </div>
              </div>
            </div>

            <!-- 推演警示 -->
            <div class="speculation-banner" v-if="message.isSpeculation">
              <span class="banner-icon">⚡</span>
              <span class="banner-text">该结果属于历史模拟，并非真实历史事实</span>
            </div>
          </template>
        </div>
      </div>

      <!-- 加载状态 -->
      <div class="message loading" v-if="chatStore.isLoading">
        <div class="message-avatar">🤔</div>
        <div class="message-content">
          <div class="loading-indicator">
            <span class="loading-dot"></span>
            <span class="loading-dot"></span>
            <span class="loading-dot"></span>
          </div>
          <p class="loading-text">正在检索档案，分析中...</p>
        </div>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="chat-input-area">
      <div class="input-wrapper">
        <input 
          type="text" 
          class="chat-input"
          v-model="inputText"
          placeholder="请输入关于四渡赤水的问题..."
          :disabled="chatStore.isLoading"
          @keyup.enter="sendMessage"
        />
        <button 
          class="send-btn"
          :disabled="!inputText.trim() || chatStore.isLoading"
          @click="sendMessage"
        >
          发送
        </button>
      </div>
      <div class="input-hint">
        <span>💡 提示：可询问事件、人物、决策原因等</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import { useChatStore } from '@/stores/chatStore'

const chatStore = useChatStore()

const inputText = ref('')
const messagesContainer = ref(null)

const suggestions = [
  '为什么二渡赤水？',
  '毛泽东如何指挥四渡赤水？',
  '蒋介石为什么没能围歼红军？',
  '土城战役的经过是什么？',
  '红军为什么选择渡过赤水河？'
]

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text) return

  inputText.value = ''
  
  try {
    await chatStore.sendMessage(text)
    scrollToBottom()
  } catch (error) {
    console.error('发送消息失败:', error)
  }
}

async function askSuggestion(text) {
  inputText.value = text
  await sendMessage()
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

function getConfidenceClass(confidence) {
  if (confidence >= 0.85) return 'high'
  if (confidence >= 0.6) return 'medium'
  return 'low'
}

watch(() => chatStore.messages.length, () => {
  scrollToBottom()
})
</script>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 400px;
}

/* 欢迎信息 */
.chat-welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--space-2xl);
  text-align: center;
}

.welcome-icon {
  font-size: 48px;
  margin-bottom: var(--space-md);
}

.welcome-title {
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  color: var(--text-primary);
  margin: 0 0 var(--space-sm) 0;
}

.welcome-desc {
  font-size: var(--text-sm);
  color: var(--text-secondary);
  margin: 0 0 var(--space-lg) 0;
  line-height: var(--leading-relaxed);
}

.suggestion-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  justify-content: center;
}

.suggestion-btn {
  padding: var(--space-sm) var(--space-md);
  background: var(--bg-secondary);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-full);
  font-size: var(--text-sm);
  color: var(--text-primary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.suggestion-btn:hover {
  background: var(--primary);
  color: var(--text-inverse);
  border-color: var(--primary);
}

/* 消息列表 */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-md);
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.message {
  display: flex;
  gap: var(--space-sm);
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.message.question {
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

.message.answer .message-avatar {
  background: var(--primary);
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

.message.question .message-text {
  background: var(--primary);
  color: var(--text-inverse);
  border-bottom-right-radius: var(--radius-sm);
}

.message.answer .message-text {
  background: var(--bg-secondary);
  border-bottom-left-radius: var(--radius-sm);
}

/* 可信度 */
.confidence-section {
  margin-top: var(--space-md);
  padding: var(--space-md);
  background: var(--bg-card);
  border-radius: var(--radius-md);
  border: 1px solid var(--border-light);
}

.confidence-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-sm);
}

.confidence-label {
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

.confidence-value {
  font-weight: 600;
  font-size: var(--text-sm);
}

.confidence-value.high { color: var(--success); }
.confidence-value.medium { color: var(--warning); }
.confidence-value.low { color: var(--danger); }

.confidence-bar {
  height: 6px;
  background: var(--bg-tertiary);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.confidence-fill {
  height: 100%;
  border-radius: var(--radius-full);
  transition: width var(--transition-normal);
}

.confidence-fill.high { background: var(--success); }
.confidence-fill.medium { background: var(--warning); }
.confidence-fill.low { background: var(--danger); }

/* 证据链 */
.evidence-section {
  margin-top: var(--space-md);
}

.section-title {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 var(--space-sm) 0;
}

.evidence-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.evidence-item {
  padding: var(--space-sm);
  background: var(--paper-light);
  border-radius: var(--radius-md);
  border-left: 3px solid var(--primary);
}

.evidence-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-sm);
  margin-bottom: var(--space-xs);
}

.evidence-text {
  font-size: var(--text-sm);
  color: var(--text-primary);
  flex: 1;
}

.grade-badge {
  padding: 2px 6px;
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
  flex-shrink: 0;
}

.grade-badge.grade-A { background: var(--grade-a-bg); color: var(--grade-a); }
.grade-badge.grade-B { background: var(--grade-b-bg); color: var(--grade-b); }
.grade-badge.grade-C { background: var(--grade-c-bg); color: var(--grade-c); }
.grade-badge.grade-D { background: var(--grade-d-bg); color: var(--grade-d); }
.grade-badge.grade-E { background: var(--grade-e-bg); color: var(--grade-e); }

.evidence-source {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

/* 档案原文 */
.quotes-section {
  margin-top: var(--space-md);
}

.quotes-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.quote-item {
  padding: var(--space-md);
  background: var(--paper-light);
  border: 1px dashed var(--map-land);
  border-radius: var(--radius-md);
  font-family: var(--font-document);
  font-size: var(--text-sm);
  color: var(--ink);
  line-height: var(--leading-relaxed);
}

/* 推演警示 */
.speculation-banner {
  margin-top: var(--space-md);
  padding: var(--space-sm) var(--space-md);
  background: var(--warning-bg);
  border: 1px solid var(--warning);
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  color: var(--warning);
  font-size: var(--text-sm);
}

.banner-icon {
  font-size: 18px;
}

/* 加载状态 */
.message.loading .message-content {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.loading-indicator {
  display: flex;
  gap: 4px;
}

.loading-dot {
  width: 8px;
  height: 8px;
  background: var(--primary);
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
}

.loading-dot:nth-child(1) { animation-delay: -0.32s; }
.loading-dot:nth-child(2) { animation-delay: -0.16s; }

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
}

.chat-input {
  flex: 1;
  padding: var(--space-sm) var(--space-md);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  background: var(--bg-card);
  color: var(--text-primary);
  transition: border-color var(--transition-fast);
}

.chat-input:focus {
  outline: none;
  border-color: var(--primary);
}

.chat-input:disabled {
  background: var(--bg-tertiary);
  cursor: not-allowed;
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
</style>
