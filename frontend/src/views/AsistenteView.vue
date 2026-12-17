<template>
  <p class="text-overline text-primary mb-0">Asistente</p>
  <h1 class="text-h5 font-weight-bold mb-4">¿Qué quieres saber del sistema?</h1>

  <SinSistema>
    <div class="d-flex flex-wrap ga-2 mb-3">
      <v-chip v-for="s in sugerencias" :key="s" variant="outlined" @click="preguntar(s)">{{ s }}</v-chip>
    </div>

    <v-form class="d-flex ga-2 mb-2" @submit.prevent="preguntar()">
      <v-text-field v-model="pregunta" placeholder="Ej.: Dame la arquitectura del sistema" hide-details
                    :disabled="cargando" prepend-inner-icon="mdi-magnify" />
      <v-btn type="submit" color="primary" size="x-large" :loading="cargando">Analizar</v-btn>
    </v-form>
    <v-alert v-if="aviso" type="warning" variant="tonal" density="compact" class="mb-4">{{ aviso }}</v-alert>

    <div class="mt-4">
      <RespuestaAsistente v-if="consulta" :respuesta="consulta.respuesta" @abrir="(...a) => visor.abrir(...a)" />
    </div>

    <v-card v-if="consulta && consulta.respuesta.estado === 'ok'" class="mt-4 pa-4">
      <div class="text-subtitle-2 mb-2">¿La respuesta es correcta?</div>
      <div class="d-flex flex-wrap ga-2">
        <v-btn :variant="consulta.valoracion === 'aceptada' ? 'flat' : 'tonal'" color="success" prepend-icon="mdi-check"
               @click="valorar('aceptada')">Aceptar</v-btn>
        <v-btn :variant="consulta.valoracion === 'corregida' ? 'flat' : 'tonal'" color="warning" prepend-icon="mdi-pencil"
               @click="corrigiendo = true">Corregir</v-btn>
        <v-btn :variant="consulta.valoracion === 'marcada' ? 'flat' : 'tonal'" color="error" prepend-icon="mdi-flag"
               @click="valorar('marcada')">Marcar como incorrecta</v-btn>
      </div>
      <div v-if="corrigiendo" class="mt-3">
        <v-textarea v-model="correccion" label="¿Cuál es la respuesta correcta?" rows="2" />
        <v-btn color="primary" @click="valorar('corregida')">Guardar corrección</v-btn>
      </div>
    </v-card>
  </SinSistema>

  <VisorArchivo ref="visor" />
</template>

<script setup>
import { ref, watch } from 'vue'
import api, { mensajeError } from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'
import SinSistema from '@/components/SinSistema.vue'
import RespuestaAsistente from '@/components/RespuestaAsistente.vue'
import VisorArchivo from '@/components/VisorArchivo.vue'

const sistemas = useSistemasStore()
const pregunta = ref('')
const consulta = ref(null)
const sugerencias = ref([])
const cargando = ref(false)
const aviso = ref('')
const corrigiendo = ref(false)
const correccion = ref('')
const visor = ref(null)

watch(() => sistemas.actual?.estado === 'listo' && sistemas.actualId, async (listo) => {
  consulta.value = null
  if (!listo) return
  const { data } = await api.get(`/sistemas/${sistemas.actualId}/sugerencias`)
  sugerencias.value = data
}, { immediate: true })

async function preguntar(texto) {
  if (texto) pregunta.value = texto
  aviso.value = ''
  if (!pregunta.value.trim()) {
    aviso.value = 'Escribe una pregunta o elige una de las sugeridas.'
    return
  }
  cargando.value = true
  corrigiendo.value = false
  try {
    const { data } = await api.post(`/sistemas/${sistemas.actualId}/consultas`, { pregunta: pregunta.value })
    consulta.value = data
  } catch (e) {
    aviso.value = mensajeError(e)
  } finally {
    cargando.value = false
  }
}

async function valorar(valoracion) {
  try {
    const { data } = await api.patch(`/consultas/${consulta.value.id}`, { valoracion, comentario: correccion.value || null })
    consulta.value.valoracion = data.valoracion
    corrigiendo.value = false
  } catch (e) {
    aviso.value = mensajeError(e)
  }
}
</script>
