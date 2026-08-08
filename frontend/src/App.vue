<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

const crews = ref([])
const crew = ref('board')
const models = ref([])
const model = ref('gemini')
const input = ref('')
const jobs = ref([])
const sel = ref(null)
let timer = null

const ROLE_ORDER = ['CMO', 'CFO', 'CTO', 'COO', 'CEO']
const ROLE_DESC = {
  CMO: 'Marketing & akuisisi',
  CFO: 'Keuangan & harga',
  CTO: 'Produk & teknologi',
  COO: 'Operasional & delivery',
  CEO: 'Keputusan akhir + action items',
}

// Board menyimpan hasil sebagai JSON {role: teks}. Untuk crew lain, null -> teks biasa.
function boardRoles(job) {
  if (!job || job.crew !== 'board' || !job.result) return null
  try {
    const d = JSON.parse(job.result)
    return ROLE_ORDER.filter((r) => d[r]).map((r) => ({ role: r, desc: ROLE_DESC[r], text: d[r] }))
  } catch {
    return null
  }
}

const roles = computed(() => boardRoles(sel.value))
const cLevels = computed(() => (roles.value ? roles.value.filter((r) => r.role !== 'CEO') : []))
const ceo = computed(() => (roles.value ? roles.value.find((r) => r.role === 'CEO') : null))

async function refresh() {
  jobs.value = await (await fetch('/api/jobs')).json()
  if (sel.value) {
    const fresh = jobs.value.find((j) => j.id === sel.value.id)
    if (fresh) sel.value = fresh
  }
}

async function del(j) {
  if (!confirm(`Hapus job ${j.id}?`)) return
  await fetch(`/api/jobs/${j.id}`, { method: 'DELETE' })
  if (sel.value && sel.value.id === j.id) sel.value = null
  await refresh()
}

async function submit() {
  const r = await fetch('/api/jobs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ crew: crew.value, input: input.value, model: model.value }),
  })
  const job = await r.json()
  input.value = ''
  await refresh()
  sel.value = jobs.value.find((j) => j.id === job.id) || job
}

// --- Input suara (speech-to-text via Web Speech API; Chrome/Edge/Safari) ---
const listening = ref(false)
let rec = null

function toggleMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SR) {
    alert('Browser ini tidak mendukung input suara. Pakai Chrome/Edge/Safari.')
    return
  }
  if (listening.value) {
    rec?.stop()
    return
  }
  rec = new SR()
  rec.lang = 'id-ID'
  rec.interimResults = true
  rec.continuous = false
  const base = input.value ? input.value.trimEnd() + ' ' : ''
  rec.onresult = (e) => {
    let txt = ''
    for (let i = 0; i < e.results.length; i++) txt += e.results[i][0].transcript
    input.value = base + txt
  }
  rec.onend = () => { listening.value = false }
  rec.onerror = () => { listening.value = false }
  listening.value = true
  rec.start()
}

onMounted(async () => {
  crews.value = await (await fetch('/api/crews')).json()
  models.value = await (await fetch('/api/models')).json()
  if (models.value.length) model.value = models.value[0]
  await refresh()
  timer = setInterval(refresh, 2000)
})
onUnmounted(() => {
  clearInterval(timer)
  window.speechSynthesis?.cancel()
  rec?.stop()
})

// --- Speaker (text-to-speech via Web Speech API browser, native, tanpa backend) ---
const speaking = ref(false)

function currentText() {
  if (!sel.value) return ''
  if (sel.value.status === 'error') return sel.value.error || ''
  if (roles.value) return roles.value.map((r) => `${r.role}. ${r.text}`).join('. ')
  return sel.value.result || ''
}

function toggleSpeak() {
  const synth = window.speechSynthesis
  if (!synth) {
    alert('Browser ini tidak mendukung text-to-speech.')
    return
  }
  if (speaking.value || synth.speaking) {
    synth.cancel()
    speaking.value = false
    return
  }
  const text = currentText()
  if (!text) return
  const u = new SpeechSynthesisUtterance(text)
  u.lang = 'id-ID'
  // ponytail: voice list bisa kosong sampai event voiceschanged; kalau ada voice id-* pakai, kalau tidak biar browser pilih dari lang.
  const idVoice = synth.getVoices().find((v) => v.lang && v.lang.toLowerCase().startsWith('id'))
  if (idVoice) u.voice = idVoice
  u.onend = () => { speaking.value = false }
  u.onerror = () => { speaking.value = false }
  speaking.value = true
  synth.speak(u)
}
</script>

<template>
  <header>
    <h1>Aipreneur Crew Dashboard</h1>
    <p>Submit job ke crew (async via queue), pantau statusnya, lihat hasilnya.</p>
  </header>

  <div class="wrap">
    <div class="left">
      <label>Crew</label>
      <select v-model="crew">
        <option v-for="c in crews" :key="c" :value="c">{{ c }}</option>
      </select>

      <label>Model</label>
      <select v-model="model">
        <option v-for="m in models" :key="m" :value="m">{{ m }}</option>
      </select>

      <label>Input (brief / pertanyaan)</label>
      <textarea v-model="input" placeholder="mis. haruskah kita naikkan harga program 60 hari?" />

      <button type="button" class="mic" :class="{ on: listening }" @click="toggleMic">
        {{ listening ? '● Merekam… (klik untuk stop)' : '🎤 Isi dengan suara' }}
      </button>

      <button :disabled="!input.trim()" @click="submit">Jalankan crew</button>

      <div class="jobs">
        <label>Job terbaru</label>
        <div v-if="!jobs.length" class="empty">Belum ada job.</div>
        <div
          v-for="j in jobs"
          :key="j.id"
          class="job"
          :class="{ sel: sel && sel.id === j.id }"
          @click="sel = j"
        >
          <div class="row">
            <span class="crew">{{ j.crew }}<span v-if="j.model" class="mtag">· {{ j.model }}</span></span>
            <span class="right-side">
              <span class="badge" :class="j.status">{{ j.status }}</span>
              <button class="del" title="Hapus job" @click.stop="del(j)">✕</button>
            </span>
          </div>
          <div class="inp">{{ j.input || '(tanpa input)' }}</div>
        </div>
      </div>
    </div>

    <div class="right">
      <div v-if="!sel" class="empty">Pilih job untuk lihat hasilnya.</div>
      <template v-else>
        <label>
          {{ sel.crew }}<span v-if="sel.model"> · {{ sel.model }}</span> · {{ sel.id }} ·
          <span class="badge" :class="sel.status">{{ sel.status }}</span>
        </label>

        <button v-if="currentText()" class="speak" @click="toggleSpeak">
          {{ speaking ? '⏹ Stop' : '🔊 Bacakan' }}
        </button>

        <div v-if="sel.status === 'error'" class="result err">{{ sel.error }}</div>

        <!-- Board: kartu per C-level + keputusan CEO -->
        <template v-else-if="roles">
          <div class="grid">
            <div v-for="r in cLevels" :key="r.role" class="card">
              <div class="card-h">
                <span class="role">{{ r.role }}</span>
                <span class="role-desc">{{ r.desc }}</span>
              </div>
              <div class="card-b">{{ r.text }}</div>
            </div>
          </div>
          <div v-if="ceo" class="card ceo">
            <div class="card-h">
              <span class="role">CEO</span>
              <span class="role-desc">{{ ROLE_DESC.CEO }}</span>
            </div>
            <div class="card-b">{{ ceo.text }}</div>
          </div>
        </template>

        <!-- Crew lain: teks biasa -->
        <div v-else-if="sel.result" class="result">{{ sel.result }}</div>
        <div v-else class="empty">Menunggu hasil… (job masih {{ sel.status }})</div>
      </template>
    </div>
  </div>
</template>

<style scoped>
header { padding:18px 24px; border-bottom:1px solid var(--line); }
header h1 { margin:0; font-size:18px; }
header p { margin:4px 0 0; color:var(--mut); font-size:13px; }
.wrap { display:grid; grid-template-columns:380px 1fr; height:calc(100vh - 63px); }
.left { border-right:1px solid var(--line); padding:20px; overflow:auto; }
.right { padding:20px; overflow:auto; }
label { display:block; font-size:13px; color:var(--mut); margin:14px 0 6px; }
select, textarea, button {
  width:100%; background:var(--card); color:var(--tx);
  border:1px solid var(--line); border-radius:8px; padding:10px 12px;
  font-size:14px; font-family:inherit;
}
textarea { min-height:110px; resize:vertical; }
button {
  margin-top:16px; background:var(--acc); border-color:var(--acc);
  color:#fff; font-weight:600; cursor:pointer;
}
button:disabled { opacity:.5; cursor:not-allowed; }
.jobs { margin-top:26px; }
.job {
  border:1px solid var(--line); border-radius:8px; padding:10px 12px;
  margin-bottom:8px; cursor:pointer; background:var(--card);
}
.job.sel { border-color:var(--acc); }
.job .row { display:flex; justify-content:space-between; align-items:center; }
.job .row .right-side { display:flex; align-items:center; gap:8px; }
.del { width:auto; margin:0; padding:2px 7px; background:transparent; border:1px solid var(--line); color:var(--mut); border-radius:6px; font-size:12px; line-height:1; cursor:pointer; }
.del:hover { border-color:#c0392b; color:#c0392b; }
.job .crew { font-weight:600; font-size:13px; }
.job .mtag { color:var(--mut); font-weight:400; margin-left:4px; }
.job .inp {
  color:var(--mut); font-size:12px; margin-top:4px;
  overflow:hidden; text-overflow:ellipsis; white-space:nowrap;
}
.badge { font-size:11px; padding:2px 8px; border-radius:999px; text-transform:uppercase; }
.queued { background:#eceef2; color:#4a4f5a; }
.running { background:#fff3d6; color:#8a6d1a; }
.done { background:#d8f5e0; color:#1c7a3a; }
.error { background:#ffe1e1; color:#c0392b; }

/* board cards */
.grid { display:grid; grid-template-columns:repeat(2, 1fr); gap:12px; }
.card {
  background:var(--card); border:1px solid var(--line); border-radius:10px;
  padding:14px; overflow:hidden;
}
.card.ceo { margin-top:12px; border-color:var(--acc); }
.card-h { display:flex; align-items:baseline; gap:10px; margin-bottom:8px; }
.card-h .role { font-weight:700; font-size:14px; color:var(--acc); }
.card.ceo .card-h .role { color:#1c7a3a; }
.card-h .role-desc { font-size:12px; color:var(--mut); }
.card-b { white-space:pre-wrap; font-size:13px; line-height:1.5; }

.result {
  white-space:pre-wrap; background:var(--card); border:1px solid var(--line);
  border-radius:8px; padding:16px; font-size:14px; line-height:1.55;
}
.mic {
  width:auto; margin:10px 0 0; padding:6px 14px;
  background:transparent; border:1px solid var(--line); color:var(--tx);
  border-radius:8px; font-size:13px; cursor:pointer;
}
.mic.on { border-color:#c0392b; color:#c0392b; }
.speak {
  width:auto; margin:0 0 14px; padding:6px 14px;
  background:transparent; border:1px solid var(--acc); color:var(--acc);
  border-radius:8px; font-size:13px; font-weight:600; cursor:pointer;
}
.err { color:#c0392b; }
.empty { color:var(--mut); font-size:14px; }
</style>
