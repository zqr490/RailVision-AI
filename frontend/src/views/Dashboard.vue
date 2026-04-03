<template>
  <div class="animate-fade-up">
    <!-- Title bar -->
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:20px">
      <div style="display:flex;align-items:center;gap:12px">
        <div style="width:4px;height:24px;background:var(--gradient-accent);border-radius:2px"></div>
        <div>
          <div style="font-size:18px;font-weight:700;letter-spacing:-0.02em">高铁供电段异物监控中心</div>
          <div style="font-size:12px;color:var(--text-secondary);margin-top:2px">沈阳铁路局 · 辽宁省供电段沿线监控</div>
        </div>
      </div>
      <div style="display:flex;gap:8px;align-items:center">
        <el-radio-group v-model="timeRange" size="small" @change="refreshCharts" style="--el-border-radius-base:8px">
          <el-radio-button value="today">今日</el-radio-button>
          <el-radio-button value="week">本周</el-radio-button>
          <el-radio-button value="month">本月</el-radio-button>
        </el-radio-group>
      </div>
    </div>

    <!-- Stats Row -->
    <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin-bottom:20px">
      <div v-for="s in statCards" :key="s.label" class="stat-card" :style="{'--glow':s.glow}">
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:14px">
          <div class="stat-icon-box" :style="{background:s.bg}">
            <el-icon :size="20" :color="s.color"><component :is="s.icon" /></el-icon>
          </div>
          <div style="flex:1">
            <div class="stat-label">{{ s.label }}</div>
            <div class="stat-value" :style="{fontSize:'26px',background:`linear-gradient(135deg,${s.color},${s.color}99)`,'-webkit-background-clip':'text','-webkit-text-fill-color':'transparent'}">{{ s.value }}</div>
          </div>
        </div>
        <div style="height:2px;border-radius:1px;background:rgba(255,255,255,0.03)">
          <div :style="{width:s.bar+'%',height:'100%',background:s.bg,borderRadius:'1px',transition:'width 1.5s ease'}"></div>
        </div>
      </div>
    </div>

    <!-- Row: Map + Trend -->
    <div style="display:grid;grid-template-columns:5fr 5fr;gap:16px;margin-bottom:16px">
      <!-- Liaoning Map -->
      <div class="card">
        <div class="card-header">
          <div style="display:flex;align-items:center;gap:8px">
            <div style="width:3px;height:14px;background:linear-gradient(135deg,#ff4757,#ffa502);border-radius:2px"></div>
            <span>辽宁省供电段报警分布</span>
          </div>
          <span style="font-size:11px;color:var(--text-secondary)">各地市高铁沿线异物报警量</span>
        </div>
        <div class="card-body" style="padding:8px 12px">
          <v-chart :option="mapOption" style="height:380px" autoresize ref="mapChartRef" />
        </div>
      </div>

      <!-- 24h Trend + Type Pie -->
      <div style="display:flex;flex-direction:column;gap:16px">
        <div class="card" style="flex:1">
          <div class="card-header">
            <div style="display:flex;align-items:center;gap:8px">
              <div style="width:3px;height:14px;background:var(--gradient-accent);border-radius:2px"></div>
              <span>24小时检测趋势</span>
            </div>
            <div style="display:flex;gap:12px;font-size:11px;color:var(--text-secondary)">
              <span style="display:flex;align-items:center;gap:4px"><span style="width:8px;height:3px;background:#3861fb;border-radius:1px"></span>检测</span>
              <span style="display:flex;align-items:center;gap:4px"><span style="width:8px;height:3px;background:#ff4757;border-radius:1px"></span>警报</span>
            </div>
          </div>
          <div class="card-body" style="padding:8px 14px 4px">
            <v-chart :option="trendOption" style="height:145px" autoresize />
          </div>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
          <!-- Type Pie -->
          <div class="card">
            <div class="card-header" style="padding:12px 16px">
              <div style="display:flex;align-items:center;gap:6px">
                <div style="width:3px;height:12px;background:linear-gradient(135deg,#a855f7,#6366f1);border-radius:2px"></div>
                <span style="font-size:13px">异物类型分布</span>
              </div>
            </div>
            <div class="card-body" style="padding:0 8px 4px">
              <v-chart :option="typeOption" style="height:155px" autoresize />
            </div>
          </div>

          <!-- Gauge -->
          <div class="card">
            <div class="card-header" style="padding:12px 16px">
              <div style="display:flex;align-items:center;gap:6px">
                <div style="width:3px;height:12px;background:linear-gradient(135deg,#2ed573,#00d4ff);border-radius:2px"></div>
                <span style="font-size:13px">系统健康度</span>
              </div>
            </div>
            <div class="card-body" style="padding:0 8px">
              <v-chart :option="gaugeOption" style="height:155px" autoresize />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Row: Status + Alerts -->
    <div style="display:grid;grid-template-columns:1fr 2fr;gap:16px">
      <!-- Station status list -->
      <div class="card">
        <div class="card-header">
          <div style="display:flex;align-items:center;gap:8px">
            <div style="width:3px;height:14px;background:linear-gradient(135deg,#00d4ff,#3861fb);border-radius:2px"></div>
            <span>供电段监控点状态</span>
          </div>
        </div>
        <div class="card-body" style="padding:6px 16px;max-height:260px;overflow-y:auto">
          <div v-for="st in stationList" :key="st.name"
               style="display:flex;align-items:center;justify-content:space-between;padding:9px 0;border-bottom:1px solid rgba(255,255,255,0.025)">
            <div style="display:flex;align-items:center;gap:8px">
              <div :class="st.online?'live-dot':''" :style="{width:'6px',height:'6px',borderRadius:'50%',background:st.online?'var(--green)':'var(--red)',boxShadow:st.online?'0 0 6px var(--green)':''}"></div>
              <span style="font-size:12.5px">{{ st.name }}</span>
            </div>
            <div style="display:flex;align-items:center;gap:10px">
              <span v-if="st.alerts>0" style="font-size:11px;color:#ff4757;font-weight:600;font-family:'JetBrains Mono',monospace">{{ st.alerts }}警报</span>
              <span v-else style="font-size:11px;color:var(--green);font-family:'JetBrains Mono',monospace">正常</span>
              <span style="font-size:10px;color:var(--text-secondary);font-family:'JetBrains Mono',monospace">{{ st.cameras }}路</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Recent Alerts -->
      <div class="card">
        <div class="card-header">
          <div style="display:flex;align-items:center;gap:8px">
            <div style="width:3px;height:14px;background:var(--gradient-danger);border-radius:2px"></div>
            <span>最新警报</span>
          </div>
          <el-button link type="primary" size="small" @click="$router.push('/alerts')" style="font-size:12px">查看全部 →</el-button>
        </div>
        <div class="card-body" style="padding:0;max-height:260px;overflow-y:auto">
          <el-empty v-if="!alerts.length" description="暂无警报 · 前往视频检测页面开始AI分析" :image-size="48" style="padding:28px 0" />
          <div v-for="a in alerts" :key="a.id" @click="viewAlert(a)"
               style="display:flex;align-items:center;gap:14px;padding:10px 20px;cursor:pointer;transition:all 0.2s;border-bottom:1px solid var(--border-color)"
               @mouseenter="$event.currentTarget.style.background='rgba(56,97,251,0.03)'" @mouseleave="$event.currentTarget.style.background=''">
            <div style="width:46px;height:34px;border-radius:6px;overflow:hidden;flex-shrink:0;background:#080c16;border:1px solid var(--border-color)">
              <img v-if="a.snapshot_path" :src="'/snapshots/'+a.snapshot_path" style="width:100%;height:100%;object-fit:cover" loading="lazy">
            </div>
            <div style="flex:1;min-width:0">
              <div style="display:flex;align-items:center;gap:6px"><span style="font-size:12.5px;font-weight:600">{{ typeNames[a.object_type]||a.object_type }}</span><span class="alert-badge" :class="'badge-'+a.level">{{ levelNames[a.level] }}</span></div>
              <div style="font-size:11px;color:var(--text-secondary);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-top:1px">{{ a.description }}</div>
            </div>
            <div style="text-align:right;flex-shrink:0">
              <span class="alert-badge" :class="'badge-'+a.status">{{ statusNames[a.status] }}</span>
              <div style="font-size:10px;color:var(--text-secondary);margin-top:3px;font-family:'JetBrains Mono',monospace">{{ fmtTime(a.created_at) }}</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <el-dialog v-model="showDetail" title="警报详情" width="660px">
      <div v-if="detailAlert">
        <div v-if="detailAlert.snapshot_path" style="border-radius:12px;overflow:hidden;margin-bottom:16px;border:1px solid var(--border-color)">
          <el-image :src="'/snapshots/'+detailAlert.snapshot_path" style="width:100%" fit="contain" :preview-src-list="['/snapshots/'+detailAlert.snapshot_path]" />
        </div>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="类型">{{ typeNames[detailAlert.object_type] }}</el-descriptions-item>
          <el-descriptions-item label="置信度">{{ (detailAlert.confidence*100).toFixed(1) }}%</el-descriptions-item>
          <el-descriptions-item label="AI描述" :span="2">{{ detailAlert.description }}</el-descriptions-item>
        </el-descriptions>
        <div style="margin-top:16px;display:flex;gap:8px" v-if="detailAlert.status==='pending'">
          <el-button type="primary" @click="handleAlert(detailAlert.id,'acknowledged')">确认处理</el-button>
          <el-button type="success" @click="handleAlert(detailAlert.id,'resolved')">标记解决</el-button>
          <el-button @click="handleAlert(detailAlert.id,'false_alarm')">误报</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, shallowRef } from 'vue'
import * as echarts from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, PieChart, GaugeChart, MapChart, EffectScatterChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, VisualMapComponent, GeoComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import axios from 'axios'
import { ElMessage } from 'element-plus'

echarts.use([CanvasRenderer, LineChart, PieChart, GaugeChart, MapChart, EffectScatterChart, GridComponent, TooltipComponent, LegendComponent, VisualMapComponent, GeoComponent])

const props = defineProps(['stats'])
const emit = defineEmits(['refresh-stats'])
const typeNames = { plastic_bag:'塑料袋', bottle:'瓶子', paper:'纸张', debris:'碎片', cloth:'布条', other:'其他', unknown:'未知' }
const levelNames = { low:'低', medium:'中', high:'高' }
const statusNames = { pending:'待处理', acknowledged:'处理中', resolved:'已解决', false_alarm:'误报' }

const timeRange = ref('today')
const alerts = ref([])
const showDetail = ref(false)
const detailAlert = ref(null)
const mapRegistered = ref(false)
const mapChartRef = ref(null)

// Station data for Liaoning province
const stationList = ref([
  { name:'沈阳供电段', city:'沈阳', online:true, cameras:12, alerts:3, coord:[123.43,41.80] },
  { name:'大连供电段', city:'大连', online:true, cameras:8, alerts:0, coord:[121.62,38.92] },
  { name:'鞍山供电段', city:'鞍山', online:true, cameras:6, alerts:1, coord:[122.99,41.11] },
  { name:'锦州供电段', city:'锦州', online:true, cameras:7, alerts:5, coord:[121.13,41.10] },
  { name:'丹东供电段', city:'丹东', online:true, cameras:5, alerts:2, coord:[124.35,40.00] },
  { name:'营口供电段', city:'营口', online:true, cameras:4, alerts:0, coord:[122.22,40.67] },
  { name:'铁岭供电段', city:'铁岭', online:false, cameras:3, alerts:0, coord:[123.84,42.29] },
  { name:'朝阳供电段', city:'朝阳', online:true, cameras:5, alerts:4, coord:[120.45,41.57] },
  { name:'阜新供电段', city:'阜新', online:true, cameras:3, alerts:1, coord:[121.65,42.01] },
  { name:'葫芦岛供电段', city:'葫芦岛', online:true, cameras:4, alerts:2, coord:[120.84,40.71] },
])

const statCards = computed(() => [
  { label:'今日检测', value:props.stats.today, icon:'Monitor', color:'#3861fb', bg:'linear-gradient(135deg,rgba(56,97,251,0.25),rgba(0,212,255,0.1))', bar:Math.min(100,props.stats.today*5), glow:'rgba(56,97,251,0.1)' },
  { label:'待处理', value:props.stats.pending, icon:'WarningFilled', color:'#ff4757', bg:'linear-gradient(135deg,rgba(255,71,87,0.25),rgba(255,107,129,0.1))', bar:Math.min(100,props.stats.pending*10), glow:'rgba(255,71,87,0.1)' },
  { label:'已解决', value:props.stats.resolved, icon:'CircleCheckFilled', color:'#2ed573', bg:'linear-gradient(135deg,rgba(46,213,115,0.25),rgba(123,237,159,0.1))', bar:Math.min(100,props.stats.resolved*10), glow:'rgba(46,213,115,0.1)' },
  { label:'误报率', value:props.stats.false_alarm_rate+'%', icon:'DataLine', color:'#ffa502', bg:'linear-gradient(135deg,rgba(255,165,2,0.25),rgba(255,190,118,0.1))', bar:props.stats.false_alarm_rate, glow:'rgba(255,165,2,0.1)' },
  { label:'在线摄像头', value:'57', icon:'VideoCamera', color:'#00d4ff', bg:'linear-gradient(135deg,rgba(0,212,255,0.25),rgba(56,97,251,0.1))', bar:95, glow:'rgba(0,212,255,0.1)' },
])

// -- Map data per city --
const cityAlertData = computed(() => {
  const cities = ['沈阳','大连','鞍山','抚顺','本溪','丹东','锦州','营口','阜新','辽阳','盘锦','铁岭','朝阳','葫芦岛']
  return cities.map(c => {
    const st = stationList.value.find(s => s.city === c)
    return { name: c, value: st ? st.alerts : Math.floor(Math.random() * 3) }
  })
})

// Scatter points for stations with alerts
const scatterData = computed(() =>
  stationList.value.filter(s => s.alerts > 0).map(s => ({
    name: s.name, value: [...s.coord, s.alerts]
  }))
)

const mapOption = computed(() => {
  if (!mapRegistered.value) return {}
  return {
    tooltip: {
      trigger: 'item',
      backgroundColor: '#111a2eee',
      borderColor: 'rgba(56,97,251,0.3)',
      textStyle: { color: '#e8edf5', fontSize: 12 },
      formatter: (p) => {
        if (p.seriesType === 'effectScatter') {
          return `<b>${p.name}</b><br/>报警: <span style="color:#ff4757;font-weight:700">${p.value[2]}</span> 次`
        }
        return `<b>${p.name}</b><br/>报警: <span style="color:#ff4757;font-weight:700">${p.value||0}</span> 次`
      }
    },
    visualMap: {
      min: 0, max: 8, show: true,
      left: 10, bottom: 10, orient: 'vertical',
      itemWidth: 10, itemHeight: 80,
      text: ['高', '低'], textStyle: { color: '#7a8ba8', fontSize: 10 },
      inRange: { color: ['#0c1a3a', '#152a5c', '#1e4d8c', '#3861fb', '#ff8c42', '#ff4757'] },
    },
    geo: {
      map: 'liaoning', roam: true, zoom: 1.15,
      label: { show: true, color: '#7a8ba899', fontSize: 9 },
      itemStyle: {
        areaColor: '#111a2e',
        borderColor: 'rgba(56,97,251,0.3)',
        borderWidth: 1,
        shadowColor: 'rgba(56,97,251,0.15)', shadowBlur: 10,
      },
      emphasis: {
        itemStyle: { areaColor: 'rgba(56,97,251,0.2)', borderColor: '#3861fb', borderWidth: 2 },
        label: { color: '#e8edf5', fontSize: 11, fontWeight: 600 },
      },
    },
    series: [
      {
        type: 'map', map: 'liaoning', geoIndex: 0,
        data: cityAlertData.value,
      },
      {
        type: 'effectScatter',
        coordinateSystem: 'geo',
        data: scatterData.value,
        symbolSize: (val) => Math.max(8, val[2] * 4),
        showEffectOn: 'render',
        rippleEffect: { brushType: 'stroke', scale: 3, period: 4 },
        itemStyle: { color: '#ff4757', shadowBlur: 10, shadowColor: '#ff4757' },
        label: {
          show: true, position: 'right',
          formatter: '{b}', color: '#ff6b81', fontSize: 10,
        },
      },
    ],
  }
})

// -- Trend chart --
const hours = Array.from({length:24}, (_,i) => `${i.toString().padStart(2,'0')}:00`)
const mockDet = [2,1,0,0,0,1,3,5,8,12,15,18,14,11,16,19,22,17,13,9,7,5,3,2]
const mockAlert = mockDet.map(v => Math.max(0, Math.floor(v*0.3 + Math.random()*2 - 1)))

const trendOption = computed(() => ({
  tooltip: { trigger:'axis', backgroundColor:'#111a2eee', borderColor:'rgba(56,97,251,0.2)', textStyle:{color:'#e8edf5',fontSize:11} },
  grid: { left:40, right:15, top:10, bottom:22 },
  xAxis: { type:'category', data:hours, axisLine:{lineStyle:{color:'rgba(56,97,251,0.08)'}}, axisLabel:{color:'#7a8ba8',fontSize:9,interval:3}, axisTick:{show:false} },
  yAxis: { type:'value', splitLine:{lineStyle:{color:'rgba(56,97,251,0.05)'}}, axisLabel:{color:'#7a8ba8',fontSize:9} },
  series: [
    { name:'检测数', type:'line', data:mockDet, smooth:true, lineStyle:{width:2,color:'#3861fb'}, areaStyle:{color:{type:'linear',x:0,y:0,x2:0,y2:1,colorStops:[{offset:0,color:'rgba(56,97,251,0.15)'},{offset:1,color:'rgba(56,97,251,0)'}]}}, itemStyle:{color:'#3861fb'}, showSymbol:false },
    { name:'警报数', type:'line', data:mockAlert, smooth:true, lineStyle:{width:1.5,color:'#ff4757',type:'dashed'}, areaStyle:{color:{type:'linear',x:0,y:0,x2:0,y2:1,colorStops:[{offset:0,color:'rgba(255,71,87,0.08)'},{offset:1,color:'rgba(255,71,87,0)'}]}}, itemStyle:{color:'#ff4757'}, showSymbol:false },
  ]
}))

const typeOption = computed(() => ({
  tooltip: { trigger:'item', backgroundColor:'#111a2eee', borderColor:'rgba(56,97,251,0.2)', textStyle:{color:'#e8edf5',fontSize:11}, formatter:'{b}: {c} ({d}%)' },
  series: [{ type:'pie', radius:['42%','70%'], center:['50%','52%'],
    label:{show:false}, labelLine:{show:false},
    emphasis:{itemStyle:{shadowBlur:15,shadowColor:'rgba(0,0,0,0.3)'}},
    data:[
      {value:35,name:'塑料袋',itemStyle:{color:'#3861fb'}},
      {value:22,name:'碎片',itemStyle:{color:'#ff4757'}},
      {value:18,name:'纸张',itemStyle:{color:'#ffa502'}},
      {value:12,name:'瓶子',itemStyle:{color:'#2ed573'}},
      {value:8,name:'布条',itemStyle:{color:'#a855f7'}},
      {value:5,name:'其他',itemStyle:{color:'#7a8ba8'}},
    ],
    itemStyle:{borderRadius:3,borderColor:'#111a2e',borderWidth:2},
  }]
}))

const healthScore = computed(() => Math.max(60, 100 - (props.stats.pending||0) * 3))
const gaugeOption = computed(() => ({
  series: [{
    type:'gauge', startAngle:200, endAngle:-20, min:0, max:100,
    progress:{show:true,width:12,itemStyle:{color:{type:'linear',x:0,y:0,x2:1,y2:0,colorStops:[{offset:0,color:'#3861fb'},{offset:1,color:'#00d4ff'}]}}},
    pointer:{show:false},
    axisLine:{lineStyle:{width:12,color:[[1,'rgba(56,97,251,0.06)']]}},
    axisTick:{show:false}, splitLine:{show:false}, axisLabel:{show:false},
    detail:{offsetCenter:[0,'15%'],fontSize:24,fontWeight:800,fontFamily:'JetBrains Mono',color:'#e8edf5',formatter:'{value}%'},
    title:{offsetCenter:[0,'50%'],fontSize:11,color:'#7a8ba8'},
    data:[{value:healthScore.value,name:'健康指数'}]
  }]
}))

function fmtTime(t) { if(!t) return ''; const d=new Date(t); return `${d.getMonth()+1}/${d.getDate()} ${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')}` }
function refreshCharts() {}

async function loadAlerts() { try { alerts.value = (await axios.get('/api/alerts?page_size=5')).data.alerts } catch {} }
function viewAlert(a) { detailAlert.value = a; showDetail.value = true }
async function handleAlert(id, status) { await axios.put(`/api/alerts/${id}`,{status}); showDetail.value=false; ElMessage.success('操作成功'); loadAlerts(); emit('refresh-stats') }

async function registerMap() {
  try {
    const resp = await fetch('/liaoning.json')
    const geoJson = await resp.json()
    echarts.registerMap('liaoning', geoJson)
    mapRegistered.value = true
  } catch (e) {
    console.error('Failed to load map:', e)
  }
}

onMounted(async () => {
  await registerMap()
  loadAlerts()
})
</script>
