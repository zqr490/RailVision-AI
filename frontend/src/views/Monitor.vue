<template>
  <div class="animate-fade-up">
    <!-- Top: Video + Right Panel side by side -->
    <div style="display:grid;grid-template-columns:1fr 380px;gap:16px;margin-bottom:16px">
      <!-- Video area with detection overlay -->
      <div class="card">
        <div class="card-header">
          <div style="display:flex;align-items:center;gap:8px">
            <div style="width:3px;height:14px;background:var(--gradient-accent);border-radius:2px"></div>
            <span>实时视频检测</span>
            <el-tag v-if="currentVideo" size="small" type="info" style="font-family:monospace;font-size:11px">{{ currentVideo.slice(0,12) }}...</el-tag>
          </div>
          <div style="display:flex;gap:8px;align-items:center">
            <el-tag v-if="apiKeySet" size="small" type="success" effect="dark" round style="font-size:11px">{{ currentProviderName }}</el-tag>
            <div v-if="analyzing" style="display:flex;align-items:center;gap:4px">
              <div class="live-dot" style="width:6px;height:6px;border-radius:50%;background:#ff4757"></div>
              <span style="font-size:11px;color:#ff6b81;font-weight:600">分析中</span>
            </div>
          </div>
        </div>
        <div class="card-body" style="padding:12px">
          <!-- Video with canvas overlay for bounding boxes -->
          <div style="position:relative;border-radius:10px;overflow:hidden;background:#000;aspect-ratio:16/9;border:1px solid var(--border-color)">
            <video v-if="currentVideo" ref="videoEl" :src="'/api/video/'+currentVideo"
              style="width:100%;height:100%;object-fit:contain" muted
              @loadedmetadata="onVideoLoaded" @timeupdate="onTimeUpdate" />
            <canvas ref="overlayCanvas" style="position:absolute;top:0;left:0;width:100%;height:100%;pointer-events:none"></canvas>
            <!-- Status overlays -->
            <div v-if="!currentVideo" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--text-secondary)">
              <div style="text-align:center"><el-icon :size="48" style="margin-bottom:12px"><VideoCamera /></el-icon><p>选择视频开始检测</p></div>
            </div>
            <!-- Alert flash -->
            <div v-if="alertFlash" style="position:absolute;inset:0;border:3px solid #ff4757;border-radius:10px;pointer-events:none;box-shadow:inset 0 0 30px rgba(255,71,87,0.15)"></div>
            <!-- Detection count badge -->
            <div v-if="currentDetections.length" style="position:absolute;top:10px;left:10px;background:rgba(255,71,87,0.9);color:#fff;padding:4px 12px;border-radius:6px;font-size:12px;font-weight:700;display:flex;align-items:center;gap:6px">
              <el-icon :size="14"><WarningFilled /></el-icon>
              检测到 {{ currentDetections.length }} 个异物
            </div>
            <!-- Frame info -->
            <div v-if="analyzing" style="position:absolute;bottom:8px;left:10px;background:rgba(0,0,0,0.7);padding:3px 10px;border-radius:4px;font-size:11px;color:#00d4ff;font-family:'JetBrains Mono',monospace">
              帧 {{ currentAnalyzingFrame }} / {{ totalFrames * sampleInterval }}
            </div>
          </div>

          <!-- Controls -->
          <div style="display:flex;gap:8px;align-items:center;margin-top:12px;flex-wrap:wrap">
            <el-button type="primary" :loading="analyzing" :disabled="!currentVideo || !apiKeySet" @click="runAnalysis" size="large"
              style="background:var(--gradient-accent);border:none;font-weight:600">
              <el-icon style="margin-right:4px"><Cpu /></el-icon>
              {{ analyzing ? `AI 推理中 (${progress}%)` : 'AI 实时分析' }}
            </el-button>
            <el-button v-if="analyzing" type="danger" size="small" plain @click="stopAnalysis">停止</el-button>
            <el-input-number v-model="sampleInterval" :min="1" :max="50" size="small" style="width:120px" :disabled="analyzing" />
            <span style="font-size:11px;color:var(--text-secondary)">采样间隔</span>
            <div style="flex:1"></div>
            <el-progress v-if="analyzing" :percentage="progress" :stroke-width="6" style="width:200px"
              :format="() => `${analyzedFrames}/${totalFrames}`" :color="'#3861fb'" />
          </div>
          <el-alert v-if="!apiKeySet" title="请先在设置页面配置 API Key" type="warning" :closable="false" show-icon style="margin-top:8px" />
        </div>
      </div>

      <!-- Right panel: AI Reasoning Log + Video list -->
      <div style="display:flex;flex-direction:column;gap:16px;max-height:calc(100vh - 140px)">
        <!-- AI Reasoning Process -->
        <div class="card" style="flex:1;min-height:0;display:flex;flex-direction:column">
          <div class="card-header" style="flex-shrink:0">
            <div style="display:flex;align-items:center;gap:8px">
              <div style="width:3px;height:14px;background:linear-gradient(135deg,#00d4ff,#3861fb);border-radius:2px"></div>
              <span>AI 推理过程</span>
            </div>
            <div style="display:flex;align-items:center;gap:6px">
              <div v-if="analyzing" class="live-dot" style="width:5px;height:5px;border-radius:50%;background:#ffa502"></div>
              <span style="font-size:11px;color:var(--text-secondary)">{{ reasoningLog.length }} 条</span>
            </div>
          </div>
          <div ref="logContainer" style="flex:1;overflow-y:auto;min-height:0">
            <div v-if="!reasoningLog.length" style="padding:40px 20px;text-align:center;color:var(--text-secondary);font-size:13px">
              点击「AI 实时分析」开始推理
            </div>
            <div v-for="(log, i) in reasoningLog" :key="i"
                 style="padding:8px 14px;border-bottom:1px solid var(--border-color);font-size:12px;display:flex;gap:8px;align-items:flex-start"
                 :style="{background: log.type==='alert' ? 'rgba(255,71,87,0.05)' : 'transparent'}">
              <span style="color:var(--text-secondary);font-family:'JetBrains Mono',monospace;font-size:10px;flex-shrink:0;min-width:52px;margin-top:1px">{{ log.time }}</span>
              <div style="flex-shrink:0;margin-top:2px">
                <el-icon v-if="log.type==='start'" :size="12" color="#3861fb"><VideoCamera /></el-icon>
                <el-icon v-else-if="log.type==='frame'" :size="12" color="#00d4ff"><Picture /></el-icon>
                <el-icon v-else-if="log.type==='thinking'" :size="12" color="#ffa502" class="is-loading"><Loading /></el-icon>
                <el-icon v-else-if="log.type==='result'" :size="12" color="#2ed573"><CircleCheckFilled /></el-icon>
                <el-icon v-else-if="log.type==='alert'" :size="12" color="#ff4757"><WarningFilled /></el-icon>
                <el-icon v-else-if="log.type==='done'" :size="12" color="#2ed573"><SuccessFilled /></el-icon>
                <el-icon v-else :size="12" color="var(--text-secondary)"><InfoFilled /></el-icon>
              </div>
              <div style="flex:1;min-width:0">
                <span :style="{color: log.type==='alert'?'#ff6b81': log.type==='done'?'#7bed9f':'var(--text-primary)', fontWeight: log.type==='alert'||log.type==='done'?600:400, fontSize:'11.5px'}">
                  {{ log.message }}
                </span>
                <div v-if="log.objects && log.objects.length" style="margin-top:4px;display:flex;flex-wrap:wrap;gap:4px">
                  <div v-for="(obj, j) in log.objects" :key="j"
                    style="display:inline-flex;align-items:center;gap:4px;background:rgba(255,71,87,0.1);border:1px solid rgba(255,71,87,0.15);border-radius:6px;padding:2px 8px;font-size:10px;cursor:pointer"
                    @click="showSnapshot(log.snapshot)">
                    <span style="color:#ff6b81;font-weight:600">{{ typeNames[obj.type]||obj.type }}</span>
                    <span style="color:#ffa502;font-family:monospace">{{ (obj.confidence*100).toFixed(0) }}%</span>
                  </div>
                </div>
              </div>
              <img v-if="log.snapshot" :src="'/snapshots/'+log.snapshot" @click="showSnapshot(log.snapshot)"
                style="width:48px;height:32px;border-radius:4px;object-fit:cover;cursor:pointer;flex-shrink:0;border:1px solid var(--border-color)" />
            </div>
          </div>
        </div>

        <!-- Video list -->
        <div class="card" style="flex-shrink:0">
          <div class="card-header" style="padding:10px 16px">
            <span style="font-size:13px">视频源</span>
            <el-upload action="/api/upload" :show-file-list="false" :on-success="loadVideos" accept="video/*">
              <el-button size="small" type="primary" link><el-icon><Upload /></el-icon></el-button>
            </el-upload>
          </div>
          <div style="padding:6px 8px;max-height:150px;overflow-y:auto">
            <div v-for="v in videos" :key="v.filename" @click="selectVideo(v)"
                 style="padding:8px 10px;border-radius:6px;cursor:pointer;margin-bottom:2px;transition:all 0.15s;font-size:12px"
                 :style="currentVideo===v.filename?{background:'rgba(47,129,247,0.12)',border:'1px solid rgba(47,129,247,0.25)'}:{border:'1px solid transparent'}"
                 @mouseenter="$event.target.style.background='rgba(47,129,247,0.06)'"
                 @mouseleave="$event.target.style.background=currentVideo===v.filename?'rgba(47,129,247,0.12)':''">
              <div style="display:flex;align-items:center;gap:6px">
                <el-icon :size="14" color="var(--text-secondary)"><VideoPlay /></el-icon>
                <span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{{ v.filename.length>18?v.filename.slice(0,10)+'...mp4':v.filename }}</span>
                <span style="font-size:10px;color:var(--text-secondary)">{{ v.duration }}s</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom: Detection snapshots + Summary -->
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px" v-if="detectionSnapshots.length || lastSummary">
      <div class="card" v-if="detectionSnapshots.length">
        <div class="card-header">
          <div style="display:flex;align-items:center;gap:8px">
            <div style="width:3px;height:14px;background:var(--gradient-danger);border-radius:2px"></div>
            <span>检测快照 · AI标注</span>
          </div>
        </div>
        <div class="card-body" style="padding:8px;display:grid;grid-template-columns:repeat(4,1fr);gap:6px;max-height:200px;overflow-y:auto">
          <div v-for="snap in detectionSnapshots" :key="snap" @click="showSnapshot(snap)"
            style="border-radius:6px;overflow:hidden;cursor:pointer;border:1px solid var(--border-color);transition:all 0.2s;aspect-ratio:16/10"
            @mouseenter="$event.currentTarget.style.borderColor='rgba(255,71,87,0.4)';$event.currentTarget.style.transform='scale(1.03)'"
            @mouseleave="$event.currentTarget.style.borderColor='var(--border-color)';$event.currentTarget.style.transform=''">
            <img :src="'/snapshots/'+snap" style="width:100%;height:100%;object-fit:cover" loading="lazy">
          </div>
        </div>
      </div>
      <div class="card" v-if="lastSummary">
        <div class="card-header"><span>分析摘要</span></div>
        <div class="card-body">
          <el-descriptions :column="2" size="small">
            <el-descriptions-item label="分析帧数">{{ lastSummary.frames_analyzed }}</el-descriptions-item>
            <el-descriptions-item label="异物帧数"><span style="color:#ff4757;font-weight:700">{{ lastSummary.frames_with_objects }}</span></el-descriptions-item>
            <el-descriptions-item label="生成警报"><span style="color:#ff4757;font-weight:700">{{ lastSummary.alerts_count }}</span></el-descriptions-item>
            <el-descriptions-item label="推理引擎">{{ currentProviderName }}</el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
    </div>

    <!-- Full snapshot viewer -->
    <el-dialog v-model="showSnapshotDialog" width="900px" title="AI 检测标注">
      <img v-if="snapshotUrl" :src="snapshotUrl" style="width:100%;border-radius:8px" />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const emit = defineEmits(['refresh-stats'])
const typeNames = { plastic_bag:'塑料袋', bottle:'瓶子', paper:'纸张', debris:'碎片', cloth:'布条', other:'其他', unknown:'未知' }

const videos = ref([])
const currentVideo = ref('')
const videoEl = ref(null)
const overlayCanvas = ref(null)
const apiKeySet = ref(false)
const sampleInterval = ref(8)

const analyzing = ref(false)
const progress = ref(0)
const analyzedFrames = ref(0)
const totalFrames = ref(0)
const currentAnalyzingFrame = ref(0)
const analysisResults = ref([])
const lastSummary = ref(null)
const currentProvider = ref('qwen')
const currentProviderName = ref('')
const reasoningLog = ref([])
const logContainer = ref(null)
const detectionSnapshots = ref([])
const currentDetections = ref([])
const alertFlash = ref(false)
const showSnapshotDialog = ref(false)
const snapshotUrl = ref('')
const stopped = ref(false)

function addLog(type, message, objects = null, snapshot = null) {
  const now = new Date()
  reasoningLog.value.push({
    time: `${now.getHours().toString().padStart(2,'0')}:${now.getMinutes().toString().padStart(2,'0')}:${now.getSeconds().toString().padStart(2,'0')}`,
    type, message, objects, snapshot,
  })
  nextTick(() => { if (logContainer.value) logContainer.value.scrollTop = logContainer.value.scrollHeight })
}

function showSnapshot(snap) {
  if (snap) { snapshotUrl.value = '/snapshots/' + snap; showSnapshotDialog.value = true }
}

function drawBboxes(detections) {
  const canvas = overlayCanvas.value
  const video = videoEl.value
  if (!canvas || !video) return

  canvas.width = video.videoWidth || 1920
  canvas.height = video.videoHeight || 1080
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)

  currentDetections.value = detections

  for (const det of detections) {
    const bbox = det.bbox_percent
    if (!bbox || bbox.length !== 4) continue

    const [cx, cy, bw, bh] = bbox
    const x = (cx - bw / 2) / 100 * canvas.width
    const y = (cy - bh / 2) / 100 * canvas.height
    const w = bw / 100 * canvas.width
    const h = bh / 100 * canvas.height
    const conf = det.confidence || 0.5
    const level = det.level || 'medium'

    // Glow
    ctx.shadowColor = level === 'high' ? '#ff4757' : '#ffa502'
    ctx.shadowBlur = 15

    // Box
    ctx.strokeStyle = level === 'high' ? '#ff4757' : '#ffa502'
    ctx.lineWidth = 3
    ctx.setLineDash([])

    // Corner style
    const corner = Math.min(20, w / 4, h / 4)
    ctx.beginPath()
    // Top-left
    ctx.moveTo(x, y + corner); ctx.lineTo(x, y); ctx.lineTo(x + corner, y)
    // Top-right
    ctx.moveTo(x + w - corner, y); ctx.lineTo(x + w, y); ctx.lineTo(x + w, y + corner)
    // Bottom-right
    ctx.moveTo(x + w, y + h - corner); ctx.lineTo(x + w, y + h); ctx.lineTo(x + w - corner, y + h)
    // Bottom-left
    ctx.moveTo(x + corner, y + h); ctx.lineTo(x, y + h); ctx.lineTo(x, y + h - corner)
    ctx.stroke()

    // Dashed border
    ctx.shadowBlur = 0
    ctx.lineWidth = 1
    ctx.setLineDash([4, 4])
    ctx.strokeRect(x, y, w, h)
    ctx.setLineDash([])

    // Label
    const label = `${typeNames[det.type] || det.type} ${(conf * 100).toFixed(0)}%`
    ctx.font = 'bold 14px "Inter", sans-serif'
    const textW = ctx.measureText(label).width
    ctx.fillStyle = level === 'high' ? 'rgba(255,71,87,0.85)' : 'rgba(255,165,2,0.85)'
    ctx.fillRect(x, y - 22, textW + 12, 20)
    ctx.fillStyle = '#fff'
    ctx.fillText(label, x + 6, y - 7)

    // Confidence bar
    ctx.fillStyle = 'rgba(0,0,0,0.4)'
    ctx.fillRect(x, y + h + 3, w, 4)
    ctx.fillStyle = level === 'high' ? '#ff4757' : '#ffa502'
    ctx.fillRect(x, y + h + 3, w * conf, 4)
  }
}

function clearBboxes() {
  const canvas = overlayCanvas.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  currentDetections.value = []
}

function triggerAlertFlash() {
  alertFlash.value = true
  setTimeout(() => alertFlash.value = false, 1500)
}

async function loadVideos() { try { videos.value = (await axios.get('/api/videos')).data } catch {} }

async function checkApiKey() {
  try {
    const r = await axios.get('/api/settings')
    apiKeySet.value = r.data.api_key_set
    currentProvider.value = r.data.provider || 'qwen'
    currentProviderName.value = r.data.providers?.[r.data.provider]?.name || r.data.provider
  } catch {}
}

function selectVideo(v) {
  currentVideo.value = v.filename
  clearBboxes()
  nextTick(() => { if (videoEl.value) videoEl.value.play() })
}

function onVideoLoaded() { if (videoEl.value) videoEl.value.play() }
function onTimeUpdate() {}
function stopAnalysis() { stopped.value = true }

async function runAnalysis() {
  if (!currentVideo.value) return
  analyzing.value = true; stopped.value = false
  progress.value = 0; analyzedFrames.value = 0
  analysisResults.value = []; reasoningLog.value = []; detectionSnapshots.value = []
  clearBboxes()

  // Start video playback
  if (videoEl.value) { videoEl.value.currentTime = 0; videoEl.value.play() }

  addLog('start', `开始分析: ${currentVideo.value.slice(0,15)}...`)
  addLog('info', `引擎: ${currentProviderName.value} | 采样间隔: ${sampleInterval.value} 帧`)

  const wsProto = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const progressWs = new WebSocket(`${wsProto}//${location.host}/ws`)
  progressWs.onmessage = (e) => {
    const msg = JSON.parse(e.data)
    if (msg.type === 'analysis_progress') {
      progress.value = msg.data.progress
      analyzedFrames.value = msg.data.current
      totalFrames.value = msg.data.total
      currentAnalyzingFrame.value = msg.data.frame
      addLog('frame', `采样帧 #${msg.data.frame} → 发送至 ${currentProviderName.value} 推理...`)
    } else if (msg.type === 'frame_result') {
      const d = msg.data
      if (d.has_objects && d.objects?.length) {
        addLog('alert', `⚠ 帧 #${d.frame}: 检测到 ${d.objects.length} 个异物`, d.objects, d.snapshot)
        if (d.snapshot) detectionSnapshots.value.push(d.snapshot)
        drawBboxes(d.objects)
        triggerAlertFlash()
      } else {
        addLog('result', `帧 #${d.frame}: ✓ 正常 — ${d.scene?.slice(0,40) || '未发现异物'}`)
        clearBboxes()
      }
    } else if (msg.type === 'analysis_complete') {
      addLog('done', `分析完成！${msg.data.frames_analyzed} 帧，${msg.data.alerts_generated} 个警报`)
    }
  }

  try {
    addLog('thinking', '连接 AI 推理引擎...')
    const r = await axios.post('/api/analyze', {
      filename: currentVideo.value,
      sample_interval: sampleInterval.value,
      provider: currentProvider.value,
    }, { timeout: 600000 })

    analysisResults.value = r.data.results || []
    lastSummary.value = {
      frames_analyzed: r.data.frames_analyzed,
      frames_with_objects: (r.data.results || []).filter(r => r.has_objects).length,
      alerts_count: r.data.alerts_count,
    }

    if (r.data.alerts_count > 0) {
      ElMessage({ message: `检测完成！发现 ${r.data.alerts_count} 个异物`, type: 'warning', duration: 5000 })
    } else {
      ElMessage.success('分析完成，未发现异物')
    }
    emit('refresh-stats')
  } catch (e) {
    addLog('alert', `分析失败: ${e.response?.data?.detail || e.message}`)
    ElMessage.error(`分析失败: ${e.response?.data?.detail || e.message}`)
  } finally {
    analyzing.value = false
    progressWs.close()
  }
}

onMounted(() => { loadVideos(); checkApiKey() })
</script>
