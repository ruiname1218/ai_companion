import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Google Cloud Speech-to-Text
    GOOGLE_CLOUD_CREDENTIALS = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    
    # OpenAI ChatGPT
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
    
    # Fish Audio TTS & MCP
    FISH_AUDIO_API_KEY = os.getenv('FISH_AUDIO_API_KEY')
    FISH_AUDIO_MCP_URL = os.getenv('FISH_AUDIO_MCP_URL', 'ws://localhost:8080/mcp')
    
    # Audio settings
    AUDIO_SAMPLE_RATE = int(os.getenv('AUDIO_SAMPLE_RATE', '16000'))
    AUDIO_CHUNK_SIZE = int(os.getenv('AUDIO_CHUNK_SIZE', '1024'))
    AUDIO_FORMAT = 'int16'
    
    # System settings
    LANGUAGE_CODE = os.getenv('LANGUAGE_CODE', 'ja-JP')
    VOICE_MODEL = os.getenv('VOICE_MODEL', 'fishaudio-medium')
    
    # Performance settings for Raspberry Pi
    MAX_CONCURRENT_REQUESTS = int(os.getenv('MAX_CONCURRENT_REQUESTS', '2'))
    STREAM_BUFFER_SIZE = int(os.getenv('STREAM_BUFFER_SIZE', '4096'))