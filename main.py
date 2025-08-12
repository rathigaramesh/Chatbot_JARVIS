from flask import Flask, render_template, request, jsonify, session
from gtts import gTTS
import uuid
import os
from commands import process_command

app = Flask(__name__)
app.secret_key = 'your-secret-key'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():
    user_text = request.json.get('message', '').strip()

    # Language state
    if 'lang' not in session:
        session['lang'] = 'en'

    # Busy state (assistance ongoing)
    if 'busy' not in session:
        session['busy'] = False

    # Language switch
    if user_text.lower() in ['tamil', 'தமிழ்']:
        session['lang'] = 'ta'
        session['busy'] = False
        response_text = "தமிழில் இருந்து பேசுகிறேன்."
        lang = 'ta'
    elif user_text.lower() in ['english', 'இங்கிலீஷ்']:
        session['lang'] = 'en'
        session['busy'] = False
        response_text = "Switching to English."
        lang = 'en'
    else:
        # Process command with current lang and busy state
        response_text, lang, _ = process_command(user_text, session['lang'], session['busy'])
        # Update busy state if assistant is busy (simplified demo)
        # Real app: process_command returns updated busy flag if needed
        # For demo, toggle busy on specific phrases:
        if "opened notepad" in response_text.lower() or "notepad திறக்கப்பட்டது" in response_text:
            session['busy'] = True
        if "ok, stopping" in response_text.lower() or "நிறுத்தப்படுகிறது" in response_text:
            session['busy'] = False

    tts = gTTS(text=response_text, lang=lang)
    audio_filename = f"{uuid.uuid4().hex}.mp3"
    audio_path = os.path.join('static', audio_filename)
    tts.save(audio_path)

    return jsonify({'reply': response_text, 'audio': '/' + audio_path})

if __name__ == "__main__":
    app.run(debug=True)
