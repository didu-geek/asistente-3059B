import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: { Accept: 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (respuesta) => respuesta,
  (error) => {
    if (error.response?.status === 401 && !error.config.url.endsWith('/login')) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  },
)

// Mensaje legible a partir de un error de axios
export function mensajeError(error) {
  const datos = error.response?.data
  if (datos?.errors) return Object.values(datos.errors).flat().join(' ')
  if (datos?.message) return datos.message
  if (!error.response) return 'No hay conexión con el servidor.'
  return 'Ocurrió un error inesperado.'
}

export default api
