<template>
  <div style="max-width:750px" class="animate-fade-up">
    <!-- Provider Selection -->
    <div class="card" style="margin-bottom:20px">
      <div class="card-header">
        <div style="display:flex;align-items:center;gap:8px">
          <div style="width:3px;height:14px;background:var(--gradient-accent);border-radius:2px"></div>
          <span>AI 推理引擎配置</span>
        </div>
      </div>
      <div class="card-body">
        <el-alert title="选择 AI 视觉推理引擎，配置对应的 API Key。系统将使用选定的引擎分析监控画面识别异物。" type="info" :closable="false" show-icon style="margin-bottom:20px" />

        <!-- Provider tabs -->
        <el-tabs v-model="form.provider" type="border-card" style="--el-bg-color-overlay:var(--bg-card);margin-bottom:20px">
          <el-tab-pane v-for="(p, key) in providers" :key="key" :name="key">
            <template #label>
              <div style="display:flex;align-items:center;gap:6px">
                <div :style="{width:'8px',height:'8px',borderRadius:'50%',background: form['api_key_'+key] ? 'var(--green)' : 'var(--text-secondary)'}"></div>
                <span>{{ p.name }}</span>
              </div>
            </template>

            <div style="padding:8px 0">
              <el-form label-width="120px" label-position="right">
                <el-form-item label="API Key">
                  <el-input v-model="form['api_key_'+key]" :type="showKey[key] ? 'text' : 'password'"
                    :placeholder="keyPlaceholders[key]" clearable style="max-width:500px">
                    <template #append>
                      <el-button @click="showKey[key]=!showKey[key]">
                        <el-icon><View v-if="!showKey[key]" /><Hide v-else /></el-icon>
                      </el-button>
                    </template>
                  </el-input>
                </el-form-item>
                <el-form-item label="模型">
                  <el-select v-model="form['model_'+key]" style="max-width:300px">
                    <el-option v-for="m in p.models" :key="m" :label="m" :value="m" />
                  </el-select>
                </el-form-item>
                <el-form-item v-if="key==='qwen'" label="获取方式">
                  <el-link type="primary" href="https://dashscope.console.aliyun.com/apiKey" target="_blank">
                    阿里云 DashScope 控制台 → 创建 API Key
                  </el-link>
                  <div style="font-size:12px;color:var(--text-secondary);margin-top:4px">注册后有免费额度，国内直接访问</div>
                </el-form-item>
                <el-form-item v-if="key==='claude'" label="获取方式">
                  <el-link type="primary" href="https://console.anthropic.com/settings/keys" target="_blank">
                    Anthropic Console → API Keys
                  </el-link>
                </el-form-item>
                <el-form-item v-if="key==='openai'" label="获取方式">
                  <el-link type="primary" href="https://platform.openai.com/api-keys" target="_blank">
                    OpenAI Platform → API Keys
                  </el-link>
                </el-form-item>
              </el-form>
            </div>
          </el-tab-pane>
        </el-tabs>

        <!-- Sample interval -->
        <el-form label-width="120px" style="margin-bottom:12px">
          <el-form-item label="采样间隔">
            <el-input-number v-model="form.sample_interval" :min="1" :max="50" />
            <span style="margin-left:8px;font-size:12px;color:var(--text-secondary)">每 N 帧调用一次AI（越小越精准，费用越高）</span>
          </el-form-item>
        </el-form>

        <div style="display:flex;gap:8px">
          <el-button type="primary" @click="save" :loading="saving" style="min-width:100px">
            <el-icon style="margin-right:4px"><Check /></el-icon>保存设置
          </el-button>
          <el-button @click="testApi" :loading="testing">
            <el-icon style="margin-right:4px"><Connection /></el-icon>测试当前引擎
          </el-button>
        </div>
      </div>
    </div>

    <!-- System info -->
    <div class="card">
      <div class="card-header">
        <div style="display:flex;align-items:center;gap:8px">
          <div style="width:3px;height:14px;background:linear-gradient(135deg,#a855f7,#6366f1);border-radius:2px"></div>
          <span>关于系统</span>
        </div>
      </div>
      <div class="card-body">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="系统">ForeignGuard 智能异物检测监控系统 v3.0</el-descriptions-item>
          <el-descriptions-item label="当前引擎">
            <el-tag type="primary" effect="dark" size="small">{{ providers[form.provider]?.name || form.provider }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="支持引擎">通义千问 Qwen-VL · Claude Vision · OpenAI GPT-4V</el-descriptions-item>
          <el-descriptions-item label="前端">Vue 3 + Vite + Element Plus + ECharts</el-descriptions-item>
          <el-descriptions-item label="后端">FastAPI + Python + OpenCV</el-descriptions-item>
          <el-descriptions-item label="检测能力">塑料袋、瓶子、纸张、碎片、布条等异物</el-descriptions-item>
        </el-descriptions>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const providers = ref({})
const form = reactive({
  provider: 'qwen',
  api_key_qwen: '', api_key_claude: '', api_key_openai: '',
  model_qwen: 'qwen-vl-max', model_claude: 'claude-sonnet-4-20250514', model_openai: 'gpt-4o',
  sample_interval: 5,
})
const showKey = reactive({ qwen: false, claude: false, openai: false })
const keyPlaceholders = { qwen: 'sk-...', claude: 'sk-ant-api03-...', openai: 'sk-...' }
const saving = ref(false)
const testing = ref(false)

async function load() {
  try {
    const r = await axios.get('/api/settings')
    const d = r.data
    form.provider = d.provider || 'qwen'
    form.api_key_qwen = d.api_key_qwen || ''
    form.api_key_claude = d.api_key_claude || ''
    form.api_key_openai = d.api_key_openai || ''
    form.model_qwen = d.model_qwen || 'qwen-vl-max'
    form.model_claude = d.model_claude || 'claude-sonnet-4-20250514'
    form.model_openai = d.model_openai || 'gpt-4o'
    form.sample_interval = parseInt(d.sample_interval) || 5
    providers.value = d.providers || {}
  } catch {}
}

async function save() {
  saving.value = true
  try {
    await axios.put('/api/settings', { ...form })
    ElMessage.success('设置已保存')
  } catch { ElMessage.error('保存失败') }
  saving.value = false
}

async function testApi() {
  const key = form['api_key_' + form.provider]
  if (!key) { ElMessage.warning('请先填写当前引擎的 API Key'); return }
  testing.value = true
  try {
    await save()
    // Quick test: analyze first frame of first video
    const videos = (await axios.get('/api/videos')).data
    if (!videos.length) { ElMessage.warning('没有可用的视频文件'); testing.value = false; return }
    const r = await axios.post('/api/analyze', {
      filename: videos[0].filename,
      provider: form.provider,
      api_key: key,
      model: form['model_' + form.provider],
      frame_indices: [0],
      sample_interval: 999,
    }, { timeout: 60000 })
    if (r.data.results?.[0]?.error) {
      ElMessage.error('API 调用失败: ' + r.data.results[0].error)
    } else {
      ElMessage.success(`测试成功！场景: ${r.data.results?.[0]?.scene || '分析完成'}`)
    }
  } catch (e) {
    ElMessage.error('测试失败: ' + (e.response?.data?.detail || e.message))
  }
  testing.value = false
}

onMounted(load)
</script>
