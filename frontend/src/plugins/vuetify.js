import '@mdi/font/css/materialdesignicons.css'
import 'vuetify/styles'
import { createVuetify } from 'vuetify'
import { es } from 'vuetify/locale'

export default createVuetify({
  locale: { locale: 'es', messages: { es } },
  theme: {
    defaultTheme: 'claro',
    themes: {
      claro: {
        dark: false,
        colors: {
          primary: '#3b6cf6',
          secondary: '#1e2a4a',
          background: '#f4f6fb',
          success: '#1f9d55',
          error: '#d64545',
          warning: '#c98a0b',
        },
      },
    },
  },
  defaults: {
    VCard: { rounded: 'lg', elevation: 0, border: true },
    VTextField: { variant: 'outlined', density: 'comfortable' },
    VTextarea: { variant: 'outlined', density: 'comfortable' },
    VSelect: { variant: 'outlined', density: 'comfortable' },
    VBtn: { rounded: 'lg' },
  },
})
