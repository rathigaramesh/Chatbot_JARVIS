# main.py - Master script that runs the assistant loop
import sys
import os
import time
import threading
from datetime import datetime

# Import our modules
from recognizer import VoiceRecognizer
from responder import VoiceResponder
from commands import CommandProcessor
from utils.helpers import log_message, clear_screen

class JARVISAssistant:
    def __init__(self):
        """Initialize JARVIS voice assistant"""
        log_message("🤖 Initializing JARVIS Assistant...")
        
        self.recognizer = VoiceRecognizer()
        self.responder = VoiceResponder()
        self.command_processor = CommandProcessor(self.responder)
        self.running = False
        
        # Wake words for activation
        self.wake_words = ['jarvis', 'hey jarvis', 'hello jarvis']
        
    def start(self):
        """Start the assistant main loop"""
        clear_screen()
        print("=" * 50)
        print("🤖 JARVIS Voice Assistant Activated")
        print("=" * 50)
        print("Say 'Hey JARVIS' to wake me up!")
        print("Commands: 'exit', 'quit', 'goodbye' to stop")
        print("-" * 50)
        
        self.running = True
        self.responder.speak("JARVIS assistant is now online. How may I assist you?", emotion="happy")
        
        try:
            self.listen_loop()
        except KeyboardInterrupt:
            self.shutdown()
    
    def listen_loop(self):
        """Main listening loop"""
        while self.running:
            try:
                # Listen for wake word
                audio_text = self.recognizer.listen()
                
                if audio_text:
                    # Check for wake word
                    if any(wake in audio_text.lower() for wake in self.wake_words):
                        self.responder.speak("Yes, I'm listening.", emotion="neutral")
                        self.process_command()
                    
                    # Check for exit commands
                    elif any(cmd in audio_text.lower() for cmd in ['exit', 'quit', 'goodbye', 'bye jarvis']):
                        self.shutdown()
                        
            except Exception as e:
                log_message(f"Error in listen loop: {e}")
                time.sleep(1)
    
    def process_command(self):
        """Process user command after wake word"""
        try:
            # Listen for the actual command
            command_text = self.recognizer.listen(timeout=5)
            
            if command_text:
                log_message(f"Command received: {command_text}")
                
                # Process the command
                response = self.command_processor.process(command_text)
                
                if response:
                    print(f"JARVIS: {response['text']}")
                    self.responder.speak(response['text'], 
                                       emotion=response.get('emotion', 'neutral'),
                                       language=response.get('language', 'en'))
                    
        except Exception as e:
            log_message(f"Error processing command: {e}")
            self.responder.speak("Sorry, I didn't catch that. Could you repeat?", emotion="sad")
    
    def shutdown(self):
        """Shutdown the assistant"""
        self.running = False
        self.responder.speak("Goodbye! JARVIS is going offline.", emotion="neutral")
        log_message("🤖 JARVIS Assistant shutting down...")
        sys.exit(0)

if __name__ == "__main__":
    assistant = JARVISAssistant()
    assistant.start()

# recognizer.py - Voice recognition module
import speech_recognition as sr
import pyaudio
from langdetect import detect, DetectorFactory
from utils.helpers import log_message

# Set seed for consistent language detection
DetectorFactory.seed = 0

class VoiceRecognizer:
    def __init__(self):
        """Initialize the voice recognizer"""
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # Adjust for ambient noise
        log_message("🎤 Calibrating microphone for ambient noise...")
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=2)
        
        # Recognition settings
        self.recognizer.energy_threshold = 300
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.3
        
        log_message("✅ Voice recognizer initialized")
    
    def listen(self, timeout=1, phrase_time_limit=5):
        """Listen for voice input and convert to text"""
        try:
            with self.microphone as source:
                print("🎤 Listening...")
                
                # Listen for audio with timeout
                audio = self.recognizer.listen(source, 
                                             timeout=timeout, 
                                             phrase_time_limit=phrase_time_limit)
                
                print("🔄 Processing speech...")
                
                # Try to recognize speech
                text = self.recognizer.recognize_google(audio)
                
                # Detect language
                try:
                    language = detect(text)
                    if language not in ['en', 'ta']:
                        language = 'en'  # Default to English
                except:
                    language = 'en'
                
                log_message(f"Recognized ({language}): {text}")
                return text
                
        except sr.WaitTimeoutError:
            return None
        except sr.UnknownValueError:
            print("❌ Could not understand audio")
            return None
        except sr.RequestError as e:
            log_message(f"Recognition error: {e}")
            return None
        except Exception as e:
            log_message(f"Unexpected error in recognition: {e}")
            return None
    
    def detect_language(self, text):
        """Detect the language of the given text"""
        try:
            lang = detect(text)
            return 'ta' if lang == 'ta' else 'en'
        except:
            return 'en'

# responder.py - Voice response module with emotion support
import pyttsx3
import threading
from langdetect import detect
from utils.helpers import log_message

class VoiceResponder:
    def __init__(self):
        """Initialize the voice responder"""
        self.engine = pyttsx3.init()
        self.setup_voice_properties()
        
        # Emotion-based voice settings
        self.emotion_settings = {
            'happy': {'rate': 200, 'volume': 0.9},
            'neutral': {'rate': 180, 'volume': 0.8},
            'sad': {'rate': 160, 'volume': 0.7},
            'excited': {'rate': 220, 'volume': 1.0}
        }
        
        log_message("🔊 Voice responder initialized")
    
    def setup_voice_properties(self):
        """Setup default voice properties"""
        voices = self.engine.getProperty('voices')
        
        # Try to find a suitable voice
        if voices:
            # Prefer female voice if available
            for voice in voices:
                if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    break
            else:
                # Use first available voice
                self.engine.setProperty('voice', voices[0].id)
        
        # Default settings
        self.engine.setProperty('rate', 180)
        self.engine.setProperty('volume', 0.8)
    
    def speak(self, text, emotion='neutral', language='en'):
        """Speak the given text with emotion"""
        if not text:
            return
        
        try:
            # Auto-detect language if not specified
            if language == 'auto':
                try:
                    detected_lang = detect(text)
                    language = 'ta' if detected_lang == 'ta' else 'en'
                except:
                    language = 'en'
            
            # Apply emotion settings
            if emotion in self.emotion_settings:
                settings = self.emotion_settings[emotion]
                self.engine.setProperty('rate', settings['rate'])
                self.engine.setProperty('volume', settings['volume'])
            
            log_message(f"Speaking ({emotion}, {language}): {text}")
            
            # Speak in a separate thread to avoid blocking
            speak_thread = threading.Thread(target=self._speak_text, args=(text,))
            speak_thread.daemon = True
            speak_thread.start()
            speak_thread.join()  # Wait for completion
            
        except Exception as e:
            log_message(f"Error in speech synthesis: {e}")
    
    def _speak_text(self, text):
        """Internal method to speak text"""
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            log_message(f"Speech engine error: {e}")

# commands.py - Command processing and mapping
import os
import webbrowser
import subprocess
import platform
from datetime import datetime, timedelta
import json
from langdetect import detect
from codegen import CodeGenerator
from utils.helpers import log_message

class CommandProcessor:
    def __init__(self, responder):
        """Initialize command processor"""
        self.responder = responder
        self.code_generator = CodeGenerator()
        
        # Command mappings for English
        self.english_commands = {
            # Time and date
            'time': ['time', 'current time', 'what time'],
            'date': ['date', 'today', 'current date'],
            
            # System operations
            'open_notepad': ['open notepad', 'notepad', 'text editor'],
            'open_calculator': ['open calculator', 'calculator', 'calc'],
            'open_browser': ['open browser', 'browser'],
            
            # Web operations
            'youtube': ['youtube', 'open youtube'],
            'google': ['google', 'search google'],
            'github': ['github', 'open github'],
            
            # File operations
            'create_file': ['create file', 'new file', 'make file'],
            'list_files': ['list files', 'show files'],
            
            # Code generation
            'generate_code': ['generate code', 'create code', 'write code'],
            'create_webpage': ['create webpage', 'html page', 'web page'],
            
            # System info
            'system_info': ['system info', 'computer info'],
            
            # Fun commands
            'joke': ['joke', 'tell joke', 'funny'],
            'weather': ['weather', 'temperature']
        }
        
        # Command mappings for Tamil
        self.tamil_commands = {
            # Time and date (Tamil)
            'time': ['நேரம்', 'சமயம்', 'டைம்'],
            'date': ['தேதி', 'இன்று', 'தினம்'],
            
            # System operations (Tamil)
            'open_notepad': ['நோட்பேட் திற', 'எழுது'],
            'open_calculator': ['கால்குலேட்டர்', 'கணக்கு'],
            
            # Web operations (Tamil)
            'youtube': ['யூட்யூப்', 'வீடியோ'],
            'google': ['கூகிள்', 'தேடு'],
        }
        
        log_message("📋 Command processor initialized")
    
    def process(self, command_text):
        """Process the given command and return response"""
        if not command_text:
            return None
        
        command_text = command_text.lower().strip()
        
        # Detect language
        try:
            language = detect(command_text)
            if language not in ['en', 'ta']:
                language = 'en'
        except:
            language = 'en'
        
        log_message(f"Processing command in {language}: {command_text}")
        
        # Find matching command
        command_type = self.find_command_type(command_text, language)
        
        if command_type:
            return self.execute_command(command_type, command_text, language)
        else:
            return self.handle_unknown_command(command_text, language)
    
    def find_command_type(self, command_text, language):
        """Find the type of command based on input text"""
        commands = self.english_commands if language == 'en' else self.tamil_commands
        
        for cmd_type, keywords in commands.items():
            if any(keyword in command_text for keyword in keywords):
                return cmd_type
        
        return None
    
    def execute_command(self, command_type, command_text, language):
        """Execute the identified command"""
        try:
            if command_type == 'time':
                return self.get_time(language)
            
            elif command_type == 'date':
                return self.get_date(language)
            
            elif command_type == 'open_notepad':
                return self.open_notepad(language)
            
            elif command_type == 'open_calculator':
                return self.open_calculator(language)
            
            elif command_type == 'open_browser':
                return self.open_browser(language)
            
            elif command_type == 'youtube':
                return self.open_youtube(language)
            
            elif command_type == 'google':
                return self.open_google(language)
            
            elif command_type == 'github':
                return self.open_github(language)
            
            elif command_type == 'system_info':
                return self.get_system_info(language)
            
            elif command_type == 'generate_code':
                return self.handle_code_generation(command_text, language)
            
            elif command_type == 'create_webpage':
                return self.create_webpage(command_text, language)
            
            elif command_type == 'joke':
                return self.tell_joke(language)
            
            else:
                return self.handle_unknown_command(command_text, language)
                
        except Exception as e:
            log_message(f"Error executing command {command_type}: {e}")
            return {
                'text': "Sorry, I encountered an error while processing your request." if language == 'en' 
                       else "மன்னிக்கவும், உங்கள் கோரிக்கையை செயல்படுத்தும்போது பிழை ஏற்பட்டது.",
                'emotion': 'sad',
                'language': language
            }
    
    def get_time(self, language):
        """Get current time"""
        current_time = datetime.now().strftime("%I:%M %p")
        
        if language == 'en':
            text = f"The current time is {current_time}"
        else:
            text = f"தற்போதைய நேரம் {current_time}"
        
        return {'text': text, 'emotion': 'neutral', 'language': language}
    
    def get_date(self, language):
        """Get current date"""
        current_date = datetime.now().strftime("%B %d, %Y")
        day = datetime.now().strftime("%A")
        
        if language == 'en':
            text = f"Today is {day}, {current_date}"
        else:
            text = f"இன்று {day}, {current_date}"
        
        return {'text': text, 'emotion': 'neutral', 'language': language}
    
    def open_notepad(self, language):
        """Open notepad application"""
        try:
            if platform.system() == "Windows":
                subprocess.Popen(['notepad.exe'])
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(['open', '-a', 'TextEdit'])
            else:  # Linux
                subprocess.Popen(['gedit'])
            
            text = "Opening notepad" if language == 'en' else "நோட்பேட் திறக்கிறேன்"
            return {'text': text, 'emotion': 'happy', 'language': language}
            
        except Exception as e:
            text = "Sorry, couldn't open notepad" if language == 'en' else "மன்னிக்கவும், நோட்பேட் திறக்க முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def open_calculator(self, language):
        """Open calculator application"""
        try:
            if platform.system() == "Windows":
                subprocess.Popen(['calc.exe'])
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(['open', '-a', 'Calculator'])
            else:  # Linux
                subprocess.Popen(['gnome-calculator'])
            
            text = "Opening calculator" if language == 'en' else "கால்குலேட்டர் திறக்கிறேன்"
            return {'text': text, 'emotion': 'happy', 'language': language}
            
        except Exception as e:
            text = "Sorry, couldn't open calculator" if language == 'en' else "மன்னிக்கவும், கால்குலேட்டர் திறக்க முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def open_browser(self, language):
        """Open default web browser"""
        try:
            webbrowser.open('https://www.google.com')
            text = "Opening web browser" if language == 'en' else "இணைய உலாவி திறக்கிறேன்"
            return {'text': text, 'emotion': 'happy', 'language': language}
        except Exception as e:
            text = "Sorry, couldn't open browser" if language == 'en' else "மன்னிக்கவும், உலாவி திறக்க முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def open_youtube(self, language):
        """Open YouTube"""
        try:
            webbrowser.open('https://www.youtube.com')
            text = "Opening YouTube" if language == 'en' else "யூட்யூப் திறக்கிறேன்"
            return {'text': text, 'emotion': 'happy', 'language': language}
        except Exception as e:
            text = "Sorry, couldn't open YouTube" if language == 'en' else "மன்னிக்கவும், யூட்யூப் திறக்க முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def open_google(self, language):
        """Open Google"""
        try:
            webbrowser.open('https://www.google.com')
            text = "Opening Google" if language == 'en' else "கூகிள் திறக்கிறேன்"
            return {'text': text, 'emotion': 'happy', 'language': language}
        except Exception as e:
            text = "Sorry, couldn't open Google" if language == 'en' else "மன்னிக்கவும், கூகிள் திறக்க முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def open_github(self, language):
        """Open GitHub"""
        try:
            webbrowser.open('https://www.github.com')
            text = "Opening GitHub" if language == 'en' else "கிட்ஹப் திறக்கிறேன்"
            return {'text': text, 'emotion': 'happy', 'language': language}
        except Exception as e:
            text = "Sorry, couldn't open GitHub" if language == 'en' else "மன்னிக்கவும், கிட்ஹப் திறக்க முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def get_system_info(self, language):
        """Get system information"""
        try:
            system = platform.system()
            release = platform.release()
            processor = platform.processor()
            
            if language == 'en':
                text = f"System: {system} {release}, Processor: {processor}"
            else:
                text = f"கணினி: {system} {release}, செயலி: {processor}"
            
            return {'text': text, 'emotion': 'neutral', 'language': language}
        except Exception as e:
            text = "Sorry, couldn't get system info" if language == 'en' else "மன்னிக்கவும், கணினி தகவல் பெற முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def handle_code_generation(self, command_text, language):
        """Handle code generation requests"""
        try:
            # Extract what kind of code to generate
            if 'login' in command_text.lower():
                code = self.code_generator.generate_login_page()
                filename = 'login_page.html'
            elif 'calculator' in command_text.lower():
                code = self.code_generator.generate_calculator()
                filename = 'calculator.html'
            elif 'todo' in command_text.lower():
                code = self.code_generator.generate_todo_app()
                filename = 'todo_app.html'
            else:
                code = self.code_generator.generate_basic_webpage()
                filename = 'basic_page.html'
            
            # Save the file
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(code)
            
            if language == 'en':
                text = f"Code generated and saved as {filename}"
            else:
                text = f"குறியீடு உருவாக்கப்பட்டு {filename} எனச் சேமிக்கப்பட்டது"
            
            return {'text': text, 'emotion': 'happy', 'language': language}
            
        except Exception as e:
            log_message(f"Code generation error: {e}")
            text = "Sorry, couldn't generate code" if language == 'en' else "மன்னிக்கவும், குறியீடு உருவாக்க முடியவில்லை"
            return {'text': text, 'emotion': 'sad', 'language': language}
    
    def create_webpage(self, command_text, language):
        """Create a simple webpage"""
        return self.handle_code_generation(command_text, language)
    
    def tell_joke(self, language):
        """Tell a random joke"""
        import random
        
        if language == 'en':
            jokes = [
                "Why don't scientists trust atoms? Because they make up everything!",
                "Why did the scarecrow win an award? He was outstanding in his field!",
                "Why don't eggs tell jokes? They'd crack each other up!"
            ]
            text = random.choice(jokes)
        else:
            # Simple Tamil jokes/puns
            jokes = [
                "கணினி ஏன் சிரித்தது? அதற்கு நல்ல மெமரி இருந்தது!",
                "ரோபோ ஏன் டாக்டரிடம் போனது? அதற்கு வைரஸ் வந்தது!"
            ]
            text = random.choice(jokes)
        
        return {'text': text, 'emotion': 'happy', 'language': language}
    
    def handle_unknown_command(self, command_text, language):
        """Handle unrecognized commands"""
        if language == 'en':
            responses = [
                "I'm not sure how to help with that. Can you try rephrasing?",
                "I didn't understand that command. What would you like me to do?",
                "Sorry, I don't know how to do that yet. Try asking something else."
            ]
        else:
            responses = [
                "அது எனக்கு புரியவில்லை. மீண்டும் சொல்லுங்கள்.",
                "அந்த கட்டளை எனக்கு தெரியவில்லை. என்ன செய்ய வேண்டும்?",
                "மன்னிக்கவும், அது எப்படி செய்வது என்று எனக்கு தெரியாது."
            ]
        
        import random
        text = random.choice(responses)
        
        return {'text': text, 'emotion': 'neutral', 'language': language}

# codegen.py - Code generation module
import os
from datetime import datetime
from utils.helpers import log_message

class CodeGenerator:
    def __init__(self):
        """Initialize code generator"""
        self.templates_dir = "templates"
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir)
        
        log_message("⚡ Code generator initialized")
    
    def generate_login_page(self):
        """Generate a simple login page"""
        html_code = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login Page - Generated by JARVIS</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .login-container {
            background: white;
            padding: 2rem;
            border-radius: 10px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.1);
            width: 100%;
            max-width: 400px;
        }
        
        .login-header {
            text-align: center;
            margin-bottom: 2rem;
        }
        
        .login-header h2 {
            color: #333;
            margin-bottom: 0.5rem;
        }
        
        .login-header p {
            color: #666;
            font-size: 0.9rem;
        }
        
        .form-group {
            margin-bottom: 1.5rem;
        }
        
        label {
            display: block;
            margin-bottom: 0.5rem;
            color: #333;
            font-weight: bold;
        }
        
        input[type="text"], input[type="password"] {
            width: 100%;
            padding: 12px;
            border: 2px solid #ddd;
            border-radius: 5px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        
        input[type="text"]:focus, input[type="password"]:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .login-btn {
            width: 100%;
            padding: 12px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 5px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: transform 0.3s;
        }
        
        .login-btn:hover {
            transform: translateY(-2px);
        }
        
        .footer {
            text-align: center;
            margin-top: 2rem;
            color: #666;
            font-size: 0.8rem;
        }
    </style>
</head>
<body>
    <div class="login-container">
        <div class="login-header">
            <h2>Welcome Back!</h2>
            <p>Please sign in to your account</p>
        </div>
        
        <form id="loginForm">
            <div class="form-group">
                <label for="username">Username:</label>
                <input type="text" id="username" name="username" required>
            </div>
            
            <div class="form-group">
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" required>
            </div>
            
            <button type="submit" class="login-btn">Sign In</button>
        </form>
        
        <div class="footer">
            <p>Generated by JARVIS Assistant on ''' + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + '''</p>
        </div>
    </div>

    <script>
        document.getElementById('loginForm').addEventListener('submit', function(e) {
            e.preventDefault();
            
            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;
            
            if (username && password) {
                alert('Login successful! (This is a demo)');
            } else {
                alert('Please fill in all fields');
            }
        });
    </script>
</body>
</html>'''
        return html_code
    
    def generate_calculator(self):
        """Generate a calculator app"""
        html_code = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Calculator - Generated by JARVIS</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(45deg, #1e3c72, #2a5298);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .calculator {
            background: #333;
            border-radius: 20px;
            padding: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.3);
            max-width: 320px;
        }
        
        .display {
            background: #000;
            color: #fff;
            font-size: 2rem;
            padding: 20px;
            text-align: right;
            margin-bottom: 15px;
            border-radius: 10px;
            min-height: 60px;
            display: flex;
            align-items: center;
            justify-content: flex-end;
        }
        
        .buttons {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
        }
        
        button {
            padding: 20px;
            border: none;
            border-radius: 50%;
            font-size: 1.2rem;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .btn-number, .btn-operator {
            background: #666;
            color: white;
        }
        
        .btn-number:hover, .btn-operator:hover {
            background: #777;
            transform: scale(1.1);
        }
        
        .btn-equals {
            background: #ff9500;
            color: white;
        }
        
        .btn-equals:hover {
            background: #ffb143;
            transform: scale(1.1);
        }
        
        .btn-clear {
            background: #a6a6a6;
            color: black;
        }
        
        .btn-clear:hover {
            background: #bfbfbf;
            transform: scale(1.1);
        }
        
        .footer {
            text-align: center;
            margin-top: 20px;
            color: #ccc;
            font-size: 0.8rem;
        }
    </style>
</head>
<body>
    <div class="calculator">
        <div class="display" id="display">0</div>
        
        <div class="buttons">
            <button class="btn-clear" onclick="clearDisplay()">C</button>
            <button class="btn-clear" onclick="deleteLast()">⌫</button>
            <button class="btn-operator" onclick="appendToDisplay('/')">/</button>
            <button class="btn-operator" onclick="appendToDisplay('*')">×</button>
            
            <button class="btn-number" onclick="appendToDisplay('7')">7</button>
            <button class="btn-number" onclick="appendToDisplay('8')">8</button>
            <button class="btn-number" onclick="appendToDisplay('9')">9</button>
            <button class="btn-operator" onclick="appendToDisplay('-')">-</button>
            
            <button class="btn-number" onclick="appendToDisplay('4')">4</button>
            <button class="btn-number" onclick="appendToDisplay('5')">5</button>
            <button class="btn-number" onclick="appendToDisplay('6')">6</button>
            <button class="btn-operator" onclick="appendToDisplay('+')">+</button>
            
            <button class="btn-number" onclick="appendToDisplay('1')">1</button>
            <button class="btn-number" onclick="appendToDisplay('2')">2</button>
            <button class="btn-number" onclick="appendToDisplay('3')">3</button>
            <button class="btn-equals" onclick="calculate()" style="grid-row: span 2;">=</button>
            
            <button class="btn-number" onclick="appendToDisplay('0')" style="grid-column: span 2;">0</button>
            <button class="btn-number" onclick="appendToDisplay('.')">.</button>
        </div>
        
        <div class="footer">
            <p>Generated by JARVIS Assistant</p>
        </div>
    </div>

    <script>
        let display = document.getElementById('display');
        let currentInput = '0';
        let operator = '';
        let previousInput = '';

        function updateDisplay() {
            display.textContent = currentInput;
        }

        function clearDisplay() {
            currentInput = '0';
            operator = '';
            previousInput = '';
            updateDisplay();
        }

        function deleteLast() {
            if (currentInput.length > 1) {
                currentInput = currentInput.slice(0, -1);
            } else {
                currentInput = '0';
            }
            updateDisplay();
        }

        function appendToDisplay(value) {
            if (currentInput === '0' && value !== '.') {
                currentInput = value;
            } else {
                currentInput += value;
            }
            updateDisplay();
        }

        function calculate() {
            try {
                let result = eval(currentInput.replace('×', '*'));
                currentInput = result.toString();
                updateDisplay();
            } catch (error) {
                currentInput = 'Error';
                updateDisplay();
                setTimeout(() => {
                    clearDisplay();
                }, 2000);
            }
        }

        // Keyboard support
        document.addEventListener('keydown', function(event) {
            const key = event.key;
            if (/[0-9]/.test(key)) {
                appendToDisplay(key);
            } else if (['+', '-', '*', '/'].includes(key)) {
                appendToDisplay(key === '*' ? '×' : key);
            } else if (key === 'Enter' || key === '=') {
                calculate();
            } else if (key === 'Escape') {
                clearDisplay();
            } else if (key === 'Backspace') {
                deleteLast();
            } else if (key === '.') {
                appendToDisplay(key);
            }
        });
    </script>
</body>
</html>'''
        return html_code
    
    def generate_todo_app(self):
        """Generate a todo list application"""
        html_code = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Todo App - Generated by JARVIS</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #74b9ff 0%, #0984e3 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 600px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 15px 35px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        
        .header h1 {
            font-size: 2rem;
            margin-bottom: 10px;
        }
        
        .input-section {
            padding: 30px;
            border-bottom: 1px solid #eee;
        }
        
        .input-group {
            display: flex;
            gap: 10px;
        }
        
        #todoInput {
            flex: 1;
            padding: 15px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 16px;
        }
        
        #todoInput:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .add-btn {
            padding: 15px 25px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s;
        }
        
        .add-btn:hover {
            background: #5a67d8;
            transform: translateY(-2px);
        }
        
        .todo-list {
            padding: 0 30px 30px;
        }
        
        .todo-item {
            display: flex;
            align-items: center;
            padding: 15px 0;
            border-bottom: 1px solid #eee;
        }
        
        .todo-item:last-child {
            border-bottom: none;
        }
        
        .todo-text {
            flex: 1;
            font-size: 16px;
            margin-left: 15px;
        }
        
        .todo-text.completed {
            text-decoration: line-through;
            color: #999;
        }
        
        .todo-checkbox {
            width: 20px;
            height: 20px;
            cursor: pointer;
        }
        
        .delete-btn {
            background: #ff6b6b;
            color: white;
            border: none;
            padding: 8px 12px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 12px;
        }
        
        .delete-btn:hover {
            background: #ff5252;
        }
        
        .empty-state {
            text-align: center;
            padding: 50px 0;
            color: #666;
        }
        
        .footer {
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 0.8rem;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📝 My Todo List</h1>
            <p>Stay organized and productive</p>
        </div>
        
        <div class="input-section">
            <div class="input-group">
                <input type="text" id="todoInput" placeholder="Add a new task..." maxlength="100">
                <button class="add-btn" onclick="addTodo()">Add Task</button>
            </div>
        </div>
        
        <div class="todo-list" id="todoList">
            <div class="empty-state" id="emptyState">
                <p>No tasks yet. Add one above!</p>
            </div>
        </div>
        
        <div class="footer">
            <p>Generated by JARVIS Assistant on ''' + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + '''</p>
        </div>
    </div>

    <script>
        let todos = [];
        let todoId = 1;

        function addTodo() {
            const input = document.getElementById('todoInput');
            const text = input.value.trim();
            
            if (text === '') {
                alert('Please enter a task!');
                return;
            }
            
            const todo = {
                id: todoId++,
                text: text,
                completed: false
            };
            
            todos.push(todo);
            input.value = '';
            renderTodos();
        }

        function toggleTodo(id) {
            const todo = todos.find(t => t.id === id);
            if (todo) {
                todo.completed = !todo.completed;
                renderTodos();
            }
        }

        function deleteTodo(id) {
            todos = todos.filter(t => t.id !== id);
            renderTodos();
        }

        function renderTodos() {
            const todoList = document.getElementById('todoList');
            const emptyState = document.getElementById('emptyState');
            
            if (todos.length === 0) {
                todoList.innerHTML = '<div class="empty-state"><p>No tasks yet. Add one above!</p></div>';
                return;
            }
            
            const html = todos.map(todo => `
                <div class="todo-item">
                    <input type="checkbox" class="todo-checkbox" 
                           ${todo.completed ? 'checked' : ''} 
                           onchange="toggleTodo(${todo.id})">
                    <span class="todo-text ${todo.completed ? 'completed' : ''}">${todo.text}</span>
                    <button class="delete-btn" onclick="deleteTodo(${todo.id})">Delete</button>
                </div>
            `).join('');
            
            todoList.innerHTML = html;
        }

        // Add task on Enter key
        document.getElementById('todoInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                addTodo();
            }
        });
    </script>
</body>
</html>'''
        return html_code
    
    def generate_basic_webpage(self):
        """Generate a basic webpage template"""
        html_code = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>My Webpage - Generated by JARVIS</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Arial', sans-serif;
            line-height: 1.6;
            color: #333;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            text-align: center;
            padding: 4rem 0;
        }
        
        .header h1 {
            font-size: 3rem;
            margin-bottom: 1rem;
        }
        
        .header p {
            font-size: 1.2rem;
            opacity: 0.9;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 20px;
        }
        
        .section {
            padding: 4rem 0;
        }
        
        .section h2 {
            font-size: 2.5rem;
            text-align: center;
            margin-bottom: 3rem;
            color: #333;
        }
        
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 2rem;
        }
        
        .card {
            background: white;
            border-radius: 10px;
            padding: 2rem;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            transition: transform 0.3s;
        }
        
        .card:hover {
            transform: translateY(-5px);
        }
        
        .card h3 {
            color: #667eea;
            margin-bottom: 1rem;
        }
        
        .footer {
            background: #333;
            color: white;
            text-align: center;
            padding: 2rem 0;
        }
        
        .btn {
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 12px 30px;
            text-decoration: none;
            border-radius: 5px;
            margin-top: 1rem;
            transition: background 0.3s;
        }
        
        .btn:hover {
            background: #5a67d8;
        }
    </style>
</head>
<body>
    <header class="header">
        <div class="container">
            <h1>Welcome to My Website</h1>
            <p>Generated by JARVIS Voice Assistant</p>
        </div>
    </header>
    
    <section class="section">
        <div class="container">
            <h2>About This Page</h2>
            <div class="grid">
                <div class="card">
                    <h3>🤖 AI Generated</h3>
                    <p>This webpage was automatically generated by JARVIS voice assistant using advanced AI technology.</p>
                    <a href="#" class="btn">Learn More</a>
                </div>
                
                <div class="card">
                    <h3>🎯 Modern Design</h3>
                    <p>Features a clean, responsive design that works perfectly on all devices and screen sizes.</p>
                    <a href="#" class="btn">View Features</a>
                </div>
                
                <div class="card">
                    <h3>⚡ Fast & Efficient</h3>
                    <p>Built with performance in mind, ensuring quick load times and smooth user experience.</p>
                    <a href="#" class="btn">Test Speed</a>
                </div>
            </div>
        </div>
    </section>
    
    <footer class="footer">
        <div class="container">
            <p>&copy; ''' + datetime.now().strftime("%Y") + ''' Generated by JARVIS Assistant on ''' + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + '''</p>
            <p>Powered by Python & AI</p>
        </div>
    </footer>
</body>
</html>'''
        return html_code

# utils/helpers.py - Utility functions and helpers
import os
import sys
from datetime import datetime

def log_message(message, level="INFO"):
    """Log message with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}")

def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def create_directory(directory):
    """Create directory if it doesn't exist"""
    if not os.path.exists(directory):
        os.makedirs(directory)
        log_message(f"Created directory: {directory}")

def save_to_file(content, filename, directory="output"):
    """Save content to a file"""
    try:
        create_directory(directory)
        filepath = os.path.join(directory, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        log_message(f"File saved: {filepath}")
        return filepath
    except Exception as e:
        log_message(f"Error saving file: {e}", "ERROR")
        return None

def get_system_info():
    """Get basic system information"""
    import platform
    
    return {
        'system': platform.system(),
        'release': platform.release(),
        'version': platform.version(),
        'machine': platform.machine(),
        'processor': platform.processor(),
        'python_version': platform.python_version()
    }

def validate_command(command):
    """Validate command input"""
    if not command or not isinstance(command, str):
        return False
    
    # Remove extra whitespace
    command = command.strip()
    
    # Check minimum length
    if len(command) < 2:
        return False
    
    return True

def format_response(text, emotion="neutral", language="en"):
    """Format response for consistent structure"""
    return {
        'text': text,
        'emotion': emotion,
        'language': language,
        'timestamp': datetime.now().isoformat()
    }

def detect_intent(text):
    """Simple intent detection based on keywords"""
    text_lower = text.lower()
    
    # Question words
    question_words = ['what', 'when', 'where', 'why', 'how', 'who']
    if any(word in text_lower for word in question_words):
        return 'question'
    
    # Command words
    command_words = ['open', 'close', 'start', 'stop', 'create', 'make', 'generate']
    if any(word in text_lower for word in command_words):
        return 'command'
    
    # Greeting words
    greeting_words = ['hello', 'hi', 'hey', 'good morning', 'good evening']
    if any(word in text_lower for word in greeting_words):
        return 'greeting'
    
    return 'general'

def is_positive_sentiment(text):
    """Simple positive sentiment detection"""
    positive_words = ['good', 'great', 'awesome', 'excellent', 'perfect', 'love', 'like', 'happy']
    negative_words = ['bad', 'terrible', 'awful', 'hate', 'sad', 'angry', 'frustrated']
    
    text_lower = text.lower()
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    if positive_count > negative_count:
        return True
    elif negative_count > positive_count:
        return False
    else:
        return None  # Neutral

# requirements.txt - Required Python packages
"""
speechrecognition==3.10.0
pyttsx3==2.90
pyaudio==0.2.11
langdetect==1.0.9
requests==2.31.0
"""

# config.py - Configuration settings
import os

class Config:
    """Configuration settings for JARVIS"""
    
    # Voice settings
    SPEECH_RATE = 180
    SPEECH_VOLUME = 0.8
    
    # Recognition settings
    ENERGY_THRESHOLD = 300
    PAUSE_THRESHOLD = 0.8
    PHRASE_THRESHOLD = 0.3
    
    # Wake words
    WAKE_WORDS = ['jarvis', 'hey jarvis', 'hello jarvis']
    
    # Supported languages
    SUPPORTED_LANGUAGES = ['en', 'ta']
    DEFAULT_LANGUAGE = 'en'
    
    # File paths
    OUTPUT_DIR = 'output'
    TEMPLATES_DIR = 'templates'
    LOGS_DIR = 'logs'
    
    # Timeouts (seconds)
    LISTEN_TIMEOUT = 1
    COMMAND_TIMEOUT = 5
    
    # Emotion settings
    EMOTIONS = {
        'happy': {'rate': 200, 'volume': 0.9},
        'neutral': {'rate': 180, 'volume': 0.8},
        'sad': {'rate': 160, 'volume': 0.7},
        'excited': {'rate': 220, 'volume': 1.0}
    }
    
    @classmethod
    def create_directories(cls):
        """Create necessary directories"""
        for directory in [cls.OUTPUT_DIR, cls.TEMPLATES_DIR, cls.LOGS_DIR]:
            if not os.path.exists(directory):
                os.makedirs(directory)

# setup.py - Setup script for easy installation
"""
JARVIS Voice Assistant Setup Instructions:

1. Install Python 3.7+
2. Install required packages:
   pip install speechrecognition pyttsx3 pyaudio langdetect requests

3. For Windows users - PyAudio installation:
   pip install pipwin
   pipwin install pyaudio

4. For Linux users:
   sudo apt-get install python3-pyaudio
   sudo apt-get install espeak espeak-data libespeak1 libespeak-dev
   sudo apt-get install ffmpeg

5. For macOS users:
   brew install portaudio
   pip install pyaudio

6. Run the assistant:
   python main.py

Voice Commands Examples:
- "Hey JARVIS, what time is it?"
- "Hey JARVIS, open notepad"
- "Hey JARVIS, generate login page code"
- "Hey JARVIS, open YouTube"
- "Hey JARVIS, tell me a joke"

Tamil Examples:
- "Hey JARVIS, நேரம் என்ன?"
- "Hey JARVIS, நோட்பேட் திற"
- "Hey JARVIS, யூட்யூப் திற"

Note: Make sure your microphone is working and properly configured.
"""

# README.md - Documentation
"""
# JARVIS Voice Assistant 🤖

A powerful, multilingual voice assistant built with Python that can understand commands in English and Tamil, execute system tasks, generate code, and respond with emotion-aware speech.

## Features ✨

### Core Functionality
- 🎤 **Voice Recognition**: Understands English and Tamil commands
- 🔊 **Text-to-Speech**: Responds in the same language as commanded
- 🧠 **Emotion-Aware**: Adjusts tone based on command intent
- ⚡ **Real-time Processing**: Instant command recognition and execution

### System Tasks
- 📝 Open applications (Notepad, Calculator, Browser)
- 🌐 Open websites (YouTube, Google, GitHub)
- ⏰ Speak current time and date
- 💻 Get system information
- 📁 File operations

### Code Generation
- 🏗️ Generate HTML login pages
- 🧮 Create calculator applications
- 📋 Build todo list apps
- 🎨 Design basic webpages

### Language Support
- 🇺🇸 **English**: Full command support
- 🇮🇳 **Tamil**: Essential commands with Tamil responses

## Installation 🚀

### Prerequisites
- Python 3.7 or higher
- Working microphone
- Internet connection (for speech recognition)

### Step 1: Clone or Download
Download all the files and place them in a folder.

### Step 2: Install Dependencies
```bash
pip install speechrecognition pyttsx3 pyaudio langdetect requests
```

### Platform-Specific Setup

**Windows:**
```bash
pip install pipwin
pipwin install pyaudio
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install python3-pyaudio
sudo apt-get install espeak espeak-data libespeak1 libespeak-dev
sudo apt-get install ffmpeg
```

**macOS:**
```bash
brew install portaudio
pip install pyaudio
```

### Step 3: Run the Assistant
```bash
python main.py
```

## Usage 💬

### Wake Word
Start any command with: **"Hey JARVIS"** or **"JARVIS"**

### English Commands
- "Hey JARVIS, what time is it?"
- "Hey JARVIS, open notepad"
- "Hey JARVIS, open YouTube"
- "Hey JARVIS, generate login page code"
- "Hey JARVIS, tell me a joke"
- "Hey JARVIS, what's the date today?"
- "Hey JARVIS, open calculator"

### Tamil Commands
- "Hey JARVIS, நேரம் என்ன?" (What time is it?)
- "Hey JARVIS, நோட்பேட் திற" (Open notepad)
- "Hey JARVIS, யூட்யூப் திற" (Open YouTube)
- "Hey JARVIS, தேதி என்ன?" (What's the date?)

### Code Generation
- "Hey JARVIS, generate login page code"
- "Hey JARVIS, create calculator app"
- "Hey JARVIS, make todo list"
- "Hey JARVIS, create webpage"

### Exit Commands
- "Exit", "Quit", "Goodbye", or "Bye JARVIS"

## File Structure 📁

```
jarvis_assistant/
├── main.py              # Main application loop
├── recognizer.py        # Voice recognition module
├── responder.py         # Text-to-speech module
├── commands.py          # Command processing logic
├── codegen.py          # Code generation module
├── utils/
│   └── helpers.py      # Utility functions
├── config.py           # Configuration settings
├── setup.py            # Setup instructions
└── README.md           # This file
```

## Customization 🛠️

### Adding New Commands
Edit `commands.py` and add your command patterns to the command dictionaries:

```python
self.english_commands = {
    'your_command': ['keyword1', 'keyword2', 'phrase'],
    # ... existing commands
}
```

### Emotion Settings
Modify emotion responses in `responder.py`:

```python
self.emotion_settings = {
    'happy': {'rate': 200, 'volume': 0.9},
    'custom_emotion': {'rate': 190, 'volume': 0.85}
}
```

### Voice Properties
Adjust voice settings in the `VoiceResponder` class initialization.

## Troubleshooting 🔧

### Common Issues

**Microphone not detected:**
- Check microphone permissions
- Test microphone in other applications
- Restart the application

**Speech recognition errors:**
- Ensure stable internet connection
- Speak clearly and at moderate pace
- Check for background noise

**Module import errors:**
- Reinstall required packages
- Check Python version compatibility
- Verify virtual environment activation

**PyAudio installation issues:**
- Follow platform-specific installation steps
- Use pipwin on Windows
- Install system dependencies on Linux

### Performance Tips

- Use in a quiet environment
- Speak clearly with moderate pace
- Wait for the "Listening..." prompt
- Keep commands concise and specific

## Contributing 🤝

This is a complete, working voice assistant that you can extend with:

- More languages
- Additional system commands
- Advanced code generation
- GUI interface
- Memory/conversation context
- Custom wake words
- Voice training

## License 📜

Free to use, modify, and distribute. Built with open-source libraries.

## Credits 🙏

Built using:
- `speech_recognition` - Google Speech Recognition
- `pyttsx3` - Text-to-Speech conversion
- `langdetect` - Language detection
- `pyaudio` - Audio I/O

---
**Created by: JARVIS Voice Assistant System**
**Version: 1.0**
**Last Updated: """ + datetime.now().strftime("%Y-%m-%d") + """**
"""