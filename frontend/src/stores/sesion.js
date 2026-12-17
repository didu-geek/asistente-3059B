import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import api from '@/servicios/api'

export const useSesionStore = defineStore('sesion', () => {
  const token = ref(localStorage.getItem('token'))
  const usuario = ref(JSON.parse(localStorage.getItem('usuario') || 'null'))
  const autenticado = computed(() => !!token.value)

  function guardar(datos) {
    token.value = datos.token
    usuario.value = datos.usuario
    localStorage.setItem('token', datos.token)
    localStorage.setItem('usuario', JSON.stringify(datos.usuario))
  }

  async function login(email, password) {
    const { data } = await api.post('/login', { email, password, dispositivo: navigator.userAgent.slice(0, 90) })
    guardar(data)
  }

  async function registro(formulario) {
    const { data } = await api.post('/registro', formulario)
    guardar(data)
  }

  async function logout() {
    try {
      await api.post('/logout')
    } finally {
      token.value = null
      usuario.value = null
      localStorage.removeItem('token')
      localStorage.removeItem('usuario')
    }
  }

  return { token, usuario, autenticado, login, registro, logout }
})
