<template>
  <p class="text-overline text-primary mb-0">Validación humana</p>
  <h1 class="text-h5 font-weight-bold mb-4">Historial de consultas</h1>
  <SinSistema>
    <v-card>
      <v-data-table-server :headers="columnas" :items="consultas" :items-length="total" :loading="cargando"
                           v-model:items-per-page="porPagina" v-model:page="pagina" show-expand item-value="id">
        <template #item.created_at="{ value }">{{ new Date(value).toLocaleString('es-MX') }}</template>
        <template #item.estado="{ value }">
          <v-chip size="x-small" variant="tonal" :color="value === 'ok' ? 'success' : 'warning'">
            {{ value === 'ok' ? 'respondida' : 'fuera de alcance' }}
          </v-chip>
        </template>
        <template #item.valoracion="{ value }">
          <v-chip v-if="value" size="x-small" :color="{ aceptada: 'success', corregida: 'warning', marcada: 'error' }[value]">{{ value }}</v-chip>
          <span v-else class="text-medium-emphasis">sin revisar</span>
        </template>
        <template #expanded-row="{ columns, item }">
          <tr>
            <td :colspan="columns.length" class="py-3">
              <p class="text-body-2">{{ item.respuesta.resumen }}</p>
              <p v-if="item.comentario" class="text-body-2 mt-2"><strong>Corrección:</strong> {{ item.comentario }}</p>
              <p class="text-caption text-medium-emphasis mt-2">Fuentes: {{ item.respuesta.fuentes.map((f) => f.cita).join(' · ') || '—' }}</p>
            </td>
          </tr>
        </template>
      </v-data-table-server>
    </v-card>
  </SinSistema>
</template>

<script setup>
import { ref, watch } from 'vue'
import api from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'
import SinSistema from '@/components/SinSistema.vue'

const sistemas = useSistemasStore()
const consultas = ref([])
const total = ref(0)
const pagina = ref(1)
const porPagina = ref(15)
const cargando = ref(false)
const columnas = [
  { title: 'Fecha', key: 'created_at', width: 180 },
  { title: 'Pregunta', key: 'pregunta' },
  { title: 'Estado', key: 'estado', width: 140 },
  { title: 'Valoración', key: 'valoracion', width: 130 },
]

watch([() => sistemas.actualId, pagina, porPagina], async () => {
  if (!sistemas.actualId) return
  cargando.value = true
  try {
    const { data } = await api.get(`/sistemas/${sistemas.actualId}/consultas`, {
      params: { page: pagina.value, por_pagina: porPagina.value },
    })
    consultas.value = data.data
    total.value = data.total
  } finally {
    cargando.value = false
  }
}, { immediate: true })
</script>
