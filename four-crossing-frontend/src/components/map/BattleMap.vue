<template>
  <div class="battle-map" ref="mapContainer">
    <div class="map-loading" v-if="isLoading">
      <div class="loading-spinner"></div>
      <span>加载地图中...</span>
    </div>
    <div class="map-placeholder" v-if="!isLoading && !mapInstance">
      <div class="placeholder-content">
        <div class="placeholder-icon">🗺️</div>
        <div class="placeholder-text">战役地图</div>
      </div>
    </div>
    <div class="map-legend">
      <div class="legend-item">
        <span class="legend-marker crossing"></span>
        <span>渡口</span>
      </div>
      <div class="legend-item">
        <span class="legend-marker battle"></span>
        <span>战场</span>
      </div>
      <div class="legend-item">
        <span class="legend-marker meeting"></span>
        <span>会议</span>
      </div>
      <div class="legend-divider"></div>
      <div class="legend-item" :class="{ dimmed: !showRedRoute }">
        <span class="legend-line red"></span>
        <span>红军路线</span>
      </div>
      <div class="legend-item" :class="{ dimmed: !showBlueRoute }">
        <span class="legend-line blue"></span>
        <span>国军路线</span>
      </div>
    </div>
    <div class="time-indicator" v-if="currentPhaseName">
      <span class="phase-time">{{ currentPhaseTime }}</span>
      {{ currentPhaseName }}
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, computed, nextTick } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const props = defineProps({
  selectedNode: { type: Object, default: null },
  currentIndex: { type: Number, default: -1 },
  showRedRoute: { type: Boolean, default: true },
  showBlueRoute: { type: Boolean, default: false }
})

const emit = defineEmits(['node-click'])

const mapContainer = ref(null)
const mapInstance = ref(null)
const isLoading = ref(true)

// ========== 节点数据 ==========
const mapNodes = [
  // 会议
  { id: 'zunyi', name: '遵义', lng: 106.9, lat: 27.7, type: 'meeting', desc: '黔北重镇，遵义会议召开地', phases: [0] },
  { id: 'gouba', name: '苟坝', lng: 106.58, lat: 27.72, type: 'meeting', desc: '苟坝会议召开地', phases: [6] },
  
  // 战场
  { id: 'tucheng', name: '土城', lng: 105.8, lat: 28.1, type: 'battle', desc: '土城战役发生地，青杠坡战斗', phases: [1] },
  { id: 'loushan', name: '娄山关', lng: 106.78, lat: 28.0, type: 'battle', desc: '娄山关战役，大捷', phases: [4] },
  
  // 渡口
  { id: 'yuanhou', name: '元厚', lng: 105.7, lat: 28.0, type: 'crossing', desc: '一渡渡口之一', phases: [2] },
  { id: 'taipingdu', name: '太平渡', lng: 105.9, lat: 28.2, type: 'crossing', desc: '二渡、四渡重要渡口', phases: [3, 7] },
  { id: 'erlangtan', name: '二郎滩', lng: 105.75, lat: 28.1, type: 'crossing', desc: '二渡、四渡渡口', phases: [3, 7] },
  { id: 'maotai', name: '茅台', lng: 106.4, lat: 27.8, type: 'crossing', desc: '三渡渡口', phases: [6] },
  
  // 战略点
  { id: 'zhaxi', name: '扎西(威信)', lng: 105.05, lat: 27.44, type: 'strategic', desc: '红军集结地', phases: [2] },
  { id: 'gulin', name: '古蔺', lng: 105.8, lat: 27.5, type: 'strategic', desc: '三渡后活动区域', phases: [6] },
  { id: 'wujiang', name: '乌江', lng: 106.8, lat: 26.8, type: 'strategic', desc: '南渡乌江地点', phases: [8] },
  { id: 'guiyang', name: '贵阳', lng: 106.7, lat: 26.6, type: 'strategic', desc: '红军佯攻目标', phases: [8] }
]

// ========== 时间段定义 ==========
const phases = [
  { name: '遵义会议', time: '1935.01.15', start: '1935-01-15', end: '1935-01-27' },
  { name: '土城战役', time: '1935.01.28', start: '1935-01-28', end: '1935-01-29' },
  { name: '一渡赤水', time: '1935.01.29', start: '1935-01-29', end: '1935-02-17' },
  { name: '二渡赤水', time: '1935.02.18', start: '1935-02-18', end: '1935-02-24' },
  { name: '娄山关战役', time: '1935.02.25', start: '1935-02-25', end: '1935-02-27' },
  { name: '再占遵义', time: '1935.02.28', start: '1935-02-28', end: '1935-03-15' },
  { name: '三渡赤水', time: '1935.03.16', start: '1935-03-16', end: '1935-03-20' },
  { name: '四渡赤水', time: '1935.03.21', start: '1935-03-21', end: '1935-03-28' },
  { name: '南渡乌江', time: '1935.03.29', start: '1935-03-29', end: '1935-04-10' }
]

// ========== 红军路线（准确） ==========
// 基于《四渡赤水纪念馆》渡口数据和各电报
const redRoutes = {
  1: [ // 一渡赤水：土城/元厚 → 西渡 → 扎西
    { coords: [[28.1, 105.8], [28.0, 105.7], [27.7, 105.4], [27.5, 105.2], [27.44, 105.05]], label: '一渡：土城→扎西' }
  ],
  2: [ // 二渡赤水：太平渡/二郎滩 → 东渡 → 娄山关 → 遵义
    { coords: [[27.44, 105.05], [27.5, 105.5], [27.7, 105.8], [27.9, 106.3], [28.0, 106.78], [27.7, 106.9]], label: '二渡：太平渡→遵义' }
  ],
  3: [ // 三渡赤水：茅台 → 西渡 → 古蔺
    { coords: [[27.7, 106.9], [27.5, 106.6], [27.5, 106.4], [27.8, 106.4], [27.6, 106.0], [27.5, 105.8]], label: '三渡：茅台→川南' }
  ],
  4: [ // 四渡赤水：古蔺 → 东渡 → 南下
    { coords: [[27.5, 105.8], [27.8, 105.9], [28.0, 105.9], [28.2, 105.9], [27.8, 106.2], [27.2, 106.5]], label: '四渡：太平渡→乌江' }
  ],
  5: [ // 南渡乌江
    { coords: [[27.2, 106.5], [26.8, 106.8], [26.6, 106.7]], label: '南渡乌江→贵阳方向' }
  ]
}

// ========== 国军路线 ==========
// 基于《国民党军追堵红军长征档案史料选编》
const blueRoutes = {
  central: [ // 中央军追击
    { coords: [[26.6, 106.7], [27.0, 106.8], [27.7, 106.9]], label: '中央军：贵阳→遵义' },
    { coords: [[27.7, 106.9], [27.5, 106.5], [27.5, 106.0]], label: '中央军：遵义→川南' }
  ],
  sichuan: [ // 川军
    { coords: [[29.5, 106.5], [28.5, 106.2], [28.1, 105.8]], label: '川军：重庆→赤水' }
  ],
  guiyang: [ // 滇军
    { coords: [[25.0, 102.7], [26.0, 104.0], [26.5, 105.0], [26.6, 106.7]], label: '滇军：昆明→贵阳' }
  ]
}

const currentPhaseName = computed(() => {
  if (props.currentIndex >= 0 && props.currentIndex < phases.length) {
    return phases[props.currentIndex].name
  }
  return null
})

const currentPhaseTime = computed(() => {
  if (props.currentIndex >= 0 && props.currentIndex < phases.length) {
    return phases[props.currentIndex].time
  }
  return ''
})

let markers = []
let routeLayers = { red: [], blue: [] }

function initMap() {
  if (!mapContainer.value) return

  // 确保容器有尺寸
  const container = mapContainer.value
  container.style.width = '100%'
  container.style.height = '450px'
  container.style.position = 'relative'

  mapInstance.value = L.map(container, {
    center: [27.5, 105.8],
    zoom: 7,
    minZoom: 5,
    maxZoom: 12,
    zoomControl: true
  })

  L.tileLayer('https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}', {
    subdomains: '1234',
    maxZoom: 18,
    attribution: '© 高德地图'
  }).addTo(mapInstance.value)

  addAllNodes()
  addRoutes()

  // 降低缩放按钮的 z-index，避免遮挡导航栏
  setTimeout(() => {
    const zoomControl = container.querySelector('.leaflet-control-zoom')
    if (zoomControl) {
      zoomControl.style.zIndex = '299'
    }
  }, 100)

  // 延迟修正地图尺寸并重置视图
  nextTick(() => {
    setTimeout(() => {
      if (mapInstance.value) {
        mapInstance.value.invalidateSize({ panConstraint: false })
        // 重置视图确保地图居中
        mapInstance.value.setView([27.5, 105.8], 7, { animate: false })
      }
    }, 200)
  })

  isLoading.value = false
}

function createNodeIcon(type, isDimmed = false) {
  const icons = {
    crossing: '🚣',
    battle: '⚔️',
    meeting: '📍',
    strategic: '⭐'
  }
  
  return L.divIcon({
    className: `map-node-icon ${type} ${isDimmed ? 'dimmed' : ''}`,
    html: `<div class="node-marker ${type} ${isDimmed ? 'dimmed' : ''}">${icons[type] || ''}</div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 16]
  })
}

function addAllNodes() {
  markers = []
  
  mapNodes.forEach(node => {
    const marker = L.marker([node.lat, node.lng], {
      icon: createNodeIcon(node.type, false)
    })
    
    marker.bindPopup(`
      <div class="node-popup">
        <h4>${node.name}</h4>
        <p>${node.desc}</p>
        <p class="node-type">类型：${getTypeName(node.type)}</p>
      </div>
    `)
    
    marker.on('click', () => {
      emit('node-click', node)
    })
    
    marker.addTo(mapInstance.value)
    markers.push({ ...node, marker })
  })
}

function addRoutes() {
  clearRoutes()
  
  // 红军路线
  if (props.showRedRoute) {
    Object.values(redRoutes).flat().forEach(route => {
      const polyline = L.polyline(route.coords, {
        color: '#c41e3a',
        weight: 5,
        opacity: 0.9,
        dashArray: '15, 8'
      })
      polyline.bindPopup(`<b>红军路线</b><br>${route.label}`)
      polyline.addTo(mapInstance.value)
      routeLayers.red.push(polyline)
    })
  }
  
  // 国军路线
  if (props.showBlueRoute) {
    Object.entries(blueRoutes).forEach(([type, routes]) => {
      routes.forEach(route => {
        const polyline = L.polyline(route.coords, {
          color: '#1a237e',
          weight: 4,
          opacity: 0.7,
          dashArray: '8, 8'
        })
        polyline.bindPopup(`<b>国军${type === 'central' ? '中央军' : type === 'sichuan' ? '川军' : '滇军'}</b><br>${route.label}`)
        polyline.addTo(mapInstance.value)
        routeLayers.blue.push(polyline)
      })
    })
  }
}

function clearRoutes() {
  routeLayers.red.forEach(layer => layer.remove())
  routeLayers.blue.forEach(layer => layer.remove())
  routeLayers = { red: [], blue: [] }
}

function updateNodeVisibility() {
  const phase = props.currentIndex
  
  markers.forEach(markerData => {
    const isInPhase = phase < 0 || markerData.phases.includes(phase)
    markerData.marker.setIcon(createNodeIcon(markerData.type, !isInPhase))
    markerData.marker.setOpacity(isInPhase ? 1 : 0.3)
  })
}

function focusOnPhase(phaseIndex) {
  if (!mapInstance.value) return
  
  const phaseCenters = {
    0: [27.7, 106.9],   // 遵义
    1: [28.1, 105.8],   // 土城
    2: [27.6, 105.5],   // 一渡（扎西方向）
    3: [27.9, 106.5],   // 二渡（娄山关）
    4: [28.0, 106.78],  // 娄山关
    5: [27.7, 106.9],   // 再占遵义
    6: [27.5, 106.0],   // 三渡（茅台/古蔺）
    7: [27.8, 105.8],   // 四渡
    8: [26.9, 106.5]    // 乌江
  }
  
  const center = phaseCenters[phaseIndex] || [27.5, 105.8]
  mapInstance.value.setView(center, phaseIndex === 0 ? 8 : 7, { animate: true })
}

function highlightNode(nodeId) {
  const markerData = markers.find(m => m.id === nodeId)
  if (markerData && mapInstance.value) {
    markerData.marker.openPopup()
    mapInstance.value.panTo([markerData.lat, markerData.lng], { animate: true })
  }
}

function getTypeName(type) {
  const names = { crossing: '渡口', battle: '战场', meeting: '会议', strategic: '战略点' }
  return names[type] || '未知'
}

// Watchers
watch(() => props.selectedNode, (newNode) => {
  if (newNode && mapInstance.value) highlightNode(newNode.id)
})

watch(() => props.currentIndex, (newIndex) => {
  if (mapInstance.value) {
    updateNodeVisibility()
    focusOnPhase(newIndex)
  }
})

watch(() => props.showRedRoute, () => {
  if (mapInstance.value) addRoutes()
})

watch(() => props.showBlueRoute, () => {
  if (mapInstance.value) addRoutes()
})

onMounted(() => {
  // 等待容器渲染完成
  const waitForContainer = () => {
    if (mapContainer.value && mapContainer.value.offsetWidth > 0) {
      initMap()
    } else {
      setTimeout(waitForContainer, 50)
    }
  }
  waitForContainer()
})
onUnmounted(() => {
  if (mapInstance.value) {
    mapInstance.value.remove()
    mapInstance.value = null
  }
})
</script>

<style scoped>
.battle-map {
  width: 100%;
  height: 450px;
  min-height: 450px;
  background: transparent;
  border-radius: var(--radius-md);
  position: relative;
  overflow: hidden;
  display: block;
}

.battle-map :deep(.leaflet-container) {
  width: 100% !important;
  height: 100% !important;
  min-height: 450px !important;
  background: #EBE8E0 !important;
  position: absolute !important;
  top: 0 !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
  z-index: auto !important;
}

.battle-map :deep(.leaflet-map-pane) {
  position: absolute !important;
  top: 0 !important;
  left: 0 !important;
  z-index: auto !important;
}

.battle-map :deep(.leaflet-control-container) {
  position: absolute !important;
  top: 0 !important;
  left: 0 !important;
  z-index: auto !important;
}

.map-loading {
  position: absolute;
  top: 0; left: 0; right: 0; bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-md);
  background: var(--bg-tertiary);
  z-index: auto;
}

.loading-spinner {
  width: 40px; height: 40px;
  border: 3px solid var(--border-light);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }

.map-placeholder {
  position: absolute;
  top: 0; left: 0; right: 0; bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.placeholder-content { text-align: center; color: var(--text-secondary); }
.placeholder-icon { font-size: 64px; margin-bottom: var(--space-md); opacity: 0.5; }

.map-legend {
  position: absolute;
  bottom: var(--space-md);
  left: var(--space-md);
  background: var(--bg-card);
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-sm);
  z-index: auto;
}

.legend-item { display: flex; align-items: center; gap: var(--space-xs); font-size: var(--text-xs); color: var(--text-secondary); }
.legend-item.dimmed { opacity: 0.4; }
.legend-divider { width: 1px; height: 16px; background: var(--border-medium); }

.legend-marker {
  width: 14px; height: 14px;
  border-radius: 50%;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0,0,0,0.3);
}
.legend-marker.crossing { background: #1a237e; }
.legend-marker.battle { background: #c41e3a; }
.legend-marker.meeting { background: #d4af37; }
.legend-marker.strategic { background: #8b0000; }

.legend-line { width: 24px; height: 4px; border-radius: 2px; }
.legend-line.red { background: #c41e3a; }
.legend-line.blue { background: #1a237e; }

.time-indicator {
  position: absolute;
  top: var(--space-md);
  left: 50%;
  transform: translateX(-50%);
  background: rgba(0, 0, 0, 0.85);
  color: white;
  padding: var(--space-sm) var(--space-lg);
  border-radius: var(--radius-full);
  font-size: var(--text-sm);
  font-weight: 500;
  z-index: auto;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.phase-time {
  color: #d4af37;
  font-family: var(--font-serif);
}
</style>

<style>
.map-node-icon { background: none !important; border: none !important; }

.node-marker {
  width: 32px; height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.3);
  cursor: pointer;
  transition: transform 0.2s, opacity 0.3s;
  font-size: 16px;
  border: 2px solid white;
}

.node-marker:hover { transform: scale(1.2); }
.node-marker.dimmed { opacity: 0.25; filter: grayscale(0.7); }
.node-marker.crossing { background: #1a237e; }
.node-marker.battle { background: #c41e3a; }
.node-marker.meeting { background: #d4af37; }
.node-marker.strategic { background: #8b0000; }

.node-popup h4 {
  font-family: var(--font-serif, serif);
  font-size: 15px;
  margin: 0 0 6px 0;
  color: #c41e3a;
}

.node-popup p { margin: 3px 0; font-size: 12px; }
.node-popup .node-type { color: #888; font-size: 11px; }

.leaflet-popup-content-wrapper { border-radius: 8px; }
.leaflet-popup-content { margin: 10px 14px; }

.battle-map :deep(.leaflet-control-zoom) {
  z-index: 299 !important;
}

.battle-map :deep(.leaflet-control) {
  z-index: 299 !important;
}
</style>
