# 福利導航
Vue 3 + TypeScript + Vite 前端專案。

## 在 VS Code 執行
以 VS Code 開啟此資料夾，安裝 Node.js 22 LTS（含 npm），在終端機執行：

```sh
npm install
npm run dev
```

開啟終端機顯示的本機網址。正式建置：`npm run build`；預覽建置：`npm run preview`。

## 功能與限制
- 響應式首頁、原始 logo / 吉祥物、中央敘事輸入、快速提問、主題篩選、大字體切換。
- 對話使用本機關鍵字示範，沒有連接 AI、福利資料庫或資格審查；重新整理即清除，不使用 localStorage。
- 未來可把 src/App.vue 的 send 函式替換成後端 API；請勿將 API 金鑰放在前端。
- 字型使用 Google Fonts，離線會回退系統字型。
- 原始色票 #F6F8F 不是完整六碼，採 #F6F8FA；其餘搭配 #EEF1F5、#62656A、#FFFBE1 和檸檬黃 #F3ED75。
- 版型參考提供的網頁樣式.png；內容分類參考 https://bujutong.org/ 。https://www.myagedcare.gov.au/ 在製作環境無法讀取。
