<template>
  <v-main class="d-flex align-center justify-center" style="min-height: 100vh">
    <v-card width="400" class="pa-6">
      <div class="text-center mb-4">
        <v-avatar color="primary" rounded="lg" size="52"><span class="text-h6 font-weight-bold">IA</span></v-avatar>
        <h1 class="text-h5 mt-3">Iniciar sesión</h1>
        <p class="text-body-2 text-medium-emphasis">Asistente de documentación y código</p>
      </div>
      <v-form @submit.prevent="entrar">
        <v-text-field v-model="email" label="Correo" type="email" autocomplete="email" />
        <v-text-field v-model="password" label="Contraseña" type="password" autocomplete="current-password" />
        <v-alert v-if="error" type="error" variant="tonal" density="compact" class="mb-3">{{ error }}</v-alert>
        <v-btn type="submit" color="primary" block size="large" :loading="cargando">Entrar</v-btn>
      </v-form>
      <p class="text-center text-body-2 mt-4">
        ¿No tienes cuenta? <router-link to="/registro">Regístrate</router-link>
      </p>
    </v-card>
  </v-main>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useSesionStore } from '@/stores/sesion'
import { mensajeError } from '@/servicios/api'

const router = useRouter()
const sesion = useSesionStore()
const email = ref('')
const password = ref('')
const error = ref('')
const cargando = ref(false)

async function entrar() {
  error.value = ''
  cargando.value = true
  try {
    await sesion.login(email.value, password.value)
    router.push({ name: 'asistente' })
  } catch (e) {
    error.value = mensajeError(e)
  } finally {
    cargando.value = false
  }
}
</script>
