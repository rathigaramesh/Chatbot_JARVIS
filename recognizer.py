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
