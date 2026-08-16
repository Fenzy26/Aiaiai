import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    # ---------------------------------------------------------
    # Method GET: Untuk verifikasi Webhook dari Meta
    # ---------------------------------------------------------
    if request.method == 'GET':
        mode = request.args.get('hub.mode')
        token = request.args.get('hub.verify_token')
        challenge = request.args.get('hub.challenge')
        
        # Ambil VERIFY_TOKEN dari environment variable
        VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN")
        
        if mode and token:
            if mode == 'subscribe' and token == VERIFY_TOKEN:
                print("WEBHOOK_VERIFIED")
                return challenge, 200
            else:
                return 'Verification token mismatch', 403
        return 'Hello, this is webhook endpoint', 200

    # ---------------------------------------------------------
    # Method POST: Untuk menerima dan membalas pesan masuk
    # ---------------------------------------------------------
    if request.method == 'POST':
        try:
            body = request.get_json()
            
            # Cek apakah ini event dari WhatsApp API
            if body.get('object'):
                
                # Ekstrak data pesan (Meta kadang mengirimkan status pesan, bukan pesan teks)
                # Penggunaan .get() dan pengecekan list untuk mencegah KeyError / Index Error
                entry = body.get('entry', [{}])[0]
                changes = entry.get('changes', [{}])[0]
                value = changes.get('value', {})
                messages = value.get('messages', [])
                
                # Jika ada pesan masuk
                if messages:
                    message = messages[0]
                    sender_phone = message.get('from')
                    
                    # Ambil token dan ID dari environment variable
                    PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID")
                    ACCESS_TOKEN = os.environ.get("ACCESS_TOKEN")
                    
                    if not PHONE_NUMBER_ID or not ACCESS_TOKEN:
                        print("ERROR: PHONE_NUMBER_ID atau ACCESS_TOKEN belum diset di Environment Variable")
                        return jsonify({"status": "error"}), 200
                    
                    # Siapkan payload balasan
                    url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
                    headers = {
                        "Authorization": f"Bearer {ACCESS_TOKEN}",
                        "Content-Type": "application/json"
                    }
                    data = {
                        "messaging_product": "whatsapp",
                        "to": sender_phone,
                        "type": "text",
                        "text": {
                            "body": "Halo! Ada yang bisa saya bantu!"
                        }
                    }
                    
                    # Kirim balasan menggunakan requests.post
                    response = requests.post(url, headers=headers, json=data)
                    print(f"Pesan terkirim ke {sender_phone}. Status Code: {response.status_code}")
                    
            # Selalu return 200 OK ke Meta agar Meta tidak mengulang-ulang pengiriman webhook (retry)
            return jsonify({"status": "ok"}), 200
            
        except Exception as e:
            # Tangkap semua error agar tidak HTTP 500 (Meta akan marah jika 500)
            print(f"Error terjadi: {e}")
            return jsonify({"status": "error", "message": str(e)}), 200

if __name__ == '__main__':
    # Render.com memberikan port dinamis melalui environment variable PORT
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
