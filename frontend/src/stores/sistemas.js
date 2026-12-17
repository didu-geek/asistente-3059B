import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import api from '@/servicios/api'

export const useSistemasStore = defineStore('sistemas', () => {
  const lista = ref([])
  const actualId = ref(Number(localStorage.getItem('sistemaId')) || null)
  const actual = computed(() => lista.value.find((s) => s.id === actualId.value) || null)
  let temporizador = null

  async function cargar() {
    const { data } = await api.get('/sistemas')
    lista.value = data
    if (!actual.value) seleccionar(data[0]?.id ?? null)
    vigilar()
  }

  function seleccionar(id) {
    actualId.value = id
    if (id) localStorage.setItem('sistemaId', id)
    else localStorage.removeItem('sistemaId')
  }

  function reemplazar(sistema) {
    const i = lista.value.findIndex((s) => s.id === sistema.id)
    if (i >= 0) lista.value[i] = sistema
    else lista.value.unshift(sistema)
  }

  // Mientras haya sistemas indexándose se consulta su avance cada 3 segundos
  function vigilar() {
    clearTimeout(temporizador)
    const pendientes = lista.value.filter((s) => ['pendiente', 'indexando'].includes(s.estado))
    if (!pendientes.length) return
    temporizador = setTimeout(async () => {
      await Promise.all(pendientes.map(async (s) => reemplazar((await api.get(`/sistemas/${s.id}`)).data)))
      vigilar()
    }, 3000)
  }

  async function crear(datos) {
    const { data } = await api.post('/sistemas', datos)
    reemplazar(data)
    seleccionar(data.id)
    vigilar()
    return data
  }

  async function reindexar(id) {
    const { data } = await api.post(`/sistemas/${id}/reindexar`)
    reemplazar(data)
    vigilar()
  }

  async function eliminar(id) {
    await api.delete(`/sistemas/${id}`)
    lista.value = lista.value.filter((s) => s.id !== id)
    if (actualId.value === id) seleccionar(lista.value[0]?.id ?? null)
  }

  return { lista, actualId, actual, cargar, seleccionar, crear, reindexar, eliminar }
})
