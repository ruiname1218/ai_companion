import asyncio
import logging
from typing import AsyncGenerator, Optional
from google.cloud import speech
import pyaudio
import threading
import queue
from config import Config

logger = logging.getLogger(__name__)

class GoogleSTTHandler:
    def __init__(self):
        self.client = speech.SpeechClient()
        self.config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=Config.AUDIO_SAMPLE_RATE,
            language_code=Config.LANGUAGE_CODE,
            enable_automatic_punctuation=True,
            model="latest_short"
        )
        self.streaming_config = speech.StreamingRecognitionConfig(
            config=self.config,
            interim_results=True
        )
        self.audio_queue = queue.Queue()
        self.is_listening = False
        
    def start_listening(self):
        """Start listening to microphone input"""
        self.is_listening = True
        self.audio_thread = threading.Thread(target=self._audio_input_thread)
        self.audio_thread.daemon = True
        self.audio_thread.start()
        
    def stop_listening(self):
        """Stop listening to microphone input"""
        self.is_listening = False
        if hasattr(self, 'audio_thread'):
            self.audio_thread.join(timeout=1.0)
            
    def _audio_input_thread(self):
        """Background thread to capture audio from microphone"""
        audio = pyaudio.PyAudio()
        try:
            stream = audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=Config.AUDIO_SAMPLE_RATE,
                input=True,
                frames_per_buffer=Config.AUDIO_CHUNK_SIZE
            )
            
            while self.is_listening:
                try:
                    data = stream.read(Config.AUDIO_CHUNK_SIZE, exception_on_overflow=False)
                    self.audio_queue.put(data)
                except Exception as e:
                    logger.error(f"Audio capture error: {e}")
                    break
                    
        finally:
            if 'stream' in locals():
                stream.stop_stream()
                stream.close()
            audio.terminate()
            
    def _generate_audio_requests(self):
        """Generate audio requests for streaming recognition"""
        while self.is_listening:
            try:
                data = self.audio_queue.get(timeout=0.1)
                yield speech.StreamingRecognizeRequest(audio_content=data)
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Audio request generation error: {e}")
                break
                
    async def recognize_stream(self) -> AsyncGenerator[str, None]:
        """Stream audio recognition results"""
        if not self.is_listening:
            self.start_listening()
            
        try:
            # Give some time for audio capture to start
            await asyncio.sleep(0.5)
            
            requests = self._generate_audio_requests()
            responses = self.client.streaming_recognize(
                config=self.streaming_config, 
                requests=requests
            )
            
            for response in responses:
                if not self.is_listening:
                    break
                    
                for result in response.results:
                    if result.is_final:
                        transcript = result.alternatives[0].transcript.strip()
                        if transcript:
                            yield transcript
                            
        except Exception as e:
            logger.error(f"Streaming recognition error: {e}")
        finally:
            self.stop_listening()
            
    async def recognize_once(self, audio_data: bytes) -> Optional[str]:
        """Recognize audio from provided data (one-shot recognition)"""
        try:
            audio = speech.RecognitionAudio(content=audio_data)
            response = self.client.recognize(config=self.config, audio=audio)
            
            if response.results:
                return response.results[0].alternatives[0].transcript.strip()
            return None
            
        except Exception as e:
            logger.error(f"Recognition error: {e}")
            return None