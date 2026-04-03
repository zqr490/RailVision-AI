import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import './style.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import { createPinia } from 'pinia'
import App from './App.vue'

import Dashboard from './views/Dashboard.vue'
import Monitor from './views/Monitor.vue'
import Alerts from './views/Alerts.vue'
import Settings from './views/Settings.vue'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', redirect: '/dashboard' },
    { path: '/dashboard', component: Dashboard, meta: { title: '仪表盘', icon: 'DataAnalysis' } },
    { path: '/monitor', component: Monitor, meta: { title: '视频检测', icon: 'VideoCamera' } },
    { path: '/alerts', component: Alerts, meta: { title: '警报中心', icon: 'Bell' } },
    { path: '/settings', component: Settings, meta: { title: '系统设置', icon: 'Setting' } },
  ]
})

const app = createApp(App)
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}
app.use(ElementPlus, { size: 'default' })
app.use(router)
app.use(createPinia())
app.mount('#app')
