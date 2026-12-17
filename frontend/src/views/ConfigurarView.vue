<template>
  <p class="text-overline text-primary mb-0">Nuevo sistema</p>
  <h1 class="text-h5 font-weight-bold mb-4">Configura tu sistema</h1>

  <v-stepper v-model="paso" :items="['Información general', 'Código fuente', 'Documentación', 'Confirmación']"
             hide-actions alt-labels flat border rounded="lg">
    <template #item.1>
      <v-row>
        <v-col cols="12" md="8"><v-text-field v-model="form.nombre" label="Nombre del sistema *" /></v-col>
        <v-col cols="12" md="4"><v-text-field v-model="form.identificador" label="Identificador (opcional)" /></v-col>
        <v-col cols="12"><v-textarea v-model="form.descripcion" label="Descripción" rows="2" /></v-col>
        <v-col cols="12" md="4"><v-text-field v-model="form.version" label="Versión" /></v-col>
        <v-col cols="12" md="4"><v-text-field v-model="form.tecnologia" label="Tecnología" placeholder="ASP.NET, Laravel…" /></v-col>
        <v-col cols="12" md="4"><v-text-field v-model="form.responsable" label="Responsable o equipo *" /></v-col>
      </v-row>
    </template>

    <template #item.2>
      <v-btn-toggle v-model="form.origen" mandatory color="primary" variant="outlined" class="mb-4">
        <v-btn value="git" prepend-icon="mdi-git">Repositorio Git</v-btn>
        <v-btn value="local" prepend-icon="mdi-folder-outline">Carpeta local</v-btn>
      </v-btn-toggle>
      <template v-if="form.origen === 'git'">
        <v-text-field v-model="form.ubicacion" label="URL del repositorio *" placeholder="https://github.com/usuario/proyecto.git" />
        <v-text-field v-model="form.rama" label="Rama (opcional)" placeholder="main" />
        <p class="text-caption text-medium-emphasis">
          Para repositorios privados usa una URL con token o SSH configurado en el equipo donde corre el servicio de IA.
        </p>
      </template>
      <template v-else>
        <v-text-field v-model="form.ubicacion" label="Carpeta del proyecto *" placeholder="C:\proyectos\mi_sistema" />
        <p class="text-caption text-medium-emphasis">La carpeta debe existir en el equipo donde corre el servicio de IA.</p>
      </template>
      <v-select v-model="form.lenguaje" :items="['C#', 'PHP', 'C# y PHP']" label="Lenguaje principal" class="mt-2" />
      <p class="text-caption text-medium-emphasis">
        Se analizan archivos .cs y .php con tree-sitter. Se omiten bin, obj, vendor, node_modules y archivos generados.
      </p>
    </template>

    <template #item.3>
      <p class="text-body-2 mb-3">
        Los documentos que estén dentro del proyecto (.md, .txt, .pdf, .docx) se leen automáticamente.
        Si la documentación está en otra carpeta, indícala aquí.
      </p>
      <v-text-field v-model="form.ruta_docs" label="Carpeta adicional de documentos (opcional)" placeholder="C:\proyectos\mi_sistema_docs" />
    </template>

    <template #item.4>
      <v-table density="compact">
        <tbody>
          <tr v-for="(valor, clave) in resumen" :key="clave">
            <th class="text-medium-emphasis" style="width: 230px">{{ clave }}</th>
            <td>{{ valor }}</td>
          </tr>
        </tbody>
      </v-table>
      <p class="text-caption text-medium-emphasis mt-3">
        Al confirmar se obtiene el código, se analiza con tree-sitter y se calculan los embeddings con el modelo Transformer.
        Puede tardar unos minutos según el tamaño del proyecto.
      </p>
    </template>

    <v-alert v-if="aviso" type="warning" variant="tonal" density="compact" class="mx-6 mb-4">{{ aviso }}</v-alert>
    <div class="d-flex justify-end ga-2 px-6 pb-6">
      <v-btn v-if="paso > 1" variant="text" :disabled="enviando" @click="paso--">Regresar</v-btn>
      <v-btn v-if="paso < 4" color="primary" @click="siguiente">Continuar</v-btn>
      <v-btn v-else color="primary" :loading="enviando" @click="confirmar">Confirmar y analizar</v-btn>
    </div>
  </v-stepper>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { mensajeError } from '@/servicios/api'
import { useSistemasStore } from '@/stores/sistemas'

const router = useRouter()
const sistemas = useSistemasStore()
const paso = ref(1)
const aviso = ref('')
const enviando = ref(false)
const form = reactive({
  nombre: '', identificador: '', descripcion: '', version: '', tecnologia: '', responsable: '',
  origen: 'git', ubicacion: '', rama: '', lenguaje: 'C# y PHP', ruta_docs: '',
})

const resumen = computed(() => {
  const filas = {
    Nombre: form.nombre, Identificador: form.identificador, Descripción: form.descripcion, Versión: form.version,
    Tecnología: form.tecnologia, Responsable: form.responsable,
    Origen: form.origen === 'git' ? 'Repositorio Git' : 'Carpeta local',
    [form.origen === 'git' ? 'Repositorio' : 'Carpeta']: form.ubicacion, Rama: form.rama,
    Lenguaje: form.lenguaje, 'Documentos adicionales': form.ruta_docs,
  }
  return Object.fromEntries(Object.entries(filas).filter(([, v]) => v))
})

function siguiente() {
  aviso.value = ''
  if (paso.value === 1 && (!form.nombre.trim() || !form.responsable.trim())) {
    aviso.value = 'El nombre del sistema y el responsable son obligatorios.'
    return
  }
  if (paso.value === 2) {
    if (!form.ubicacion.trim()) {
      aviso.value = form.origen === 'git' ? 'Escribe la URL del repositorio.' : 'Escribe la carpeta del proyecto.'
      return
    }
    if (form.origen === 'git' && !/^(https?:\/\/|git@|ssh:\/\/)\S+$/.test(form.ubicacion.trim())) {
      aviso.value = 'La URL del repositorio debe iniciar con https://, git@ o ssh://'
      return
    }
  }
  paso.value++
}

async function confirmar() {
  enviando.value = true
  aviso.value = ''
  try {
    const datos = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, typeof v === 'string' ? v.trim() || null : v]))
    await sistemas.crear(datos)
    router.push({ name: 'sistemas' })
  } catch (e) {
    aviso.value = mensajeError(e)
  } finally {
    enviando.value = false
  }
}
</script>
