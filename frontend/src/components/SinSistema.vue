<template>
  <v-alert v-if="!sistemas.actual" type="info" variant="tonal">
    Todavía no hay un sistema seleccionado. <router-link to="/sistemas/nuevo">Configura uno</router-link> para empezar.
  </v-alert>
  <v-card v-else-if="sistemas.actual.estado !== 'listo' && !sistemas.actual.estadisticas" class="pa-6 text-center">
    <template v-if="sistemas.actual.estado === 'error'">
      <v-icon icon="mdi-alert-circle-outline" color="error" size="40" />
      <p class="mt-2">No se pudo indexar el sistema: {{ sistemas.actual.mensaje }}</p>
      <v-btn class="mt-3" color="primary" variant="tonal" to="/sistemas">Ir a Sistemas</v-btn>
    </template>
    <template v-else>
      <v-progress-circular :model-value="sistemas.actual.progreso" color="primary" size="64" width="6">
        {{ sistemas.actual.progreso }}%
      </v-progress-circular>
      <p class="mt-3">Analizando el código y la documentación…</p>
      <p class="text-caption text-medium-emphasis">{{ sistemas.actual.mensaje }}</p>
    </template>
  </v-card>
  <slot v-else />
</template>

<script setup>
import { useSistemasStore } from '@/stores/sistemas'

const sistemas = useSistemasStore()
</script>
