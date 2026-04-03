<template>
  <div style="display:flex;height:100vh;background:var(--bg-primary)">
    <!-- Sidebar -->
    <aside class="sidebar">
      <div class="sidebar-header">
        <div class="sidebar-logo">
          <el-icon :size="22" color="#fff"><Monitor /></el-icon>
        </div>
        <div>
          <div class="sidebar-title">ForeignGuard</div>
          <div class="sidebar-subtitle">AI Vision Monitor</div>
        </div>
      </div>

      <nav class="sidebar-menu">
        <div style="padding:0 4px 8px;font-size:10.5px;color:var(--text-secondary);text-transform:uppercase;letter-spacing:0.1em;font-weight:600">导航</div>
        <router-link v-for="r in routes" :key="r.path" :to="r.path" custom v-slot="{ isActive, navigate }">
          <div class="menu-item" :class="{ active: isActive }" @click="navigate">
            <el-icon :size="18"><component :is="r.meta.icon" /></el-icon>
            <span>{{ r.meta.title }}</span>
            <span v-if="r.path==='/alerts' && stats.pending > 0"
              style="margin-left:auto;background:var(--red);color:#fff;font-size:10px;padding:1px 7px;border-radius:10px;font-weight:700;font-family:'JetBrains Mono',monospace">
              {{ stats.pending }}
            </span>
          </div>
        </router-link>
      </nav>

      <!-- Status footer -->
      <div style="padding:16px;border-top:1px solid var(--border-color)">
        <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px">
          <div :class="wsConnected ? 'live-dot' : ''" :style="{width:'6px',height:'6px',borderRadius:'50%',background:wsConnected?'var(--green)':'var(--red)',boxShadow:wsConnected?'0 0 8px var(--green)':'none'}"></div>
          <span style="font-size:11px;color:var(--text-secondary)">{{ wsConnected ? '实时连接' : '连接断开' }}</span>
        </div>
        <div style="font-size:10px;color:var(--text-secondary);opacity:0.6">ForeignGuard v3.0 · Claude Vision</div>
      </div>
    </aside>

    <!-- Main -->
    <div class="main-area">
      <header class="topbar">
        <div style="display:flex;align-items:center;gap:12px">
          <span style="font-size:15px;font-weight:700;letter-spacing:-0.01em">{{ currentTitle }}</span>
          <div style="width:1px;height:16px;background:var(--border-color)"></div>
          <span style="font-size:12px;color:var(--text-secondary)">智能异物检测监控系统</span>
        </div>
        <div style="display:flex;align-items:center;gap:12px">
          <div v-if="stats.pending > 0" class="pulse-glow" style="display:flex;align-items:center;gap:6px;background:rgba(255,71,87,0.08);border:1px solid rgba(255,71,87,0.15);padding:4px 12px;border-radius:20px">
            <div style="width:6px;height:6px;border-radius:50%;background:var(--red)"></div>
            <span style="font-size:12px;color:#ff6b81;font-weight:600">{{ stats.pending }} 待处理警报</span>
          </div>

          <!-- Screen Recorder -->
          <el-button v-if="!recording" size="small" round @click="startRecording"
            style="background:rgba(255,71,87,0.08);border-color:rgba(255,71,87,0.2);color:#ff6b81;font-weight:600;font-size:12px">
            <el-icon style="margin-right:4px"><VideoCamera /></el-icon>录屏
          </el-button>
          <el-button v-else size="small" round type="danger" @click="stopRecording"
            style="font-weight:600;font-size:12px" class="pulse-glow">
            <el-icon style="margin-right:4px" class="live-dot"><VideoPause /></el-icon>
            停止录屏 {{ recordTime }}
          </el-button>

          <span style="font-size:12px;color:var(--text-secondary);font-family:'JetBrains Mono',monospace;letter-spacing:0.05em">{{ clock }}</span>
        </div>
      </header>

      <div class="page-content">
        <router-view :stats="stats" :ws="ws" @refresh-stats="loadStats" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import axios from 'axios'

const router = useRouter()
const route = useRoute()
const routes = router.getRoutes().filter(r => r.meta?.title)
const currentTitle = computed(() => route.meta?.title || '')
const clock = ref('')
const wsConnected = ref(false)
const ws = ref(null)
const stats = ref({ total: 0, pending: 0, resolved: 0, false_alarm: 0, today: 0, false_alarm_rate: 0 })

async function loadStats() { try { stats.value = (await axios.get('/api/stats')).data } catch {} }

// ---- Screen Recording ----
const recording = ref(false)
const recordTime = ref('')
let mediaRecorder = null
let recordedChunks = []
let recordTimer = null
let recordStart = 0

async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getDisplayMedia({
      video: { width: 1920, height: 1080, frameRate: 30 },
      audio: true
    })
    recordedChunks = []
    mediaRecorder = new MediaRecorder(stream, {
      mimeType: MediaRecorder.isTypeSupported('video/webm;codecs=vp9') ? 'video/webm;codecs=vp9' : 'video/webm'
    })
    mediaRecorder.ondataavailable = (e) => { if (e.data.size > 0) recordedChunks.push(e.data) }
    mediaRecorder.onstop = () => {
      const blob = new Blob(recordedChunks, { type: 'video/webm' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `ForeignGuard_录屏_${new Date().toISOString().slice(0,19).replace(/[T:]/g,'-')}.webm`
      a.click()
      URL.revokeObjectURL(url)
      stream.getTracks().forEach(t => t.stop())
      recording.value = false
      clearInterval(recordTimer)
      recordTime.value = ''
    }
    stream.getVideoTracks()[0].onended = () => { if (recording.value) stopRecording() }
    mediaRecorder.start(1000)
    recording.value = true
    recordStart = Date.now()
    recordTimer = setInterval(() => {
      const s = Math.floor((Date.now() - recordStart) / 1000)
      recordTime.value = `${Math.floor(s/60).toString().padStart(2,'0')}:${(s%60).toString().padStart(2,'0')}`
    }, 500)
  } catch (e) {
    console.error('Recording failed:', e)
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  }
}

let clockTimer, pollTimer
function connectWS() {
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const socket = new WebSocket(`${proto}//${location.host}/ws`)
  socket.onopen = () => { wsConnected.value = true; ws.value = socket }
  socket.onclose = () => { wsConnected.value = false; setTimeout(connectWS, 3000) }
  socket.onerror = () => socket.close()
  socket.onmessage = (e) => { const msg = JSON.parse(e.data); if (['new_alert','alert_updated'].includes(msg.type)) loadStats() }
}

onMounted(() => {
  document.documentElement.classList.add('dark')
  loadStats(); connectWS()
  clockTimer = setInterval(() => { clock.value = new Date().toLocaleTimeString('zh-CN', { hour12: false }) }, 1000)
  clock.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  pollTimer = setInterval(loadStats, 15000)
})
onUnmounted(() => { clearInterval(clockTimer); clearInterval(pollTimer); if (ws.value) ws.value.close() })
</script>
