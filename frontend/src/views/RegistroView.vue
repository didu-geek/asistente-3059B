<template>
  <v-main class="d-flex align-center justify-center" style="min-height: 100vh">
    <v-card width="420" class="pa-6">
      <h1 class="text-h5 mb-4 text-center">Crear cuenta</h1>
      <v-form @submit.prevent="registrar">
        <v-text-field v-model="form.name" label="Nombre" autocomplete="name" />
        <v-text-field v-model="form.email" label="Correo" type="email" autocomplete="email" />
        <v-text-field v-model="form.password" label="Contraseña" type="password" hint="Mínimo 8 caracteres" autocomplete="new-password" />
        <v-text-field v-model="form.password_confirmation" label="Confirmar contraseña" type="password" autocomplete="new-password" />
        <v-alert v-if="error" type="error" variant="tonal" density="compact" class="mb-3">{{ error }}</v-alert>
        <v-btn type="submit" color="primary" block size="large" :loading="cargando">Registrarme</v-btn>
      </v-form>
      <p class="text-center text-body-2 mt-4">¿Ya tienes cuenta? <router-link to="/login">Inicia sesión</router-link></p>
    </v-card>
  </v-main>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useSesionStore } from '@/stores/sesion'
import { mensajeError } from '@/servicios/api'

const router = useRouter()
const sesion = useSesionStore()
const form = reactive({ name: '', email: '', password: '', password_confirmation: '' })
const error = ref('')
const cargando = ref(false)

async function registrar() {
  error.value = ''
  cargando.value = true
  try {
    await sesion.registro(form)
    router.push({ name: 'configurar' })
  } catch (e) {
    error.value = mensajeError(e)
  } finally {
    cargando.value = false
  }
}
</script>
