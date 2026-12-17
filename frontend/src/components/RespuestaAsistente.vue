<template>
  <v-alert v-if="respuesta.estado === 'fuera_de_alcance'" type="warning" variant="tonal" class="mb-4">
    {{ respuesta.resumen }}
  </v-alert>
  <template v-else>
    <v-card class="mb-4">
      <v-card-title class="text-subtitle-1 font-weight-bold">Resumen</v-card-title>
      <v-card-text>
        <p class="text-body-1" v-html="formatear(respuesta.resumen)" />
        <div class="text-caption text-medium-emphasis mt-3">
          Búsqueda: {{ respuesta.modo_busqueda }} · Redacción: {{ respuesta.generado_por }}
        </div>
      </v-card-text>
    </v-card>

    <v-row class="mb-1">
      <v-col v-if="respuesta.componentes?.length" cols="12" md="6">
        <v-card height="100%">
          <v-card-title class="text-subtitle-1 font-weight-bold">Componentes</v-card-title>
          <v-list density="compact">
            <v-list-item v-for="c in respuesta.componentes" :key="c.nombre" @click="$emit('abrir', c.archivo)">
              <v-list-item-title>
                <strong>{{ c.nombre }}</strong>
                <v-chip size="x-small" class="ml-2" color="primary" variant="tonal">{{ c.lenguaje }}</v-chip>
              </v-list-item-title>
              <v-list-item-subtitle>{{ c.archivo }}</v-list-item-subtitle>
              <div v-if="c.descripcion" class="text-body-2">{{ c.descripcion }}</div>
            </v-list-item>
          </v-list>
        </v-card>
      </v-col>
      <v-col v-if="respuesta.pasos?.length" cols="12" md="6">
        <v-card height="100%">
          <v-card-title class="text-subtitle-1 font-weight-bold">Pasos y relaciones</v-card-title>
          <v-card-text>
            <ol class="pl-4">
              <li v-for="(p, i) in respuesta.pasos" :key="i" class="mb-2" v-html="formatear(p)" />
            </ol>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <v-card>
      <v-card-title class="text-subtitle-1 font-weight-bold">Fuentes ({{ respuesta.fuentes.length }})</v-card-title>
      <v-expansion-panels variant="accordion" :model-value="[0]" multiple flat>
        <v-expansion-panel v-for="(f, i) in respuesta.fuentes" :key="f.cita">
          <v-expansion-panel-title>
            <v-chip size="x-small" :color="f.tipo === 'codigo' ? 'primary' : 'success'" variant="tonal" class="mr-2">
              {{ f.tipo === 'codigo' ? f.lenguaje : 'Doc' }}
            </v-chip>
            <strong class="mr-2">[{{ i + 1 }}] {{ f.cita }}</strong>
            <span class="text-medium-emphasis text-caption">{{ f.simbolo }}</span>
          </v-expansion-panel-title>
          <v-expansion-panel-text>
            <pre class="fragmento">{{ f.fragmento }}</pre>
            <v-btn size="small" variant="text" prepend-icon="mdi-open-in-new" class="mt-2"
                   @click="$emit('abrir', f.archivo, f.linea_inicio, f.linea_fin)">Ver archivo completo</v-btn>
          </v-expansion-panel-text>
        </v-expansion-panel>
      </v-expansion-panels>
    </v-card>
  </template>
</template>

<script setup>
defineProps({ respuesta: { type: Object, required: true } })
defineEmits(['abrir'])

function formatear(texto) {
  const seguro = (texto || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  return seguro.replace(/`([^`]+)`/g, '<code>$1</code>')
}
</script>

<style scoped>
.fragmento { background: #0f1629; color: #d7e0f5; padding: 12px; border-radius: 8px; overflow: auto; font-size: 12.5px; max-height: 380px; }
:deep(code) { background: #eef1f7; padding: 1px 5px; border-radius: 4px; font-size: 13px; }
</style>
