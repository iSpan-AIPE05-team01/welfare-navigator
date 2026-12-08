<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
import type { ChatMode, ChatSource, ChatTurn } from './types/api'
import { sendChat } from './services/chatService'
const input = ref(''), selected = ref('全部'), large = ref(false)
const showLoginNotice = ref(false)
type UiMessage = { role: 'user' | 'assistant'; text: string; mode?: ChatMode; sources?: ChatSource[]; error?: boolean; resend?: boolean }
const messages = ref<UiMessage[]>([])
const field = ref<HTMLTextAreaElement | null>(null)
const MODES: ChatMode[] = ['baseline', 'rag']
const MODE_LABEL: Record<ChatMode, string> = { baseline: '無 RAG', rag: '有 RAG' }
const MODE_HINT: Record<ChatMode, string> = {
  baseline: '直接由模型回答，不提供檢索資料，也不附來源。',
  rag: '先檢索再回答。資料範圍：6 筆中央政府福利示範資料（居住 2、育兒 1、長者 2、就業 1），不是完整福利資料庫。',
}
const mode = ref<ChatMode>('rag'), loading = ref(false)
// 記住上一題送出時的問題與歷史，切換模式後重送才會是「同一題、相同歷史」
const lastRequest = ref<{ message: string; history: ChatTurn[] } | null>(null)
const topics = [ {icon:'⌂',name:'居住與租屋',text:'讓每一個家，都能安穩落腳',keywords:/租|房|住/}, {icon:'♡',name:'育兒與家庭',text:'陪伴孩子，也支持照顧者',keywords:/孩|育|孕|家庭/}, {icon:'☀',name:'長者與照顧',text:'把照顧的路，走得更安心',keywords:/老|長者|照顧|長照/}, {icon:'↗',name:'工作與就學',text:'為下一步，找到新的可能',keywords:/工作|失業|學|職/} ]
const filtered = computed(()=>selected.value==='全部'?topics:topics.filter(t=>t.name===selected.value))
function focusChat(){ document.getElementById('explore')?.scrollIntoView({behavior:'smooth'}); field.value?.focus() }
function example(text:string){input.value=text;focusChat()}
// 失敗訊息與「同題重送」的比較回答不放進之後的對話歷史
function historyFrom(list: UiMessage[]): ChatTurn[] {
  return list.filter(m => !m.error && !m.resend).map(m => ({ role: m.role, content: m.text })).slice(-10)
}
async function scrollToConversation() {
  await nextTick()
  document.getElementById('conversation')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}
async function ask(message: string, history: ChatTurn[], resend = false) {
  const usedMode = mode.value
  loading.value = true
  await scrollToConversation()
  try {
    const res = await sendChat({ message, history, mode: usedMode })
    messages.value.push({ role: 'assistant', text: res.reply, mode: usedMode, sources: res.sources, resend })
  } catch (error) {
    const text = error instanceof Error ? error.message : '發生未知錯誤，請稍後再試'
    messages.value.push({ role: 'assistant', text, mode: usedMode, error: true, resend })
  } finally {
    loading.value = false
    await scrollToConversation()
  }
}
async function send() {
  const text = input.value.trim()
  if (!text || loading.value) return
  const history = historyFrom(messages.value)
  messages.value.push({ role: 'user', text })
  input.value = ''
  lastRequest.value = { message: text, history }
  await ask(text, history)
}
async function resendLast() {
  if (!lastRequest.value || loading.value) return
  await ask(lastRequest.value.message, lastRequest.value.history, true)
}
function clearChat() { messages.value = []; lastRequest.value = null }
</script>
<template>
<div :class="{large}">
<a class="skip" href="#main">跳至主要內容</a>
<header>
  <a class="brand" href="#" aria-label="福利導航首頁">
    <img class="logo" src="/logo.png" alt="Welfare Navigator 福利導航">
  </a>
  <nav aria-label="主選單">
    <a href="#resources">福利探索</a>
    <a href="#guide">使用指南</a>
    <a href="#about">關於我們</a>
  </nav>
  <div class="header-actions">
    <button class="text-button" @click="large = !large" :aria-pressed="large">
      {{ large ? '標準字體' : 'Aa 大字體' }}
    </button>
    <div class="google-login">
      <button
        class="google-login-button"
        type="button"
        :aria-expanded="showLoginNotice"
        aria-controls="google-login-notice"
        @click="showLoginNotice = !showLoginNotice"
        @keydown.esc="showLoginNotice = false"
      >使用 Google 帳號登入</button>
      <div id="google-login-notice" role="status">
        <p v-if="showLoginNotice" class="login-notice">Google 登入尚未開放，目前可以直接探索福利資源。</p>
      </div>
    </div>
  </div>
</header>
<main id="main">
<section class="hero" id="explore"><div class="eyebrow"><span></span> YOUR WELFARE GUIDE</div><h1>每一種生活，<br>都值得<span class="highlight">多一份支持。</span></h1><p class="intro">不用先懂複雜的福利制度。從你的故事開始，<br class="desktop">我們陪你一起，找到適合的方向。</p><div class="mascot"><span>嗨，我在這裡！</span><img src="/mascot.png" alt="福利導航的貓咪吉祥物"></div>
<div class="chat"><div class="chat-title"><span class="spark">✦</span><strong>最近，有什麼想讓我們幫忙的事？</strong><span class="demo">試用版</span></div>
<div class="mode-row">
  <div class="mode-switch" role="radiogroup" aria-label="回答模式">
    <button v-for="m in MODES" :key="m" type="button" role="radio" :aria-checked="mode === m" :class="{ active: mode === m }" :disabled="loading" @click="mode = m">{{ MODE_LABEL[m] }}</button>
  </div>
  <p class="mode-hint">{{ MODE_HINT[mode] }}</p>
</div>
<p class="trial-notice" role="note">⚠ 試用內容會送到 OpenAI 產生回答，請勿輸入姓名、身分證字號、電話、地址等個人資料。本服務不會把對話寫進資料庫或日誌。</p>
<div v-if="messages.length || loading" id="conversation" class="messages" aria-live="polite">
  <div v-for="(m, i) in messages" :key="i" :class="['bubble', m.role, { error: m.error }]">
    <b>{{ m.role === 'user' ? '你' : '福利小幫手' }}<span v-if="m.role === 'assistant' && m.mode" class="tag">{{ MODE_LABEL[m.mode] }}</span><span v-if="m.resend" class="tag">同題重送</span><span v-if="m.error" class="tag tag-error">失敗</span></b>
    <p>{{ m.text }}</p>
    <ol v-if="m.sources?.length" class="sources" aria-label="回答使用的資料來源">
      <li v-for="(s, n) in m.sources" :key="s.welfare_id"><span>[{{ n + 1 }}]</span><div><a :href="s.source_url" target="_blank" rel="noopener noreferrer">{{ s.title }} ↗</a><small>{{ s.snippet }}</small></div></li>
    </ol>
    <p v-else-if="m.mode === 'rag' && !m.error && m.role === 'assistant'" class="no-source">本次在示範資料中沒有找到相符項目，沒有取用任何資料。</p>
  </div>
  <p v-if="loading" class="bubble assistant loading" role="status"><b>福利小幫手</b>正在整理回答（{{ MODE_LABEL[mode] }}）…</p>
  <div class="chat-actions">
    <button class="text-button" type="button" :disabled="!lastRequest || loading" @click="resendLast">以「{{ MODE_LABEL[mode] }}」重送上一題</button>
    <button class="text-button" type="button" :disabled="loading" @click="clearChat">清除對話</button>
  </div>
</div>
<form @submit.prevent="send"><label class="sr-only" for="story">描述你的生活情況</label><textarea ref="field" id="story" v-model="input" maxlength="2000" placeholder="例如：我剛搬到台北工作，租金負擔有點大，想知道有哪些協助……" @keydown.ctrl.enter.prevent="send"></textarea><div class="form-bottom"><span>用自己的話說就好，我們一起找方向。</span><button class="dark" :disabled="!input.trim() || loading" type="submit">{{ loading ? '回答中…' : '開始對話' }} <span>↗</span></button></div></form></div>
<div class="examples"><span>也可以這樣開始</span><button @click="example('我想了解租屋相關的協助')">租屋負擔有點大 ↗</button><button @click="example('家裡有長輩需要照顧')">想幫家人找照顧資源 ↗</button><button @click="example('剛有小孩，有哪些育兒支持？')">新手爸媽可以申請什麼？ ↗</button></div><p class="privacy">♧ 不需要提供姓名或身分證字號 · 對話只暫存在這個頁面，重新整理就會清除</p></section>
<section id="resources" class="resources"><div class="section-head"><div><div class="eyebrow">SUPPORT FOR EVERYDAY LIFE</div><h2>從你在意的生活開始</h2></div><label>探索主題 <select v-model="selected"><option>全部</option><option v-for="t in topics" :key="t.name">{{t.name}}</option></select></label></div><div class="cards"><button v-for="(t,i) in filtered" :key="t.name" class="card" @click="example('我想了解'+t.name+'的福利資源')"><div class="card-top"><span class="icon">{{t.icon}}</span><span>↗</span></div><h3>{{t.name}}</h3><p>{{t.text}}</p><span class="card-number">0{{i+1}} / 探索相關資源</span></button></div></section>
<section id="guide" class="guide"><div><div class="eyebrow">A LITTLE HELP, EVERY STEP</div><h2>把複雜的事，<br>一步一步變簡單。</h2><p>找到方向，是獲得支持的第一步。</p></div><ol><li><span>01</span><div><h3>說說你的情況</h3><p>從生活需求出發，不知道福利名稱也沒關係。</p></div></li><li><span>02</span><div><h3>探索可能的支持</h3><p>釐清需要的協助，再向官方確認申請資格。</p></div></li><li><span>03</span><div><h3>準備好，走下一步</h3><p>依主管機關公告備妥文件，前往官方管道申請。</p></div></li></ol></section>
<section id="about" class="about"><span>✦</span><h2>讓資源更靠近，讓生活更有方向。</h2><p>福利導航希望用更容易理解的方式，陪你認識生活中的支持資源。</p><a href="https://bujutong.org/" target="_blank" rel="noopener noreferrer">前往補助通了解福利資訊 ↗</a></section>
</main><footer><strong>福利導航 Welfare Navigator</strong><p>聊天試用版本 · 回答由 AI 生成，僅供參考<br>實際資格與申請資訊，請以主管機關最新公告為準。</p><a href="#">回到頂端 ↑</a></footer>
</div>
</template>