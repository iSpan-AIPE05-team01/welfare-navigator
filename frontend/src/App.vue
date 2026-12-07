<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
const input = ref(''), selected = ref('全部'), large = ref(false)
const showLoginNotice = ref(false)
const messages = ref<{role: string; text: string}[]>([])
const field = ref<HTMLTextAreaElement | null>(null)
const topics = [ {icon:'⌂',name:'居住與租屋',text:'讓每一個家，都能安穩落腳',keywords:/租|房|住/}, {icon:'♡',name:'育兒與家庭',text:'陪伴孩子，也支持照顧者',keywords:/孩|育|孕|家庭/}, {icon:'☀',name:'長者與照顧',text:'把照顧的路，走得更安心',keywords:/老|長者|照顧|長照/}, {icon:'↗',name:'工作與就學',text:'為下一步，找到新的可能',keywords:/工作|失業|學|職/} ]
const filtered = computed(()=>selected.value==='全部'?topics:topics.filter(t=>t.name===selected.value))
function focusChat(){ document.getElementById('explore')?.scrollIntoView({behavior:'smooth'}); field.value?.focus() }
function example(text:string){input.value=text;focusChat()}
async function send(){const text=input.value.trim();if(!text)return;messages.value.push({role:'user',text});input.value=''; const matches=topics.filter(t=>t.keywords.test(text));messages.value.push({role:'assistant',text:matches.length ? `謝謝你分享目前的情況。可以先從「${matches.map(t=>t.name).join('、')}」相關資源開始了解。接下來，你想在哪個縣市尋找協助？
這是前端情境示範，尚未連接 AI 或福利資料庫，不代表資格判定。`:'謝謝你願意分享。你目前最需要的是租屋、育兒、照顧，還是工作與就學方面的支持？也可以再多說一點你的情況。\n這是前端情境示範，尚未連接 AI 或福利資料庫。'});await nextTick();document.getElementById('conversation')?.scrollIntoView({behavior:'smooth',block:'nearest'})}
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
<div class="chat"><div class="chat-title"><span class="spark">✦</span><strong>最近，有什麼想讓我們幫忙的事？</strong><span class="demo">互動示範</span></div><div v-if="messages.length" id="conversation" class="messages" aria-live="polite"><p v-for="(m,i) in messages" :key="i" :class="m.role"><b>{{m.role==='user'?'你':'福利小幫手'}}</b>{{m.text}}</p><button class="text-button" @click="messages=[]">清除對話</button></div><form @submit.prevent="send"><label class="sr-only" for="story">描述你的生活情況</label><textarea ref="field" id="story" v-model="input" maxlength="2000" placeholder="例如：我剛搬到台北工作，租金負擔有點大，想知道有哪些協助……" @keydown.ctrl.enter.prevent="send"></textarea><div class="form-bottom"><span>用自己的話說就好，我們一起找方向。</span><button class="dark" :disabled="!input.trim()" type="submit">開始對話 <span>↗</span></button></div></form></div>
<div class="examples"><span>也可以這樣開始</span><button @click="example('我想了解租屋相關的協助')">租屋負擔有點大 ↗</button><button @click="example('家裡有長輩需要照顧')">想幫家人找照顧資源 ↗</button><button @click="example('剛有小孩，有哪些育兒支持？')">新手爸媽可以申請什麼？ ↗</button></div><p class="privacy">♧ 不需要提供姓名或身分證字號 · 對話僅暫存於此頁面</p></section>
<section id="resources" class="resources"><div class="section-head"><div><div class="eyebrow">SUPPORT FOR EVERYDAY LIFE</div><h2>從你在意的生活開始</h2></div><label>探索主題 <select v-model="selected"><option>全部</option><option v-for="t in topics" :key="t.name">{{t.name}}</option></select></label></div><div class="cards"><button v-for="(t,i) in filtered" :key="t.name" class="card" @click="example('我想了解'+t.name+'的福利資源')"><div class="card-top"><span class="icon">{{t.icon}}</span><span>↗</span></div><h3>{{t.name}}</h3><p>{{t.text}}</p><span class="card-number">0{{i+1}} / 探索相關資源</span></button></div></section>
<section id="guide" class="guide"><div><div class="eyebrow">A LITTLE HELP, EVERY STEP</div><h2>把複雜的事，<br>一步一步變簡單。</h2><p>找到方向，是獲得支持的第一步。</p></div><ol><li><span>01</span><div><h3>說說你的情況</h3><p>從生活需求出發，不知道福利名稱也沒關係。</p></div></li><li><span>02</span><div><h3>探索可能的支持</h3><p>釐清需要的協助，再向官方確認申請資格。</p></div></li><li><span>03</span><div><h3>準備好，走下一步</h3><p>依主管機關公告備妥文件，前往官方管道申請。</p></div></li></ol></section>
<section id="about" class="about"><span>✦</span><h2>讓資源更靠近，讓生活更有方向。</h2><p>福利導航希望用更容易理解的方式，陪你認識生活中的支持資源。</p><a href="https://bujutong.org/" target="_blank" rel="noopener noreferrer">前往補助通了解福利資訊 ↗</a></section>
</main><footer><strong>福利導航 Welfare Navigator</strong><p>前端展示版本 · 尚未串接 AI 服務<br>實際資格與申請資訊，請以主管機關最新公告為準。</p><a href="#">回到頂端 ↑</a></footer>
</div>
</template>