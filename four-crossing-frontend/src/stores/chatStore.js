import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { chatApi } from '@/api'

export const useChatStore = defineStore('chat', () => {
  const messages = ref([])
  const isLoading = ref(false)
  const error = ref(null)
  const history = ref([])
  let _idCounter = 0

  const hasMessages = computed(() => messages.value.length > 0)

  const lastAnswer = computed(() => {
    const answers = messages.value.filter(m => m.type === 'answer')
    return answers.length > 0 ? answers[answers.length - 1] : null
  })

  async function sendMessage(question) {
    if (!question.trim()) return

    isLoading.value = true
    error.value = null

    messages.value.push({
      id: `q_${Date.now()}_${++_idCounter}`,
      type: 'question',
      content: question,
      timestamp: new Date().toISOString()
    })

    try {
      const response = await chatApi.ask(question)
      
      const answer = {
        id: `a_${Date.now()}_${++_idCounter}`,
        type: 'answer',
        content: response.conclusion || response.answer,
        confidence: response.composite_confidence || response.confidence,
        evidenceChain: response.evidence_chain || response.evidences || [],
        quotes: response.quotes || response.original_texts || [],
        hasConflict: response.has_conflict || response.hasConflict || false,
        interpretations: response.interpretations || [],
        isSpeculation: response.is_speculation || response.isSpeculation || false,
        timestamp: new Date().toISOString()
      }

      messages.value.push(answer)

      history.value.push({
        question,
        answer: response,
        timestamp: new Date().toISOString()
      })

      return answer
    } catch (err) {
      error.value = err.message || '获取答案失败'
      messages.value.push({
        id: Date.now() + 1,
        type: 'error',
        content: error.value,
        timestamp: new Date().toISOString()
      })
      throw err
    } finally {
      isLoading.value = false
    }
  }

  function clearMessages() {
    messages.value = []
    error.value = null
  }

  async function loadHistory() {
    try {
      const response = await chatApi.getHistory()
      history.value = Array.isArray(response) ? response : (response.history || [])
    } catch (err) {
      console.error('加载历史失败:', err)
    }
  }

  async function clearHistory() {
    try {
      await chatApi.clearHistory()
      history.value = []
      clearMessages()
    } catch (err) {
      console.error('清除历史失败:', err)
    }
  }

  return {
    messages,
    isLoading,
    error,
    history,
    hasMessages,
    lastAnswer,
    sendMessage,
    clearMessages,
    loadHistory,
    clearHistory
  }
})
