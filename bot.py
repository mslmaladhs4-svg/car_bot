import os, re, time, requests
from flask import Flask
from threading import Thread
ID = os.getenv("ID_INSTANCE", "710722842522")
TOKEN = os.getenv("API_TOKEN", "PUT_YOUR_TOKEN_HERE")
BASE = f"https://7105.api.green-api.com/waInstance{ID}"
app = Flask(__name__)
@app.route("/")
def home():
    return "Bot is running"
def green_get(path):
    try:
        r = requests.get(f"{BASE}/{path}/{TOKEN}", timeout=20)
        return r.json() if r.text else None
    except:
        return None
def green_post(path, data):
    try:
        return requests.post(f"{BASE}/{path}/{TOKEN}", json=data, timeout=30).json()
    except Exception as e:
        print("send error", e)
        return None
def clean_url(u):
    u = u.replace("w=320", "w=1200").replace("w=640", "w=1200").replace("w=800", "w=1200")
    u = u.replace("width=320", "width=1200").replace("width=640", "width=1200")
    return u
def get_all_images(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        html = requests.get(url, headers=headers, timeout=25).text
        imgs = re.findall(r'https://[^"\s<>]+\.(?:jpg|jpeg|png|webp)[^"\s<>]*', html)
        seen = []
        seen_clean = set()
        for im in imgs:
            low = im.lower()
            if "logo" in low or "icon" in low or "avatar" in low or "placeholder" in low:
                continue
            base_key = im.split("?")[0].split("/")[-1][:40]
            if base_key in seen_clean:
                continue
            seen_clean.add(base_key)
            seen.append(clean_url(im))
        return seen
    except Exception as e:
        print("scrape error", e)
        return []
def pick_10(all_imgs):
    if len(all_imgs) == 0:
        return []
    if len(all_imgs) < 10:
        return [(im, f"صورة {i+1}") for i, im in enumerate(all_imgs)]
    exterior = all_imgs[:4]
    interior = all_imgs[4:10]
    if len(interior) < 6:
        extra = all_imgs[10:]
        interior += extra[:6-len(interior)]
    labels = [
        "1 - من الأمام - خارجي",
        "2 - من الخلف - خارجي",
        "3 - الجانب الأيمن - خارجي",
        "4 - الجانب الأيسر - خارجي",
        "5 - كابينة القيادة 1 - داخلي",
        "6 - كابينة القيادة 2 - داخلي",
        "7 - كابينة القيادة 3 - داخلي",
        "8 - المقاعد الخلفية 1 - داخلي",
        "9 - المقاعد الخلفية 2 - داخلي",
        "10 - المقاعد الخلفية 3 - داخلي",
    ]
    result = []
    combined = exterior + interior
    for i, im in enumerate(combined[:10]):
        result.append((im, labels[i] if i < len(labels) else f"صورة {i+1}"))
    return result
def send_images(chat_id, url):
    all_imgs = get_all_images(url)
    picked = pick_10(all_imgs)
    if not picked:
        green_post("sendMessage", {"chatId": chat_id, "message": "معلش، مش لاقي صور في اللينك ده، ابعت لينك تاني"})
        return
    green_post("sendMessage", {"chatId": chat_id, "message": f"تمام، لقيت {len(picked)} صور بنفس الكواليتي العالية:\n4 من بره (أمام - خلف - يمين - شمال) + 6 من جوه (3 كابينة قيادة + 3 مقاعد خلفية) - ببعتهم دلوقتي..."})
    for im, cap in picked:
        green_post("sendFileByUrl", {"chatId": chat_id, "urlFile": im, "fileName": "car.jpg", "caption": cap})
        time.sleep(1)
def poll():
    while True:
        try:
            notif = green_get("receiveNotification")
            if not notif:
                time.sleep(3)
                continue
            receipt = notif.get("receiptId")
            body = notif.get("body", {})
            green_get(f"deleteNotification/{receipt}")
            if body.get("typeWebhook") != "incomingMessageReceived":
                continue
            msg = body.get("messageData", {})
            text = ""
            if msg.get("typeMessage") == "textMessage":
                text = msg.get("textMessageData", {}).get("textMessage", "")
            chat_id = body.get("senderData", {}).get("chatId", "")
            m = re.search(r'https?://[^\s]+', text)
            if m and chat_id:
                link = m.group(0)
                green_post("sendMessage", {"chatId": chat_id, "message": "تمام، وصل اللينك، بجيب الـ 10 صور..."})
                send_images(chat_id, link)
        except Exception as e:
            print("poll error", e)
            time.sleep(5)
Thread(target=poll, daemon=True).start()
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
