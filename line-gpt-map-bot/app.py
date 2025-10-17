import os
import json
import openai
import googlemaps
from dotenv import load_dotenv
from flask import Flask, request, abort

from linebot.v3 import (
    WebhookHandler
)
from linebot.v3.exceptions import (
    InvalidSignatureError
)
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    TextMessage,
    FlexMessage,
    FlexCarousel,
    FlexBubble,
    FlexBox,
    FlexText,
    FlexIcon,
    FlexImage,
    FlexButton,
    URIAction
)
from linebot.v3.webhooks import (
    MessageEvent,
    TextMessageContent,
    LocationMessageContent
)

# 載入環境變數
load_dotenv()

app = Flask(__name__)

# API 金鑰設定
channel_secret = os.getenv('LINE_CHANNEL_SECRET')
channel_access_token = os.getenv('LINE_CHANNEL_ACCESS_TOKEN')
openai_api_key = os.getenv('OPENAI_API_KEY')
google_maps_api_key = os.getenv('GOOGLE_MAPS_API_KEY')

# OpenAI 可選設定
openai_model_engine = os.getenv('OPENAI_MODEL_ENGINE', 'gpt-4') # 預設使用 gpt-4
system_message_prompt = os.getenv('SYSTEM_MESSAGE', '你是一個幫助使用者分析文字的AI') # 預設的系統訊息

if not all([channel_secret, channel_access_token, openai_api_key, google_maps_api_key]):
    print("請確認所有必要的 API 金鑰都已在 .env 檔案中設定")
    exit()

# 初始化各個 API client
openai.api_key = openai_api_key
handler = WebhookHandler(channel_secret)
gmaps = googlemaps.Client(key=google_maps_api_key)
configuration = Configuration(access_token=channel_access_token)

# 建立一個 API client
api_client = ApiClient(configuration)
line_bot_api = MessagingApi(api_client)

# 用於儲存使用者位置的簡單記憶體變數
user_locations = {}

@app.route("/callback", methods=['POST'])
def callback():
    # 取得 X-Line-Signature 標頭值
    signature = request.headers['X-Line-Signature']

    # 取得請求主體
    body = request.get_data(as_text=True)
    app.logger.info("Request body: " + body)

    # 處理 webhook 主體
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        app.logger.info("Invalid signature. Please check your channel access token/channel secret.")
        abort(400)

    return 'OK'


def get_restaurant_info_from_gpt(user_text):
    prompt = f"""
    你是一個餐廳推薦系統的分析器。請從以下使用者輸入的文字中，提取出「食物類型」和「地點」。
    如果使用者沒有明確指定地點，請將地點設為「使用者附近」。
    請以 JSON 格式回傳結果，格式如下：
    {{
      "food_type": "...",
      "location": "..."
    }}

    使用者輸入："{user_text}"
    """
    try:
        response = openai.chat.completions.create(
            model=openai_model_engine,
            messages=[
                {"role": "system", "content": system_message_prompt},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )
        result = response.choices[0].message.content
        return json.loads(result)
    except Exception as e:
        app.logger.error(f"OpenAI API 呼叫失敗: {e}")
        return None

def search_restaurants(query, location=None):
    try:
        if location:
            places_result = gmaps.places(query=query, location=location, radius=2000, language='zh-TW')
        else:
            places_result = gmaps.places(query=query, language='zh-TW')
        return places_result.get('results', [])
    except Exception as e:
        app.logger.error(f"Google Maps API 呼叫失敗: {e}")
        return []

# 處理文字訊息
@handler.add(MessageEvent, message=TextMessageContent)
def handle_text_message(event):
    user_id = event.source.user_id
    user_text = event.message.text
    gpt_result = get_restaurant_info_from_gpt(user_text)

    if not gpt_result:
        reply_text = "抱歉，我無法分析你的需求，請再試一次。"
    else:
        food_type = gpt_result.get("food_type")
        location_text = gpt_result.get("location")

        restaurants = []
        if location_text == "使用者附近":
            if user_id in user_locations:
                user_location = user_locations[user_id]
                restaurants = search_restaurants(food_type, location=user_location)
                reply_text = f"正在你附近搜尋「{food_type}」..."
            else:
                reply_text = "我需要知道你的位置才能搜尋附近的美食，請使用 LINE 的「傳送位置」功能告訴我你在哪裡。"
        else:
            query = f"{location_text} {food_type}"
            restaurants = search_restaurants(query)
            reply_text = f"正在搜尋「{query}」..."

        if restaurants:
            flex_message = create_restaurant_flex_message(restaurants[:10]) # 最多顯示 10 家
            message_to_send = FlexMessage(alt_text=f"為您找到的 {food_type} 餐廳", contents=flex_message)
            reply_text = f"為您找到以下「{food_type}」餐廳：" # 這是手機通知欄會看到的文字
        else:
            reply_text = f"抱歉，在「{location_text}」找不到「{food_type}」相關的餐廳。"
            message_to_send = TextMessage(text=reply_text)

    with ApiClient(configuration) as api_client:
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[message_to_send]
            )
        )

def get_photo_url(photo_reference):
    if not photo_reference:
        # 提供一個預設圖片
        return "https://scdn.line-apps.com/n/channel_devcenter/img/fx/01_1_cafe.png"
    return f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=1024&photoreference={photo_reference}&key={google_maps_api_key}"

def create_rating_stars(rating):
    if rating is None:
        return [FlexText(text="無評分", size="sm", color="#999999", flex=0)]

    rating = round(rating * 2) / 2 # 四捨五入到 0.5
    stars = []
    full_star_url = "https://scdn.line-apps.com/n/channel_devcenter/img/fx/review_gold_star_28.png"
    half_star_url = "https://scdn.line-apps.com/n/channel_devcenter/img/fx/review_gray_star_28.png" # SDK/LINE不支援半星，暫用灰星替代

    for i in range(5):
        if rating >= i + 1:
            stars.append(FlexIcon(size="sm", url=full_star_url))
        elif rating >= i + 0.5:
            stars.append(FlexIcon(size="sm", url=half_star_url)) # 理想上是半星
        else:
            stars.append(FlexIcon(size="sm", url="https://scdn.line-apps.com/n/channel_devcenter/img/fx/review_gray_star_28.png"))

    stars.append(FlexText(text=str(rating), size="sm", color="#999999", margin="md", flex=0))
    return stars

def create_restaurant_flex_message(restaurants):
    bubbles = []
    for r in restaurants:
        photo_ref = r.get('photos', [{}])[0].get('photo_reference')
        bubble = FlexBubble(
            hero=FlexImage(
                url=get_photo_url(photo_ref),
                size="full",
                aspect_ratio="20:13",
                aspect_mode="cover",
                action=URIAction(uri=f"https://www.google.com/maps/search/?api=1&query={r['name']}&query_place_id={r['place_id']}", label='label')
            ),
            body=FlexBox(
                layout="vertical",
                contents=[
                    FlexText(text=r['name'], weight="bold", size="xl"),
                    FlexBox(
                        layout="baseline",
                        margin="md",
                        contents=create_rating_stars(r.get('rating'))
                    ),
                    FlexBox(
                        layout="vertical",
                        margin="lg",
                        spacing="sm",
                        contents=[
                            FlexBox(
                                layout="baseline",
                                spacing="sm",
                                contents=[
                                    FlexText(text="地址", color="#aaaaaa", size="sm", flex=1),
                                    FlexText(text=r.get('vicinity', '無提供地址'), color="#666666", size="sm", flex=5, wrap=True)
                                ]
                            )
                        ]
                    )
                ]
            ),
            footer=FlexBox(
                layout="vertical",
                spacing="sm",
                contents=[
                    FlexButton(
                        style="link",
                        height="sm",
                        action=URIAction(label="在 Google Maps 上查看", uri=f"https://www.google.com/maps/search/?api=1&query={r['name']}&query_place_id={r['place_id']}")
                    )
                ],
                flex=0
            )
        )
        bubbles.append(bubble)

    return FlexCarousel(contents=bubbles)

# 處理位置訊息
@handler.add(MessageEvent, message=LocationMessageContent)
def handle_location_message(event):
    user_id = event.source.user_id
    lat = event.message.latitude
    lon = event.message.longitude

    user_locations[user_id] = {'lat': lat, 'lng': lon}

    reply_text = "我已經記住你的位置了！現在可以告訴我你想吃什麼了，例如「拉麵」或「火鍋」。"

    with ApiClient(configuration) as api_client:
        line_bot_api.reply_message_with_http_info(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=reply_text)]
            )
        )

if __name__ == "__main__":
    # 為了讓 LINE 平台能夠連接到，需要使用 0.0.0.0
    # 在部署時，通常會用 Gunicorn 或 uWSGI 等 WSGI 伺服器
    app.run(host='0.0.0.0', port=5001, debug=True)