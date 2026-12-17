<template>
  <v-navigation-drawer v-model="menu" color="secondary" width="250">
    <div class="d-flex align-center ga-3 pa-4">
      <v-avatar color="primary" rounded="lg" size="38"><span class="font-weight-bold">IA</span></v-avatar>
      <div>
        <div class="font-weight-bold">Asistente</div>
        <div class="text-caption texto-tenue">Documentación y código</div>
      </div>
    </div>

    <div class="px-3 pb-2">
      <v-select
        :model-value="sistemas.actualId"
        :items="sistemas.lista"
        item-title="nombre"
        item-value="id"
        label="Sistema analizado"
        variant="solo-filled"
        density="compact"
        hide-details
        no-data-text="Sin sistemas"
        @update:model-value="sistemas.seleccionar"
      />
    </div>

    <v-list nav density="comfortable">
      <v-list-item v-for="o in opciones" :key="o.ruta" :to="o.ruta" :prepend-icon="o.icono" :title="o.titulo" exact rounded="lg" />
    </v-list>

    <template #append>
      <div class="pa-3 text-caption texto-tenue">
        <v-icon size="small" icon="mdi-account-circle" /> {{ sesion.usuario?.name }}
      </div>
    </template>
  </v-navigation-drawer>

  <v-app-bar flat border density="comfortable">
    <v-app-bar-nav-icon @click="menu = !menu" />
    <v-app-bar-title>
      <span class="text-medium-emphasis">{{ sistemas.actual?.nombre || 'Sin sistema' }} / </span>
      <strong>{{ route.meta.titulo }}</strong>
    </v-app-bar-title>
    <v-chip v-if="sistemas.actual" :color="colorEstado" size="small" variant="tonal" class="mr-2">
      {{ textoEstado }}
    </v-chip>
    <v-btn icon="mdi-logout" title="Cerrar sesión" @click="salir" />
  </v-app-bar>

  <v-main>
    <v-container class="py-6" style="max-width: 1200px">
      <v-alert v-if="error" type="error" variant="tonal" closable class="mb-4" @click:close="error = ''">{{ error }}</v-alert>
      <router-view />
    </v-container>
  </v-main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDisplay } from 'vuetify'
import { useSesionStore } from '@/stores/sesion'
import { useSistemasStore } from '@/stores/sistemas'
import { mensajeError } from '@/servicios/api'

const route = useRoute()
const router = useRouter()
const sesion = useSesionStore()
const sistemas = useSistemasStore()
const { mobile } = useDisplay()
const menu = ref(!mobile.value)
const error = ref('')

const opciones = [
  { ruta: '/', titulo: 'Asistente', icono: 'mdi-chat-question-outline' },
  { ruta: '/documentacion', titulo: 'Documentación', icono: 'mdi-file-document-outline' },
  { ruta: '/codigo', titulo: 'Código fuente', icono: 'mdi-code-braces' },
  { ruta: '/discrepancias', titulo: 'Discrepancias', icono: 'mdi-scale-balance' },
  { ruta: '/historial', titulo: 'Historial', icono: 'mdi-history' },
  { ruta: '/sistemas', titulo: 'Sistemas', icono: 'mdi-cog-outline' },
]

const estados = {
  pendiente: ['En espera', 'grey'],
  indexando: ['Indexando', 'warning'],
  listo: ['Listo', 'success'],
  error: ['Error', 'error'],
}
const textoEstado = computed(() => {
  const s = sistemas.actual
  return s.estado === 'indexando' ? `Indexando ${s.progreso}%` : estados[s.estado]?.[0]
})
const colorEstado = computed(() => estados[sistemas.actual?.estado]?.[1])

onMounted(async () => {
  try {
    await sistemas.cargar()
    if (!sistemas.lista.length && route.name !== 'configurar') router.push({ name: 'configurar' })
  } catch (e) {
    error.value = mensajeError(e)
  }
})

async function salir() {
  await sesion.logout()
  router.push({ name: 'login' })
}
</script>

<style scoped>
.texto-tenue { color: rgba(255, 255, 255, 0.65); }
</style>
