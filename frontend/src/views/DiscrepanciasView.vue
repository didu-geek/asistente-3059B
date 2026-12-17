<template>
  <p class="text-overline text-primary mb-0">Experimental</p>
  <h1 class="text-h5 font-weight-bold mb-1">Discrepancias código ↔ documentación</h1>
  <p class="text-body-2 text-medium-emphasis mb-4">
    El asistente solo señala evidencia. La decisión de cambiar el código o la documentación es tuya.
  </p>
  <SinSistema>
    <v-progress-linear v-if="cargando" indeterminate color="primary" />
    <template v-if="datos">
      <div class="d-flex flex-wrap ga-3 mb-4">
        <v-card v-for="e in estados" :key="e.clave" class="pa-4" width="170" :class="{ 'borde-activo': filtro === e.clave }"
                hover @click="filtro = filtro === e.clave ? null : e.clave">
          <div class="text-h4 font-weight-bold" :class="`text-${e.color}`">{{ datos.resumen[e.clave] }}</div>
          <div class="text-caption">{{ e.texto }}</div>
        </v-card>
      </div>
      <v-card v-for="(h, i) in visibles" :key="i" class="mb-3 pa-4 hallazgo" :style="{ borderLeftColor: color(h.estado) }">
        <v-chip size="x-small" variant="tonal" :color="estados.find((e) => e.clave === h.estado).color" class="mr-2">{{ h.estado }}</v-chip>
        <span>{{ h.detalle }}</span>
        <div class="text-caption text-medium-emphasis mt-1">
          <span v-if="h.documento"><v-icon size="x-small" icon="mdi-file-document-outline" /> {{ h.documento }}</span>
          <span v-if="h.codigo" class="ml-3"><v-icon size="x-small" icon="mdi-code-braces" /> {{ h.codigo }}</span>
        </div>
      </v-card>
      <p class="text-caption text-medium-emphasis">{{ datos.nota }}</p>
    </template>
  </SinSistema>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import api from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'
import SinSistema from '@/components/SinSistema.vue'

const sistemas = useSistemasStore()
const datos = ref(null)
const filtro = ref(null)
const cargando = ref(false)
const estados = [
  { clave: 'coincide', texto: 'coincide', color: 'success' },
  { clave: 'difiere', texto: 'difiere', color: 'error' },
  { clave: 'sin documentar', texto: 'sin documentar', color: 'warning' },
]
const colores = { coincide: '#1f9d55', difiere: '#d64545', 'sin documentar': '#c98a0b' }
const color = (estado) => colores[estado]
const visibles = computed(() => datos.value.hallazgos.filter((h) => !filtro.value || h.estado === filtro.value))

watch(() => sistemas.actual?.estado === 'listo' && sistemas.actualId, async (listo) => {
  datos.value = null
  if (!listo) return
  cargando.value = true
  try {
    datos.value = (await api.get(`/sistemas/${sistemas.actualId}/discrepancias`)).data
  } finally {
    cargando.value = false
  }
}, { immediate: true })
</script>

<style scoped>
.hallazgo { border-left-width: 4px !important; }
.borde-activo { border-color: rgb(var(--v-theme-primary)) !important; }
</style>
