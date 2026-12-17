import { createRouter, createWebHistory } from 'vue-router'
import { useSesionStore } from '@/stores/sesion'

const routes = [
  { path: '/login', name: 'login', component: () => import('@/views/LoginView.vue'), meta: { publica: true } },
  { path: '/registro', name: 'registro', component: () => import('@/views/RegistroView.vue'), meta: { publica: true } },
  {
    path: '/',
    component: () => import('@/layouts/AppLayout.vue'),
    children: [
      { path: '', name: 'asistente', component: () => import('@/views/AsistenteView.vue'), meta: { titulo: 'Asistente' } },
      { path: 'documentacion', name: 'documentacion', component: () => import('@/views/DocumentacionView.vue'), meta: { titulo: 'Documentación' } },
      { path: 'codigo', name: 'codigo', component: () => import('@/views/CodigoView.vue'), meta: { titulo: 'Código fuente' } },
      { path: 'discrepancias', name: 'discrepancias', component: () => import('@/views/DiscrepanciasView.vue'), meta: { titulo: 'Discrepancias' } },
      { path: 'historial', name: 'historial', component: () => import('@/views/HistorialView.vue'), meta: { titulo: 'Historial' } },
      { path: 'sistemas', name: 'sistemas', component: () => import('@/views/SistemasView.vue'), meta: { titulo: 'Sistemas' } },
      { path: 'sistemas/nuevo', name: 'configurar', component: () => import('@/views/ConfigurarView.vue'), meta: { titulo: 'Configurar sistema' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to) => {
  const sesion = useSesionStore()
  if (!to.meta.publica && !sesion.autenticado) return { name: 'login' }
  if (to.meta.publica && sesion.autenticado) return { name: 'asistente' }
})

export default router
