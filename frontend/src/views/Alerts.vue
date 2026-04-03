<template>
  <div>
    <!-- Filter bar -->
    <div style="display:flex;gap:8px;margin-bottom:16px;align-items:center">
      <el-radio-group v-model="filter" @change="loadAlerts" size="small">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="pending">待处理</el-radio-button>
        <el-radio-button value="acknowledged">处理中</el-radio-button>
        <el-radio-button value="resolved">已解决</el-radio-button>
        <el-radio-button value="false_alarm">误报</el-radio-button>
      </el-radio-group>
      <div style="flex:1"></div>
      <el-button v-if="selected.length" type="success" size="small" @click="batchUpdate('resolved')">批量解决 ({{ selected.length }})</el-button>
      <el-button v-if="selected.length" size="small" @click="batchUpdate('false_alarm')">批量误报 ({{ selected.length }})</el-button>
    </div>

    <!-- Alert Cards Grid -->
    <el-row :gutter="16">
      <el-col :span="8" v-for="a in alerts" :key="a.id" style="margin-bottom:16px">
        <div class="card" style="cursor:pointer;transition:all 0.2s" @click="viewDetail(a)"
             @mouseenter="$event.currentTarget.style.borderColor='rgba(47,129,247,0.4)'"
             @mouseleave="$event.currentTarget.style.borderColor='var(--border-color)'">
          <!-- Snapshot -->
          <div style="height:180px;background:var(--bg-primary);position:relative;overflow:hidden">
            <el-image v-if="a.snapshot_path" :src="'/snapshots/'+a.snapshot_path" fit="cover" style="width:100%;height:100%" />
            <div v-else style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--text-secondary)">
              <el-icon :size="32"><Picture /></el-icon>
            </div>
            <div style="position:absolute;top:8px;left:8px"><span class="alert-badge" :class="'badge-'+a.status">{{ statusNames[a.status] }}</span></div>
            <div style="position:absolute;top:8px;right:8px"><span class="alert-badge" :class="'badge-'+a.level">{{ levelNames[a.level] }}</span></div>
            <div style="position:absolute;bottom:0;left:0;right:0;background:linear-gradient(transparent,rgba(0,0,0,0.7));padding:8px 12px">
              <div style="color:#fff;font-size:13px;font-weight:500">{{ typeNames[a.object_type] || a.object_type }}</div>
              <div style="color:rgba(255,255,255,0.7);font-size:11px">{{ (a.confidence*100).toFixed(0) }}% · {{ a.video_name?.slice(0,10) }}</div>
            </div>
          </div>
          <!-- Info -->
          <div style="padding:10px 14px;display:flex;justify-content:space-between;align-items:center">
            <span style="font-size:11px;color:var(--text-secondary);font-family:monospace">#{{ a.id }} · {{ fmtTime(a.created_at) }}</span>
            <div style="display:flex;gap:4px">
              <el-button v-if="a.status==='pending'" circle size="small" type="primary" @click.stop="quickAction(a.id,'acknowledged')">
                <el-icon><Check /></el-icon>
              </el-button>
              <el-button circle size="small" type="danger" @click.stop="deleteAlert(a.id)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-empty v-if="!alerts.length" description="暂无警报数据" />

    <!-- Pagination -->
    <div style="text-align:center;margin-top:16px" v-if="total > 20">
      <el-pagination :current-page="page" :page-size="20" :total="total" layout="prev, pager, next" @current-change="p => { page = p; loadAlerts() }" />
    </div>

    <!-- Detail Dialog -->
    <el-dialog v-model="showDetail" title="警报详情" width="700px" class="dark">
      <div v-if="detail">
        <el-image v-if="detail.snapshot_path" :src="'/snapshots/'+detail.snapshot_path" style="width:100%;border-radius:8px;margin-bottom:16px" fit="contain" :preview-src-list="['/snapshots/'+detail.snapshot_path]" />
        <el-descriptions :column="2" border>
          <el-descriptions-item label="类型">{{ typeNames[detail.object_type] || detail.object_type }}</el-descriptions-item>
          <el-descriptions-item label="置信度">{{ (detail.confidence*100).toFixed(1) }}%</el-descriptions-item>
          <el-descriptions-item label="级别"><span class="alert-badge" :class="'badge-'+detail.level">{{ levelNames[detail.level] }}</span></el-descriptions-item>
          <el-descriptions-item label="状态"><span class="alert-badge" :class="'badge-'+detail.status">{{ statusNames[detail.status] }}</span></el-descriptions-item>
          <el-descriptions-item label="视频文件" :span="2">{{ detail.video_name }}</el-descriptions-item>
          <el-descriptions-item label="帧序号">{{ detail.frame_index }}</el-descriptions-item>
          <el-descriptions-item label="检测时间">{{ detail.created_at }}</el-descriptions-item>
          <el-descriptions-item label="AI描述" :span="2">{{ detail.description }}</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top:16px;display:flex;gap:8px">
          <el-button v-if="detail.status==='pending'" type="primary" @click="quickAction(detail.id,'acknowledged');showDetail=false">确认处理</el-button>
          <el-button v-if="detail.status!=='resolved'" type="success" @click="quickAction(detail.id,'resolved');showDetail=false">标记解决</el-button>
          <el-button v-if="detail.status!=='false_alarm'" @click="quickAction(detail.id,'false_alarm');showDetail=false">标记误报</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const emit = defineEmits(['refresh-stats'])
const typeNames = { plastic_bag: '塑料袋', bottle: '瓶子', paper: '纸张', debris: '碎片', cloth: '布条', other: '其他', unknown: '未知' }
const levelNames = { low: '低', medium: '中', high: '高' }
const statusNames = { pending: '待处理', acknowledged: '处理中', resolved: '已解决', false_alarm: '误报' }

const alerts = ref([])
const total = ref(0)
const page = ref(1)
const filter = ref('')
const selected = ref([])
const showDetail = ref(false)
const detail = ref(null)

function fmtTime(t) { if (!t) return ''; const d = new Date(t); return `${d.getMonth()+1}/${d.getDate()} ${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')}` }

async function loadAlerts() {
  let url = `/api/alerts?page=${page.value}&page_size=20`
  if (filter.value) url += `&status=${filter.value}`
  const r = await axios.get(url)
  alerts.value = r.data.alerts
  total.value = r.data.total
}

function viewDetail(a) { detail.value = a; showDetail.value = true }

async function quickAction(id, status) {
  await axios.put(`/api/alerts/${id}`, { status })
  ElMessage.success('操作成功')
  loadAlerts()
  emit('refresh-stats')
}

async function deleteAlert(id) {
  await axios.delete(`/api/alerts/${id}`)
  loadAlerts()
  emit('refresh-stats')
}

async function batchUpdate(status) {
  await axios.post('/api/alerts/batch', { ids: selected.value, status })
  selected.value = []
  loadAlerts()
  emit('refresh-stats')
}

onMounted(loadAlerts)
</script>
