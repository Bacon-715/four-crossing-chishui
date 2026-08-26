<template>
  <div class="graph-view">
    <section class="page-header">
      <div class="header-content">
        <h1 class="page-title">
          <span class="title-icon">🔗</span>
          知识图谱
        </h1>
        <p class="page-desc">
          可视化展示四渡赤水的实体关系网络 | 五元组：主体 + 关系 + 客体 + 证据 + 可信度
        </p>
      </div>
    </section>

    <section class="graph-container">
      <div class="graph-sidebar">
        <div class="filter-section">
          <h4 class="filter-title">节点类型</h4>
          <div class="filter-list">
            <label class="filter-item">
              <input type="checkbox" v-model="filters.person" @change="updateFilters">
              <span class="filter-icon">👤</span>
              <span>人物</span>
            </label>
            <label class="filter-item">
              <input type="checkbox" v-model="filters.location" @change="updateFilters">
              <span class="filter-icon">📍</span>
              <span>地点</span>
            </label>
            <label class="filter-item">
              <input type="checkbox" v-model="filters.event" @change="updateFilters">
              <span class="filter-icon">⚔️</span>
              <span>事件</span>
            </label>
            <label class="filter-item">
              <input type="checkbox" v-model="filters.troop" @change="updateFilters">
              <span class="filter-icon">🚩</span>
              <span>部队</span>
            </label>
            <label class="filter-item">
              <input type="checkbox" v-model="filters.document" @change="updateFilters">
              <span class="filter-icon">📜</span>
              <span>档案</span>
            </label>
          </div>
        </div>

        <div class="filter-section">
          <h4 class="filter-title">阵营筛选</h4>
          <div class="filter-list">
            <label class="filter-item">
              <input type="checkbox" v-model="filters.red" @change="updateFilters">
              <span class="filter-dot red"></span>
              <span>红军</span>
            </label>
            <label class="filter-item">
              <input type="checkbox" v-model="filters.blue" @change="updateFilters">
              <span class="filter-dot blue"></span>
              <span>国军</span>
            </label>
          </div>
        </div>

        <div class="filter-section">
          <h4 class="filter-title">布局</h4>
          <div class="layout-buttons">
            <button class="layout-btn" :class="{ active: layout === 'hierarchy' }" @click="setLayout('hierarchy')">
              时间分层
            </button>
            <button class="layout-btn" :class="{ active: layout === 'geographic' }" @click="setLayout('geographic')">
              地理分区
            </button>
          </div>
        </div>
      </div>

      <div class="graph-main">
        <div class="graph-canvas" ref="graphCanvas">
          <div class="graph-placeholder" v-if="isLoading">
            <div class="placeholder-icon">⏳</div>
            <div class="placeholder-text">知识图谱加载中...</div>
          </div>
          <div class="graph-placeholder error" v-else-if="loadError">
            <div class="placeholder-icon">❌</div>
            <div class="placeholder-text">{{ loadError }}</div>
          </div>
          <div class="graph-placeholder empty" v-else-if="!graphLoadedData || graphData.nodes.length === 0">
            <div class="placeholder-icon">📭</div>
            <div class="placeholder-text">暂无图谱数据</div>
          </div>
          <svg ref="svgCanvas" class="graph-svg" v-show="graphLoadedData && graphData.nodes.length > 0"
            @mousedown="onMouseDown" @mousemove="onMouseMove" @mouseup="onMouseUp" @mouseleave="onMouseUp"></svg>
        </div>

        <div class="zoom-controls">
          <button class="zoom-btn" @click="resetView" title="重置">⌂</button>
        </div>

        <div class="graph-legend">
          <div class="legend-item"><span class="legend-marker person"></span><span>人物</span></div>
          <div class="legend-item"><span class="legend-marker location"></span><span>地点</span></div>
          <div class="legend-item"><span class="legend-marker event"></span><span>事件</span></div>
          <div class="legend-item"><span class="legend-marker troop"></span><span>部队</span></div>
          <div class="legend-item"><span class="legend-marker document"></span><span>档案</span></div>
        </div>
      </div>

      <div class="node-detail-panel" v-if="selectedNode">
        <div class="panel-header">
          <h4>{{ selectedNode.name }}</h4>
          <button class="close-btn" @click="selectedNode = null">×</button>
        </div>
        <div class="panel-content">
          <div class="detail-item">
            <span class="detail-label">类型:</span>
            <span class="detail-value">{{ getNodeTypeName(selectedNode.type) }}</span>
          </div>
          <div class="detail-item" v-if="selectedNode.description">
            <span class="detail-label">描述:</span>
            <span class="detail-value">{{ selectedNode.description }}</span>
          </div>
          <div class="detail-item" v-if="selectedNode.camp">
            <span class="detail-label">阵营:</span>
            <span class="detail-value" :class="selectedNode.camp">{{ selectedNode.camp === 'red' ? '红军' : '国军' }}</span>
          </div>
        </div>
      </div>

      <div class="quintuple-panel">
        <div class="quintuple-header">
          <h4>五元组列表</h4>
          <span class="quintuple-count">{{ quintuples.length }} 条</span>
        </div>
        <div class="quintuple-list">
          <div class="quintuple-item" v-for="(q, idx) in quintuples" :key="idx">
            <div class="quintuple-content">
              <span class="quintuple-subject">{{ q.subject }}</span>
              <span class="quintuple-predicate" :class="'pred-' + q.predicate.toLowerCase()">{{ q.predicate }}</span>
              <span class="quintuple-object">{{ q.object }}</span>
            </div>
            <div class="quintuple-meta">
              <span class="evidence-badge" :class="'ev-' + q.evidence_level.toLowerCase()">{{ q.evidence_level }}</span>
              <span class="confidence">{{ (q.confidence * 100).toFixed(0) }}%</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { knowledgeApi } from '@/api'
import dagre from 'dagre'

const graphCanvas = ref(null)
const svgCanvas = ref(null)
const graphLoadedData = ref(false)
const isLoading = ref(true)
const loadError = ref(null)
const selectedNode = ref(null)
const layout = ref('hierarchy')
const hoveredNodeId = ref(null)
let transformEl = null
let isDragging = false
let dragStart = { x: 0, y: 0 }
let svgEl = null
let nodePositions = new Map()

const filters = reactive({
  person: true, location: true, event: true, troop: true, document: true, red: true, blue: true
})

const rawGraphData = ref({ nodes: [], edges: [] })
const quintuples = ref([])

const graphData = computed(() => {
  const filteredNodes = rawGraphData.value.nodes.filter(node => {
    const typeMap = { person: 'person', location: 'location', event: 'event', troop: 'troop', document: 'document' }
    const filterKey = typeMap[node.type]
    if (filterKey && !filters[filterKey]) return false
    if (node.camp === 'red' && !filters.red) return false
    if (node.camp === 'blue' && !filters.blue) return false
    return true
  })
  const nodeIds = new Set(filteredNodes.map(n => n.id))
  const filteredEdges = rawGraphData.value.edges.filter(edge => nodeIds.has(edge.source) && nodeIds.has(edge.target))
  return { nodes: filteredNodes, edges: filteredEdges }
})

const IMPORTANCE_SCORE = {
  '毛泽东': 10, '朱德': 8, '周恩来': 8, '蒋介石': 7,
  '遵义会议': 9, '四渡赤水': 9, '土城战役': 7, '一渡赤水': 6,
  '二渡赤水': 6, '三渡赤水': 6, '南渡乌江': 6, '娄山关战役': 6,
  '遵义大捷': 6, '二郎滩': 5, '太平渡': 5, '茅台': 5,
  '红一方面军': 7, '国民党军': 6, '川军': 6,
  '博古': 5, '林彪': 5, '彭德怀': 5, '徐向前': 5
}

function getNodeImportance(node) {
  for (const [key, score] of Object.entries(IMPORTANCE_SCORE)) {
    if (node.name.includes(key)) return score
  }
  const base = { event: 6, person: 5, troop: 5, location: 4, document: 3 }
  return base[node.type] || 4
}

function getNodeRadius(node) {
  const imp = getNodeImportance(node)
  return 4 + imp * 0.7
}

function getNodeColor(type) {
  const colors = { person: '#e74c3c', location: '#3498db', event: '#f39c12', troop: '#9b59b6', document: '#27ae60' }
  return colors[type] || '#95a5a6'
}

function getEdgeColor(relation) {
  if (relation === 'COMMANDED' || relation === 'LEAD') return '#e74c3c'
  if (relation === 'PURSUED' || relation === 'ATTACKED') return '#3498db'
  if (relation === 'CROSSED' || relation === 'HAPPENED_AT') return '#27ae60'
  if (relation === 'MEMBER_OF' || relation === 'EXECUTED') return '#f39c12'
  return '#94a3b8'
}

function getEdgeDash(relation) {
  if (relation === 'PURSUED' || relation === 'ATTACKED') return '5,3'
  if (relation === 'MEMBER_OF') return '3,3'
  return null
}

async function loadGraphDataLegacy() {
  isLoading.value = true
  loadError.value = null
  try {
    quintuples.value = []

    const nodeMap = new Map()
    const edgeList = []

    for (const q of quintuples.value) {
      const sName = q.subject
      const oName = q.object

      let sType = 'event', oType = 'event'
      let sCamp = null, oCamp = null

      const personNames = ['毛泽东', '朱德', '周恩来', '博古', '李德', '蒋介石', '徐向前', '林彪', '彭德怀', '朱鹤', '郭勋祺']
      const troopNames = ['红一方面军', '红四方面军', '国民党军', '川军', '中央军', '红军', '红一军团', '红三军团']
      const locationNames = ['遵义', '土城', '赤水', '太平渡', '二郎滩', '茅台', '乌江', '贵阳', '昆明', '娄山关', '桐梓', '泸州', '会理', '金沙江']
      const eventKeywords = ['会议', '战役', '渡', '大捷', '进军', '佯攻', '南渡', '西渡']

      if (personNames.some(n => sName.includes(n))) { sType = 'person'; sCamp = 'red' }
      else if (troopNames.some(n => sName.includes(n))) { sType = 'troop'; sCamp = sName.includes('国民党') ? 'blue' : 'red' }
      else if (locationNames.some(n => sName.includes(n))) sType = 'location'
      else if (eventKeywords.some(k => sName.includes(k))) sType = 'event'

      if (personNames.some(n => oName.includes(n))) { oType = 'person'; oCamp = 'red' }
      else if (troopNames.some(n => oName.includes(n))) { oType = 'troop'; oCamp = oName.includes('国民党') ? 'blue' : 'red' }
      else if (locationNames.some(n => oName.includes(n))) oType = 'location'
      else if (eventKeywords.some(k => oName.includes(k))) oType = 'event'

      if (!nodeMap.has(sName)) {
        nodeMap.set(sName, { id: sName, name: sName, type: sType, camp: sCamp, description: '' })
      }
      if (!nodeMap.has(oName)) {
        nodeMap.set(oName, { id: oName, name: oName, type: oType, camp: oCamp, description: '' })
      }

      edgeList.push({ source: sName, target: oName, relation: q.predicate })
    }

    rawGraphData.value = {
      nodes: Array.from(nodeMap.values()),
      edges: edgeList
    }

    graphLoadedData.value = true
    renderGraph()
  } catch (e) {
    console.error('加载图谱数据失败:', e)
    loadError.value = '加载失败'
  } finally {
    isLoading.value = false
  }
}

async function loadGraphData() {
  isLoading.value = true
  loadError.value = null
  try {
    const [graph, quintupleResponse] = await Promise.all([
      knowledgeApi.getGraphData(),
      knowledgeApi.getQuintuples()
    ])
    rawGraphData.value = {
      nodes: graph.nodes || [],
      edges: graph.edges || []
    }
    quintuples.value = quintupleResponse.quintuples || []
    graphLoadedData.value = true
    renderGraph()
  } catch (error) {
    console.error('加载图谱数据失败:', error)
    loadError.value = '知识图谱服务暂时不可用'
  } finally {
    isLoading.value = false
  }
}

function layoutHierarchy(nodes, edges, width, height) {
  if (!nodes.length) return nodes
  const g = new dagre.graphlib.Graph()
  g.setGraph({ rankdir: 'TB', nodesep: 55, ranksep: 80, marginx: 60, marginy: 60 })
  g.setDefaultEdgeLabel(() => ({}))
  nodes.forEach(n => {
    const r = getNodeRadius(n)
    g.setNode(n.id, { width: r * 2 + 12, height: r * 2 + 24 })
  })
  edges.forEach(e => {
    if (g.hasNode(e.source) && g.hasNode(e.target)) g.setEdge(e.source, e.target)
  })
  dagre.layout(g)
  const graphInfo = g.graph()
  const gWidth = graphInfo.width || 800
  const gHeight = graphInfo.height || 600
  const offsetX = (width - gWidth) / 2
  const offsetY = (height - gHeight) / 2
  nodes.forEach(n => {
    const nodeInfo = g.node(n.id)
    if (nodeInfo) {
      n.x = nodeInfo.x + offsetX
      n.y = nodeInfo.y + offsetY
    }
  })
  nodePositions.clear()
  nodes.forEach(n => nodePositions.set(n.id, { x: n.x, y: n.y }))
  return nodes
}

function layoutGeographic(nodes, edges, width, height) {
  if (!nodes.length) return nodes
  const cx = width / 2
  const cy = height / 2
  const guizhouZone = ['遵义', '土城', '茅台', '娄山关', '桐梓', '赤水']
  const sichuanZone = ['会理', '金沙江', '会东', '西昌', '叙永']
  const yunnanZone = ['昆明', '沾益', '曲靖']
  const crossingZone = ['太平渡', '二郎滩', '鲁班', '三元']
  const coreEvents = ['遵义会议', '土城战役', '一渡', '二渡', '三渡', '四渡', '南渡', '大捷', '四渡赤水']
  const guizhouNodes = [], sichuanNodes = [], yunnanNodes = [], crossingNodes = [], coreNodes = [], otherNodes = []
  nodes.forEach(n => {
    const name = n.name
    if (coreEvents.some(k => name.includes(k))) coreNodes.push(n)
    else if (guizhouZone.some(k => name.includes(k))) guizhouNodes.push(n)
    else if (sichuanZone.some(k => name.includes(k))) sichuanNodes.push(n)
    else if (yunnanZone.some(k => name.includes(k))) yunnanNodes.push(n)
    else if (crossingZone.some(k => name.includes(k))) crossingNodes.push(n)
    else otherNodes.push(n)
  })
  const placeRing = (arr, x, y, r) => {
    arr.forEach((node, i) => {
      const angle = (2 * Math.PI * i) / Math.max(arr.length, 1) - Math.PI / 2
      node.x = x + r * Math.cos(angle)
      node.y = y + r * Math.sin(angle)
    })
  }
  placeRing(coreNodes, cx, cy, height * 0.10)
  placeRing(guizhouNodes, cx - width * 0.28, cy - height * 0.20, height * 0.14)
  placeRing(sichuanNodes, cx + width * 0.28, cy + height * 0.20, height * 0.14)
  placeRing(yunnanNodes, cx + width * 0.28, cy - height * 0.20, height * 0.10)
  placeRing(crossingNodes, cx - width * 0.28, cy + height * 0.20, height * 0.10)
  placeRing(otherNodes, cx, cy, height * 0.38)
  nodePositions.clear()
  nodes.forEach(n => nodePositions.set(n.id, { x: n.x, y: n.y }))
  return nodes
}

function renderGraph() {
  if (!svgCanvas.value || !graphData.value.nodes.length) return
  const svg = svgCanvas.value
  svgEl = svg
  const width = svg.clientWidth || 900
  const height = svg.clientHeight || 700
  svg.innerHTML = ''
  let nodes = JSON.parse(JSON.stringify(graphData.value.nodes))
  if (layout.value === 'hierarchy') {
    nodes = layoutHierarchy(nodes, graphData.value.edges, width, height)
  } else {
    nodes = layoutGeographic(nodes, graphData.value.edges, width, height)
  }
  const nodeMap = new Map(nodes.map(n => [n.id, n]))
  const transformGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g')
  transformGroup.setAttribute('class', 'graph-transform')
  const labelGroups = new Map()
  graphData.value.edges.forEach((edge, i) => {
    const src = nodeMap.get(edge.source)
    const tgt = nodeMap.get(edge.target)
    if (!src || !tgt) return
    const key = `${edge.source}-${edge.target}`
    if (!labelGroups.has(key)) labelGroups.set(key, [])
    labelGroups.get(key).push({ edge, src, tgt, idx: labelGroups.get(key).length })
  })
  labelGroups.forEach(group => {
    group.forEach(({ edge, src, tgt, idx }) => {
      const mx = (src.x + tgt.x) / 2
      const my = (src.y + tgt.y) / 2
      const color = getEdgeColor(edge.relation)
      const dash = getEdgeDash(edge.relation)
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path')
      path.setAttribute('d', `M ${src.x} ${src.y} L ${tgt.x} ${tgt.y}`)
      path.setAttribute('fill', 'none')
      path.setAttribute('stroke', color)
      path.setAttribute('stroke-width', '1.5')
      path.setAttribute('opacity', '0.5')
      if (dash) path.setAttribute('stroke-dasharray', dash)
      transformGroup.appendChild(path)
      const bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect')
      const text = edge.relation || ''
      const tw = text.length * 6 + 6
      bg.setAttribute('x', mx - tw / 2)
      bg.setAttribute('y', my - 7)
      bg.setAttribute('width', tw)
      bg.setAttribute('height', 14)
      bg.setAttribute('rx', 2)
      bg.setAttribute('fill', 'white')
      bg.setAttribute('opacity', '0.9')
      transformGroup.appendChild(bg)
      const label = document.createElementNS('http://www.w3.org/2000/svg', 'text')
      label.setAttribute('x', mx)
      label.setAttribute('y', my + 3)
      label.setAttribute('text-anchor', 'middle')
      label.setAttribute('font-size', '9')
      label.setAttribute('fill', color)
      label.setAttribute('font-family', 'sans-serif')
      label.textContent = text
      transformGroup.appendChild(label)
    })
  })
  nodes.forEach(node => {
    const r = getNodeRadius(node)
    const imp = getNodeImportance(node)
    const color = getNodeColor(node.type)
    const isHovered = hoveredNodeId.value === node.id
    const g = document.createElementNS('http://www.w3.org/2000/svg', 'g')
    g.setAttribute('transform', `translate(${node.x}, ${node.y})`)
    g.style.cursor = 'pointer'
    if (imp >= 7) {
      const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle')
      ring.setAttribute('r', r + 4)
      ring.setAttribute('fill', 'none')
      ring.setAttribute('stroke', color)
      ring.setAttribute('stroke-width', '1.5')
      ring.setAttribute('stroke-dasharray', imp >= 9 ? '3,2' : 'none')
      ring.setAttribute('opacity', isHovered ? '0.8' : '0.4')
      g.appendChild(ring)
    }
    const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle')
    circle.setAttribute('r', r)
    circle.setAttribute('fill', color)
    circle.setAttribute('stroke', '#fff')
    circle.setAttribute('stroke-width', isHovered ? '3' : '2')
    g.appendChild(circle)
    const innerText = document.createElementNS('http://www.w3.org/2000/svg', 'text')
    innerText.setAttribute('text-anchor', 'middle')
    innerText.setAttribute('dy', '0.35em')
    innerText.setAttribute('font-size', r > 8 ? '9' : '7')
    innerText.setAttribute('fill', '#fff')
    innerText.setAttribute('font-weight', '600')
    innerText.setAttribute('font-family', 'sans-serif')
    const icons = { person: '人', event: '事', location: '地', troop: '部', document: '档' }
    innerText.textContent = icons[node.type] || '●'
    g.appendChild(innerText)
    const label = document.createElementNS('http://www.w3.org/2000/svg', 'text')
    label.setAttribute('class', 'node-label')
    label.setAttribute('text-anchor', 'middle')
    label.setAttribute('dy', r + 9)
    label.setAttribute('font-size', imp >= 8 ? '10' : '8')
    label.setAttribute('fill', imp >= 8 ? '#1a1a2e' : '#475569')
    label.setAttribute('font-weight', imp >= 8 ? '700' : '400')
    label.setAttribute('font-family', 'sans-serif')
    label.textContent = node.name.length > 7 ? node.name.slice(0, 6) + '…' : node.name
    g.appendChild(label)
    g.addEventListener('click', (e) => { e.stopPropagation(); selectedNode.value = node })
    g.addEventListener('mouseenter', () => { hoveredNodeId.value = node.id })
    g.addEventListener('mouseleave', () => { hoveredNodeId.value = null })
    transformGroup.appendChild(g)
  })
  svg.appendChild(transformGroup)
  transformEl = transformGroup
}

function onMouseDown(e) {
  if (e.button !== 0) return
  isDragging = true
  dragStart = { x: e.clientX, y: e.clientY }
}

function onMouseMove(e) {
  if (!isDragging) return
  const dx = e.clientX - dragStart.x
  const dy = e.clientY - dragStart.y
  dragStart = { x: e.clientX, y: e.clientY }
  if (transformEl) {
    const current = transformEl.style.transform || ''
    const match = current.match(/translate\(([-\d.]+)px,\s*([-\d.]+)px\)/)
    const tx = match ? parseFloat(match[1]) + dx : dx
    const ty = match ? parseFloat(match[2]) + dy : dy
    transformEl.style.transform = `translate(${tx}px, ${ty}px)`
  }
}

function onMouseUp() { isDragging = false }

function resetView() {
  if (transformEl) transformEl.style.transform = 'translate(0px, 0px)'
}

function getNodeTypeName(type) {
  const names = { person: '人物', location: '地点', event: '事件', troop: '部队', document: '档案' }
  return names[type] || '未知'
}

function updateFilters() {
  nodePositions.clear()
  if (graphLoadedData.value) renderGraph()
}

function setLayout(newLayout) {
  layout.value = newLayout
  nodePositions.clear()
  resetView()
  if (graphLoadedData.value) renderGraph()
}

onMounted(() => {
  loadGraphData()
})
</script>

<style scoped>
.graph-view { padding: var(--space-md); height: 100%; display: flex; flex-direction: column; }
.page-header { background: linear-gradient(135deg, var(--secondary-dark) 0%, var(--secondary) 100%); border-radius: var(--radius-md); padding: var(--space-md) var(--space-lg); margin-bottom: var(--space-md); color: var(--text-inverse); flex-shrink: 0; }
.page-title { font-family: var(--font-serif); font-size: var(--text-lg); display: flex; align-items: center; gap: var(--space-xs); margin: 0 0 var(--space-xs) 0; }
.page-desc { font-size: var(--text-sm); color: rgba(255, 255, 255, 0.8); margin: 0; }
.graph-container { display: flex; gap: var(--space-md); flex: 1; min-height: 0; overflow: hidden; }
.graph-sidebar { width: 200px; flex-shrink: 0; background: var(--bg-card); border-radius: var(--radius-md); padding: var(--space-md); box-shadow: var(--shadow-card); border: 1px solid var(--border-light); overflow-y: auto; }
.filter-section { margin-bottom: var(--space-md); }
.filter-section:last-child { margin-bottom: 0; }
.filter-title { font-size: var(--text-xs); font-weight: 600; color: var(--text-secondary); margin: 0 0 var(--space-sm) 0; }
.filter-list { display: flex; flex-direction: column; gap: var(--space-xs); }
.filter-item { display: flex; align-items: center; gap: var(--space-xs); cursor: pointer; font-size: var(--text-xs); }
.filter-item input { cursor: pointer; }
.filter-icon { font-size: 14px; }
.filter-dot { width: 8px; height: 8px; border-radius: 50%; }
.filter-dot.red { background: var(--primary); }
.filter-dot.blue { background: var(--secondary); }
.layout-buttons { display: flex; gap: var(--space-xs); }
.layout-btn { flex: 1; padding: var(--space-xs) var(--space-sm); background: var(--bg-secondary); border: 1px solid var(--border-light); border-radius: var(--radius-sm); font-size: var(--text-xs); cursor: pointer; transition: all var(--transition-fast); }
.layout-btn:hover { background: var(--bg-tertiary); }
.layout-btn.active { background: var(--secondary); color: var(--text-inverse); border-color: var(--secondary); }
.graph-main { flex: 1; background: var(--bg-card); border-radius: var(--radius-md); box-shadow: var(--shadow-card); border: 1px solid var(--border-light); position: relative; overflow: hidden; display: flex; flex-direction: column; min-width: 0; }
.graph-canvas { flex: 1; min-height: 0; position: relative; overflow: hidden; cursor: grab; }
.graph-placeholder { position: absolute; top: 0; left: 0; right: 0; bottom: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; color: var(--text-secondary); z-index: 1; }
.placeholder-icon { font-size: 48px; margin-bottom: var(--space-sm); opacity: 0.5; }
.placeholder-text { font-size: var(--text-sm); }
.graph-svg { width: 100%; height: 100%; }
.graph-svg .graph-transform { transition: transform 0.05s; }
.graph-legend { position: absolute; bottom: var(--space-sm); left: var(--space-sm); background: rgba(255, 255, 255, 0.95); padding: var(--space-xs) var(--space-sm); border-radius: var(--radius-sm); box-shadow: var(--shadow-md); display: flex; gap: var(--space-sm); z-index: 2; }
.zoom-controls { position: absolute; bottom: var(--space-sm); right: var(--space-sm); display: flex; align-items: center; gap: 4px; background: rgba(255, 255, 255, 0.95); padding: 4px 8px; border-radius: var(--radius-sm); box-shadow: var(--shadow-md); z-index: 3; }
.zoom-btn { width: 28px; height: 28px; border: none; background: var(--bg-secondary); border-radius: var(--radius-sm); cursor: pointer; font-size: 16px; color: var(--text-primary); display: flex; align-items: center; justify-content: center; transition: background var(--transition-fast); }
.zoom-btn:hover { background: var(--secondary); color: white; }
.legend-item { display: flex; align-items: center; gap: var(--space-xs); font-size: var(--text-xs); color: var(--text-secondary); }
.legend-marker { width: 10px; height: 10px; border-radius: 50%; }
.legend-marker.person { background: #e74c3c; }
.legend-marker.location { background: #3498db; }
.legend-marker.event { background: #f39c12; }
.legend-marker.troop { background: #9b59b6; }
.legend-marker.document { background: #27ae60; }
.node-detail-panel { width: 260px; flex-shrink: 0; background: var(--bg-card); border-radius: var(--radius-md); box-shadow: var(--shadow-card); border: 1px solid var(--border-light); overflow: hidden; display: flex; flex-direction: column; }
.panel-header { display: flex; justify-content: space-between; align-items: center; padding: var(--space-sm) var(--space-md); background: var(--bg-secondary); border-bottom: 1px solid var(--border-light); }
.panel-header h4 { margin: 0; font-family: var(--font-serif); color: var(--primary); font-size: var(--text-sm); }
.close-btn { width: 24px; height: 24px; display: flex; align-items: center; justify-content: center; background: transparent; border: none; border-radius: var(--radius-sm); font-size: 18px; color: var(--text-secondary); cursor: pointer; }
.close-btn:hover { background: var(--danger); color: var(--text-inverse); }
.panel-content { padding: var(--space-md); overflow-y: auto; flex: 1; }
.detail-item { display: flex; flex-direction: column; gap: var(--space-xs); margin-bottom: var(--space-sm); }
.detail-label { font-size: var(--text-xs); color: var(--text-secondary); }
.detail-value { font-size: var(--text-xs); color: var(--text-primary); }
.detail-value.red { color: var(--primary); }
.detail-value.blue { color: var(--secondary); }
.quintuple-panel { width: 340px; flex-shrink: 0; background: var(--bg-card); border-radius: var(--radius-md); box-shadow: var(--shadow-card); border: 1px solid var(--border-light); display: flex; flex-direction: column; max-height: 100%; overflow: hidden; }
.quintuple-header { padding: var(--space-md); border-bottom: 1px solid var(--border-light); display: flex; align-items: center; justify-content: space-between; flex-shrink: 0; }
.quintuple-header h4 { margin: 0; font-size: var(--text-sm); }
.quintuple-count { font-size: var(--text-xs); color: var(--text-secondary); background: var(--bg-secondary); padding: 2px 8px; border-radius: 10px; }
.quintuple-list { flex: 1; overflow-y: auto; padding: var(--space-sm); }
.quintuple-item { background: var(--bg-secondary); border-radius: var(--radius-sm); padding: var(--space-sm); margin-bottom: var(--space-xs); border-left: 3px solid var(--secondary); }
.quintuple-content { font-size: var(--text-xs); line-height: 1.6; display: flex; flex-wrap: wrap; align-items: center; gap: 4px; }
.quintuple-subject { color: var(--primary); font-weight: 600; }
.quintuple-predicate { background: var(--secondary); color: var(--text-inverse); padding: 1px 6px; border-radius: 3px; font-size: 10px; font-weight: 600; }
.quintuple-object { color: var(--info); }
.quintuple-meta { display: flex; align-items: center; gap: var(--space-sm); margin-top: var(--space-xs); font-size: 10px; }
.evidence-badge { padding: 1px 6px; border-radius: 3px; font-weight: 600; }
.ev-a { background: #d4edda; color: #155724; }
.ev-b { background: #cce5ff; color: #004085; }
.ev-c { background: #fff3cd; color: #856404; }
.ev-d { background: #e2e3e5; color: #383d41; }
.ev-e { background: #f8d7da; color: #721c24; }
.confidence { color: var(--text-secondary); }
@media (max-width: 1200px) {
  .graph-container { flex-direction: column; }
  .graph-sidebar { width: 100%; }
  .node-detail-panel { width: 100%; }
  .quintuple-panel { width: 100%; max-height: 300px; }
}
</style>
