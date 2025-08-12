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