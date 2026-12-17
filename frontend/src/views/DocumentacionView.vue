<template>
  <p class="text-overline text-primary mb-0">Fuentes</p>
  <h1 class="text-h5 font-weight-bold mb-4">Documentación</h1>
  <SinSistema>
    <v-text-field v-model="filtro" prepend-inner-icon="mdi-filter-outline" label="Filtrar" class="mb-2" hide-details clearable />
    <v-progress-linear v-if="cargando" indeterminate color="primary" />
    <v-alert v-else-if="!filtrados.length" type="info" variant="tonal" class="mt-3">No hay documentos para mostrar.</v-alert>
    <v-row class="mt-1">
      <v-col v-for="d in filtrados" :key="d.nombre" cols="12" md="6">
        <v-card class="pa-4 h-100" hover @click="visor.abrir(d.nombre)">
          <div class="d-flex ga-3">
            <v-avatar color="success" variant="tonal" rounded="lg"><v-icon icon="mdi-file-document-outline" /></v-avatar>
            <div class="flex-grow-1">
              <div class="font-weight-bold">{{ d.nombre }} <v-chip size="x-small" variant="tonal" class="ml-1">{{ d.tipo }}</v-chip></div>
              <div class="text-body-2 text-medium-emphasis my-1">{{ d.descripcion }}</div>
              <div class="text-caption">Secciones: {{ d.secciones.slice(0, 8).join(' · ') }}<span v-if="d.secciones.length > 8"> …</span></div>
            </div>
          </div>
        </v-card>
      </v-col>
    </v-row>
  </SinSistema>
  <VisorArchivo ref="visor" />
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import api from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'
import SinSistema from '@/components/SinSistema.vue'
import VisorArchivo from '@/components/VisorArchivo.vue'

const sistemas = useSistemasStore()
const documentos = ref([])
const filtro = ref('')
const cargando = ref(false)
const visor = ref(null)
const filtrados = computed(() => documentos.value.filter((d) => !filtro.value || d.nombre.toLowerCase().includes(filtro.value.toLowerCase())))

watch(() => sistemas.actual?.estado === 'listo' && sistemas.actualId, async (listo) => {
  documentos.value = []
  if (!listo) return
  cargando.value = true
  try {
    documentos.value = (await api.get(`/sistemas/${sistemas.actualId}/documentos`)).data
  } finally {
    cargando.value = false
  }
}, { immediate: true })
</script>
