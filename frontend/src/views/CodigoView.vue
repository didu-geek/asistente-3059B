<template>
  <p class="text-overline text-primary mb-0">Fuentes</p>
  <h1 class="text-h5 font-weight-bold mb-4">Código fuente</h1>
  <SinSistema>
    <v-card>
      <v-data-table :headers="columnas" :items="archivos" :search="filtro" :loading="cargando" items-per-page="25"
                    hover @click:row="(_, { item }) => visor.abrir(item.nombre)">
        <template #top>
          <v-text-field v-model="filtro" prepend-inner-icon="mdi-filter-outline" label="Buscar archivo, clase o namespace"
                        class="ma-3" hide-details clearable />
        </template>
        <template #item.lenguaje="{ value }">
          <v-chip size="x-small" :color="value === 'PHP' ? 'deep-purple' : 'primary'" variant="tonal">{{ value }}</v-chip>
        </template>
        <template #item.clases="{ value }">{{ value.join(', ') || '—' }}</template>
        <template #item.metodos="{ value }">{{ value.length }}</template>
        <template #item.responsabilidad="{ value }">
          <span class="text-medium-emphasis">{{ value || 'Sin comentario de documentación' }}</span>
        </template>
      </v-data-table>
    </v-card>
  </SinSistema>
  <VisorArchivo ref="visor" />
</template>

<script setup>
import { ref, watch } from 'vue'
import api from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'
import SinSistema from '@/components/SinSistema.vue'
import VisorArchivo from '@/components/VisorArchivo.vue'

const sistemas = useSistemasStore()
const archivos = ref([])
const filtro = ref('')
const cargando = ref(false)
const visor = ref(null)
const columnas = [
  { title: 'Archivo', key: 'nombre' },
  { title: 'Lenguaje', key: 'lenguaje', width: 100 },
  { title: 'Namespace', key: 'espacio' },
  { title: 'Clases', key: 'clases' },
  { title: 'Métodos', key: 'metodos', width: 90 },
  { title: 'Responsabilidad', key: 'responsabilidad' },
]

watch(() => sistemas.actual?.estado === 'listo' && sistemas.actualId, async (listo) => {
  archivos.value = []
  if (!listo) return
  cargando.value = true
  try {
    archivos.value = (await api.get(`/sistemas/${sistemas.actualId}/codigo`)).data
  } finally {
    cargando.value = false
  }
}, { immediate: true })
</script>
