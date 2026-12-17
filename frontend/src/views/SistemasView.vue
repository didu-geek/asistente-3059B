<template>
  <div class="d-flex align-center mb-4">
    <div>
      <p class="text-overline text-primary mb-0">Configuración</p>
      <h1 class="text-h5 font-weight-bold">Sistemas</h1>
    </div>
    <v-spacer />
    <v-btn color="primary" prepend-icon="mdi-plus" to="/sistemas/nuevo">Nuevo sistema</v-btn>
  </div>

  <v-alert v-if="error" type="error" variant="tonal" closable class="mb-3" @click:close="error = ''">{{ error }}</v-alert>
  <v-alert v-if="!sistemas.lista.length" type="info" variant="tonal">Aún no hay sistemas registrados.</v-alert>

  <v-card v-for="s in sistemas.lista" :key="s.id" class="mb-3 pa-4" :class="{ 'borde-activo': s.id === sistemas.actualId }">
    <div class="d-flex flex-wrap align-center ga-3">
      <v-avatar :color="s.origen === 'git' ? 'deep-orange' : 'primary'" variant="tonal" rounded="lg">
        <v-icon :icon="s.origen === 'git' ? 'mdi-git' : 'mdi-folder-outline'" />
      </v-avatar>
      <div class="flex-grow-1">
        <div class="font-weight-bold">{{ s.nombre }} <span class="text-caption text-medium-emphasis">{{ s.version }}</span></div>
        <div class="text-caption text-medium-emphasis">{{ s.ubicacion }}<span v-if="s.rama"> · rama {{ s.rama }}</span></div>
      </div>
      <v-chip :color="color[s.estado]" variant="tonal" size="small">
        {{ s.estado === 'indexando' ? `indexando ${s.progreso}%` : s.estado }}
      </v-chip>
      <v-btn variant="text" @click="sistemas.seleccionar(s.id)" :disabled="s.id === sistemas.actualId">Usar</v-btn>
      <v-btn variant="text" prepend-icon="mdi-refresh" :disabled="['pendiente', 'indexando'].includes(s.estado)" @click="reindexar(s)">
        Actualizar índice
      </v-btn>
      <v-btn icon="mdi-delete-outline" variant="text" color="error" @click="porEliminar = s" />
    </div>
    <v-progress-linear v-if="['pendiente', 'indexando'].includes(s.estado)" :model-value="s.progreso" color="warning" class="mt-3" rounded />
    <div v-if="s.mensaje" class="text-caption mt-2" :class="s.estado === 'error' ? 'text-error' : 'text-medium-emphasis'">{{ s.mensaje }}</div>
    <div v-if="s.estadisticas" class="d-flex flex-wrap ga-2 mt-3">
      <v-chip size="small" variant="outlined">{{ s.estadisticas.archivos_codigo }} archivos de código</v-chip>
      <v-chip size="small" variant="outlined">{{ s.estadisticas.documentos }} documentos</v-chip>
      <v-chip size="small" variant="outlined">{{ s.estadisticas.clases }} clases</v-chip>
      <v-chip size="small" variant="outlined">{{ s.estadisticas.metodos }} métodos</v-chip>
      <v-chip size="small" variant="outlined">{{ (s.estadisticas.lenguajes || []).join(', ') }}</v-chip>
      <v-chip v-if="s.estadisticas.commit" size="small" variant="outlined" prepend-icon="mdi-source-commit">{{ s.estadisticas.commit }}</v-chip>
      <v-chip size="small" variant="outlined">{{ s.estadisticas.busqueda }}</v-chip>
      <v-chip size="small" variant="text" class="text-medium-emphasis">
        Última actualización: {{ s.estadisticas.nuevos_o_modificados }} archivos nuevos o modificados, {{ s.estadisticas.sin_cambios }} sin cambios
      </v-chip>
    </div>
  </v-card>

  <v-dialog :model-value="!!porEliminar" max-width="420" @update:model-value="porEliminar = null">
    <v-card class="pa-2">
      <v-card-title>¿Eliminar «{{ porEliminar?.nombre }}»?</v-card-title>
      <v-card-text>Se borran su índice y su historial de consultas. El código original no se modifica.</v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn @click="porEliminar = null">Cancelar</v-btn>
        <v-btn color="error" variant="flat" @click="eliminar">Eliminar</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { ref } from 'vue'
import { mensajeError } from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'

const sistemas = useSistemasStore()
const porEliminar = ref(null)
const error = ref('')
const color = { pendiente: 'grey', indexando: 'warning', listo: 'success', error: 'error' }

async function reindexar(s) {
  try {
    await sistemas.reindexar(s.id)
  } catch (e) {
    error.value = mensajeError(e)
  }
}

async function eliminar() {
  try {
    await sistemas.eliminar(porEliminar.value.id)
  } catch (e) {
    error.value = mensajeError(e)
  } finally {
    porEliminar.value = null
  }
}
</script>

<style scoped>
.borde-activo { border-color: rgb(var(--v-theme-primary)) !important; }
</style>
