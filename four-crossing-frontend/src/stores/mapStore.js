import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useMapStore = defineStore('map', () => {
  const locations = ref([])
  const routes = ref({})
  const activeRoute = ref(null)
  const selectedNode = ref(null)
  const hoveredNode = ref(null)
  const mapCenter = ref([27.8, 106.0])
  const mapZoom = ref(7)
  const isLoading = ref(false)

  const locationsByType = computed(() => {
    const grouped = {
      crossing: [],
      battle: [],
      meeting: [],
      strategic: [],
      other: []
    }
    locations.value.forEach(loc => {
      const type = loc.type || 'other'
      if (grouped[type]) {
        grouped[type].push(loc)
      } else {
        grouped.other.push(loc)
      }
    })
    return grouped
  })

  function setLocations(newLocations) {
    locations.value = newLocations
  }

  function setRoutes(newRoutes) {
    routes.value = newRoutes
  }

  function setActiveRoute(routeId) {
    activeRoute.value = routeId
  }

  function selectNode(node) {
    selectedNode.value = node
  }

  function hoverNode(node) {
    hoveredNode.value = node
  }

  function clearHover() {
    hoveredNode.value = null
  }

  function clearSelection() {
    selectedNode.value = null
  }

  function setMapView(center, zoom) {
    mapCenter.value = center
    mapZoom.value = zoom
  }

  function setLoading(loading) {
    isLoading.value = loading
  }

  return {
    locations,
    routes,
    activeRoute,
    selectedNode,
    hoveredNode,
    mapCenter,
    mapZoom,
    isLoading,
    locationsByType,
    setLocations,
    setRoutes,
    setActiveRoute,
    selectNode,
    hoverNode,
    clearHover,
    clearSelection,
    setMapView,
    setLoading
  }
})
