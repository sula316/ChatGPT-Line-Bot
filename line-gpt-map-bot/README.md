# LINE GPT 地圖搜尋聊天機器人

這是一個整合了 LINE Messaging API, OpenAI GPT-4, 以及 Google Maps Places API 的智慧聊天機器人。它可以理解使用者用自然語言提出的餐廳搜尋需求，並以美觀的 Flex Message 卡片格式回覆搜尋結果。

## 功能

- **自然語言理解**: 使用 GPT-4 分析使用者輸入，提取「食物類型」和「地點」。
- **地點感知**:
    - 支援文字指定地點 (e.g., "信義區的火鍋")。
    - 支援使用 LINE 的「傳送位置」功能進行附近搜尋。
- **Google Maps 整合**: 使用 Google Maps Places API 搜尋真實世界的餐廳資訊。
- **豐富的卡片回覆**: 使用 LINE Flex Message 呈現包含餐廳照片、名稱、評分、地址和地圖連結的卡片輪播。

## 專案結構

```
.
├── app.py              # 主要的 Flask 應用程式
├── requirements.txt    # Python 依賴套件
├── .env.example        # 環境變數設定範本
├── .gitignore          # Git 忽略檔案設定
└── README.md           # 本說明文件
```

## 設定步驟

### 1. 複製專案

將此專案的所有檔案複製到您的本地開發環境。

### 2. 安裝 Python 依賴

建議在虛擬環境中進行操作。

```bash
# 建立並啟用虛擬環境 (macOS/Linux)
python3 -m venv venv
source venv/bin/activate

# 安裝依賴
pip install -r requirements.txt
```

### 3. 設定環境變數

複製 `.env.example` 檔案並將其重新命名為 `.env`。

```bash
cp .env.example .env
```

然後，編輯 `.env` 檔案，填入您自己的 API 金鑰和權杖：

```env
# LINE Bot
LINE_CHANNEL_ACCESS_TOKEN=YOUR_LINE_CHANNEL_ACCESS_TOKEN
LINE_CHANNEL_SECRET=YOUR_LINE_CHANNEL_SECRET

# OpenAI API
OPENAI_API_KEY=YOUR_OPENAI_API_KEY

# Google Maps API
GOOGLE_MAPS_API_KEY=YOUR_GOOGLE_MAPS_API_KEY
```

- **LINE Keys**: 前往 [LINE Developers Console](https://developers.line.biz/)，找到您的 Provider 和 Channel，在 "Messaging API" 分頁中可以找到 Channel secret 和 Channel access token。
- **OpenAI Key**: 前往 [OpenAI Platform](https://platform.openai.com/api-keys) 取得您的 API 金鑰。
- **Google Maps Key**: 前往 [Google Cloud Console](https://console.cloud.google.com/)，確保您已啟用 "Places API"，並取得您的 API 金鑰。

### 4. 啟動本地伺服器

```bash
python app.py
```

伺服器預設會在 `http://0.0.0.0:5001` 上運行。

### 5. 設定 Webhook

為了讓 LINE 平台能將訊息傳送到您的本地伺服器，您需要一個公開的 URL。在開發階段，我們推薦使用 `ngrok` 這類的工具來建立一個安全的通道。

```bash
# 安裝 ngrok 後，執行以下指令
ngrok http 5001
```

`ngrok` 會提供一個 `https` 開頭的轉發 URL (e.g., `https://xxxx-xxxx-xxxx.ngrok-free.app`)。

將這個 URL 複製起來，並在後面加上 `/callback`，組合成您的 Webhook URL。例如：`https://xxxx-xxxx-xxxx.ngrok-free.app/callback`

回到 [LINE Developers Console](https://developers.line.biz/) 的 "Messaging API" 分頁，將這個 Webhook URL 填入，並點擊 "Verify" 確認連線成功。

## 如何使用

1.  **傳送位置**: 在您的 LINE 聊天機器人對話中，使用「+」選單中的「位置資訊」傳送您目前或指定的位置。
2.  **搜尋附近**: 傳送位置後，直接輸入您想吃的東西，例如「日本料理」或「咖啡廳」。
3.  **指定地點搜尋**: 直接輸入包含地點和食物的需求，例如「台北車站附近的早午餐」或「我想在中山區找好吃的甜點」。

機器人將會回覆您一個可以左右滑動的餐廳卡片列表！