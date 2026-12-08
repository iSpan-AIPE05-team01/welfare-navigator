<script setup lang="ts">
import { ref, computed, nextTick, onMounted } from 'vue'
import type { AuthUser, ChatMode, ChatSource, ChatTurn } from './types/api'
import { sendChat } from './services/chatService'
import { loadGoogleScript, loginWithGoogle } from './services/authService'
const input = ref(''), selected = ref('全部'), large = ref(false)
const showLoginNotice = ref(false)

// ===== Google 登入 =====
// token 只放在記憶體：重新整理就登出。要不要存進瀏覽器，等組內決定（合約待決問題 #4）
const user = ref<AuthUser | null>(null)
const accessToken = ref<string | null>(null)
const googleReady = ref(false), loggingIn = ref(false)
const loginMessage = ref('')
const googleButton = ref<HTMLElement | null>(null)

async function handleCredential(credential: string) {
  loggingIn.value = true
  loginMessage.value = ''
  try {
    const res = await loginWithGoogle(credential)
    user.value = res.user
    accessToken.value = res.access_token
  } catch (error) {
    loginMessage.value = error instanceof Error ? error.message : '登入失敗，請稍後再試'
  } finally {
    loggingIn.value = false
  }
}
function logout() {
  user.value = null
  accessToken.value = null
  window.google?.accounts.id.disableAutoSelect()
}
onMounted(async () => {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID
  if (!clientId) return // 沒設定就維持原本的「尚未開放」按鈕
  try {
    await loadGoogleScript()
    window.google!.accounts.id.initialize({ client_id: clientId, callback: r => handleCredential(r.credential) })
    googleReady.value = true
    await nextTick()
    if (googleButton.value) {
      window.google!.accounts.id.renderButton(googleButton.value, {
        type: 'standard', theme: 'outline', size: 'large', shape: 'pill', text: 'signin_with', locale: 'zh-TW',
      })
    }
  } catch (error) {
    loginMessage.value = error instanceof Error ? error.message : 'Google 登入元件載入失敗'
  }
})
type UiMessage = { role: 'user' | 'assistant'; text: string; sources?: ChatSource[]; error?: boolean }
const messages = ref<UiMessage[]>([])
const field = ref<HTMLTextAreaElement | null>(null)
// RAG 系統尚未串接，先直接請模型回答；串好後改成 'rag' 即可，畫面不用改
const CHAT_MODE: ChatMode = 'baseline'
const loading = ref(false)
const topics = [ {icon:'⌂',name:'居住與租屋',text:'讓每一個家，都能安穩落腳',keywords:/租|房|住/}, {icon:'♡',name:'育兒與家庭',text:'陪伴孩子，也支持照顧者',keywords:/孩|育|孕|家庭/}, {icon:'☀',name:'長者與照顧',text:'把照顧的路，走得更安心',keywords:/老|長者|照顧|長照/}, {icon:'↗',name:'工作與就學',text:'為下一步，找到新的可能',keywords:/工作|失業|學|職/} ]
const filtered = computed(()=>selected.value==='全部'?topics:topics.filter(t=>t.name===selected.value))
function focusChat(){ document.getElementById('explore')?.scrollIntoView({behavior:'smooth'}); field.value?.focus() }
function example(text:string){input.value=text;focusChat()}
// 失敗訊息不放進之後的對話歷史，以免模型以為那是自己說過的話
function historyFrom(list: UiMessage[]): ChatTurn[] {
  return list.filter(m => !m.error).map(m => ({ role: m.role, content: m.text })).slice(-10)
}
async function scrollToConversation() {
  await nextTick()
  document.getElementById('conversation')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}
async function send() {
  const text = input.value.trim()
  if (!text || loading.value) return
  const history = historyFrom(messages.value)
  messages.value.push({ role: 'user', text })
  input.value = ''
  loading.value = true
  await scrollToConversation()
  try {
    const res = await sendChat({ message: text, history, mode: CHAT_MODE })
    messages.value.push({ role: 'assistant', text: res.reply, sources: res.sources })
  } catch (error) {
    const reason = error instanceof Error ? error.message : '發生未知錯誤，請稍後再試'
    messages.value.push({ role: 'assistant', text: reason, error: true })
    if (!input.value) input.value = text // 把問題放回輸入框，按一下就能重送
  } finally {
    loading.value = false
    await scrollToConversation()
  }
}
function clearChat() { messages.value = [] }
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
      <div v-if="user" class="user-chip">
        <img v-if="user.picture_url" :src="user.picture_url" alt="" referrerpolicy="no-referrer">
        <span>{{ user.name || user.email }}</span>
        <button class="text-button" type="button" @click="logout">登出</button>
      </div>
      <div v-show="googleReady && !user" ref="googleButton" :aria-busy="loggingIn"></div>
      <button
        v-if="!googleReady && !user"
        class="google-login-button"
        type="button"
        :aria-expanded="showLoginNotice"
        aria-controls="google-login-notice"
        @click="showLoginNotice = !showLoginNotice"
        @keydown.esc="showLoginNotice = false"
      >使用 Google 帳號登入</button>
      <div id="google-login-notice" role="status">
        <p v-if="loggingIn" class="login-notice">登入中…</p>
        <p v-else-if="loginMessage" class="login-notice login-error">{{ loginMessage }}</p>
        <p v-else-if="showLoginNotice && !googleReady" class="login-notice">Google 登入尚未開放，目前可以直接探索福利資源。</p>
      </div>
    </div>
  </div>
</header>
<main id="main">
<section class="hero" id="explore"><div class="eyebrow"><span></span> YOUR WELFARE GUIDE</div><h1>每一種生活，<br>都值得<span class="highlight">多一份支持。</span></h1><p class="intro">不用先懂複雜的福利制度。從你的故事開始，<br class="desktop">我們陪你一起，找到適合的方向。</p><div class="mascot"><span>嗨，我在這裡！</span><img src="/mascot.png" alt="福利導航的貓咪吉祥物"></div>
<div class="chat"><div class="chat-title"><span class="spark">✦</span><strong>最近，有什麼想讓我們幫忙的事？</strong><span class="demo">試用版</span></div>
<p class="trial-notice" role="note">⚠ 試用內容會送到 OpenAI 產生回答，請勿輸入姓名、身分證字號、電話、地址等個人資料。本服務不會把對話寫進資料庫或日誌。</p>
<div v-if="messages.length || loading" id="conversation" class="messages" aria-live="polite">
  <div v-for="(m, i) in messages" :key="i" :class="['bubble', m.role, { error: m.error }]">
    <b>{{ m.role === 'user' ? '你' : '福利小幫手' }}<span v-if="m.error" class="tag tag-error">失敗</span></b>
    <p>{{ m.text }}</p>
    <!-- 目前不檢索，sources 是空陣列不會顯示；之後串好 RAG 會自動出現來源 -->
    <ol v-if="m.sources?.length" class="sources" aria-label="回答使用的資料來源">
      <li v-for="(s, n) in m.sources" :key="s.welfare_id"><span>[{{ n + 1 }}]</span><div><a :href="s.source_url" target="_blank" rel="noopener noreferrer">{{ s.title }} ↗</a><small>{{ s.snippet }}</small></div></li>
    </ol>
  </div>
  <p v-if="loading" class="bubble assistant loading" role="status"><b>福利小幫手</b>正在整理回答…</p>
  <button class="text-button" type="button" :disabled="loading" @click="clearChat">清除對話</button>
</div>
<form @submit.prevent="send"><label class="sr-only" for="story">描述你的生活情況</label><textarea ref="field" id="story" v-model="input" maxlength="2000" placeholder="例如：我剛搬到台北工作，租金負擔有點大，想知道有哪些協助……" @keydown.ctrl.enter.prevent="send"></textarea><div class="form-bottom"><span>用自己的話說就好，我們一起找方向。</span><button class="dark" :disabled="!input.trim() || loading" type="submit">{{ loading ? '回答中…' : '開始對話' }} <span>↗</span></button></div></form></div>
<div class="examples"><span>也可以這樣開始</span><button @click="example('我想了解租屋相關的協助')">租屋負擔有點大 ↗</button><button @click="example('家裡有長輩需要照顧')">想幫家人找照顧資源 ↗</button><button @click="example('剛有小孩，有哪些育兒支持？')">新手爸媽可以申請什麼？ ↗</button></div><p class="privacy">♧ 不需要提供姓名或身分證字號 · 對話只暫存在這個頁面，重新整理就會清除</p></section>
<section id="resources" class="resources"><div class="section-head"><div><div class="eyebrow">SUPPORT FOR EVERYDAY LIFE</div><h2>從你在意的生活開始</h2></div><label>探索主題 <select v-model="selected"><option>全部</option><option v-for="t in topics" :key="t.name">{{t.name}}</option></select></label></div><div class="cards"><button v-for="(t,i) in filtered" :key="t.name" class="card" @click="example('我想了解'+t.name+'的福利資源')"><div class="card-top"><span class="icon">{{t.icon}}</span><span>↗</span></div><h3>{{t.name}}</h3><p>{{t.text}}</p><span class="card-number">0{{i+1}} / 探索相關資源</span></button></div></section>
<section id="guide" class="guide"><div><div class="eyebrow">A LITTLE HELP, EVERY STEP</div><h2>把複雜的事，<br>一步一步變簡單。</h2><p>找到方向，是獲得支持的第一步。</p></div><ol><li><span>01</span><div><h3>說說你的情況</h3><p>從生活需求出發，不知道福利名稱也沒關係。</p></div></li><li><span>02</span><div><h3>探索可能的支持</h3><p>釐清需要的協助，再向官方確認申請資格。</p></div></li><li><span>03</span><div><h3>準備好，走下一步</h3><p>依主管機關公告備妥文件，前往官方管道申請。</p></div></li></ol></section>
<section id="about" class="about"><span>✦</span><h2>讓資源更靠近，讓生活更有方向。</h2><p>福利導航希望用更容易理解的方式，陪你認識生活中的支持資源。</p><a href="https://bujutong.org/" target="_blank" rel="noopener noreferrer">前往補助通了解福利資訊 ↗</a></section>
</main><footer><strong>福利導航 Welfare Navigator</strong><p>聊天試用版本 · 回答由 AI 生成，僅供參考<br>實際資格與申請資訊，請以主管機關最新公告為準。</p><a href="#">回到頂端 ↑</a></footer>
</div>
</template>