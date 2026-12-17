<template>
  <v-dialog v-model="abierto" max-width="1000" scrollable>
    <v-card>
      <v-card-title class="d-flex align-center">
        <v-icon icon="mdi-file-code-outline" class="mr-2" />
        <span class="text-body-1 font-weight-bold">{{ ruta }}</span>
        <v-spacer />
        <v-btn icon="mdi-close" variant="text" @click="abierto = false" />
      </v-card-title>
      <v-divider />
      <v-card-text class="pa-0">
        <v-progress-linear v-if="cargando" indeterminate color="primary" />
        <v-alert v-else-if="error" type="error" variant="tonal" class="ma-4">{{ error }}</v-alert>
        <pre v-else class="codigo"><span v-for="(linea, i) in lineas" :key="i" :class="{ resaltada: i + 1 >= desde && i + 1 <= hasta }"><i>{{ i + 1 }}</i>{{ linea }}
</span></pre>
      </v-card-text>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue'
import api, { mensajeError } from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'

const sistemas = useSistemasStore()
const abierto = ref(false)
const ruta = ref('')
const contenido = ref('')
const desde = ref(0)
const hasta = ref(0)
const cargando = ref(false)
const error = ref('')
const lineas = computed(() => contenido.value.split('\n'))

async function abrir(archivo, inicio = 0, fin = 0) {
  ruta.value = archivo
  desde.value = inicio
  hasta.value = fin
  abierto.value = true
  cargando.value = true
  error.value = ''
  try {
    const { data } = await api.get(`/sistemas/${sistemas.actualId}/archivo`, { params: { ruta: archivo } })
    contenido.value = data.contenido
    await nextTick()
    document.querySelector('.resaltada')?.scrollIntoView({ block: 'center' })
  } catch (e) {
    error.value = mensajeError(e)
  } finally {
    cargando.value = false
  }
}

defineExpose({ abrir })
</script>

<style scoped>
.codigo { background: #0f1629; color: #d7e0f5; padding: 14px; font-size: 12.5px; margin: 0; min-height: 200px; }
.codigo i { display: inline-block; width: 44px; color: #5d6b8f; font-style: normal; user-select: none; }
.resaltada { background: rgba(59, 108, 246, 0.28); display: inline-block; width: 100%; }
</style>
