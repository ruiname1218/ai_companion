import asyncio
import logging
import pyaudio
import wave
import io
import numpy as np
import threading
import queue
from typing import Optional, Callable, AsyncGenerator
from config import Config

logger = logging.getLogger(__name__)

class AudioHandler:
    def __init__(self):
        self.audio = pyaudio.PyAudio()
        self.input_stream = None
        self.output_stream = None
        self.is_recording = False
        self.is_playing = False
        self.record_callback: Optional[Callable] = None
        self.audio_queue = queue.Queue()
        self.playback_queue = asyncio.Queue()
        
        # Audio parameters
        self.format = pyaudio.paInt16
        self.channels = 1
        self.sample_rate = Config.AUDIO_SAMPLE_RATE
        self.chunk_size = Config.AUDIO_CHUNK_SIZE
        
        # Voice Activity Detection threshold
        self.vad_threshold = 1000  # Adjust based on environment
        self.silence_duration = 2.0  # Seconds of silence to stop recording
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
        
    def cleanup(self):
        """Clean up audio resources"""
        self.stop_recording()
        self.stop_playback()
        
        if self.input_stream:
            self.input_stream.close()
        if self.output_stream:
            self.output_stream.close()
        if self.audio:
            self.audio.terminate()
            
    def get_audio_devices(self):
        """Get available audio devices for debugging"""
        device_count = self.audio.get_device_count()
        devices = []
        
        for i in range(device_count):
            device_info = self.audio.get_device_info_by_index(i)
            devices.append({
                'index': i,
                'name': device_info['name'],
                'channels': device_info['maxInputChannels'],
                'sample_rate': device_info['defaultSampleRate']
            })
            
        return devices
        
    def _calculate_rms(self, audio_data: bytes) -> float:
        """Calculate RMS (Root Mean Square) for voice activity detection"""
        try:
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            return np.sqrt(np.mean(audio_array**2))
        except:
            return 0.0
            
    def start_recording(self, callback: Optional[Callable] = None):
        """Start recording from microphone"""
        if self.is_recording:
            return
            
        self.record_callback = callback
        self.is_recording = True
        
        try:
            self.input_stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._record_callback if not callback else None
            )
            
            if not callback:
                self.input_stream.start_stream()
                # Start recording thread for manual processing
                self.record_thread = threading.Thread(target=self._recording_loop)
                self.record_thread.daemon = True
                self.record_thread.start()
            else:
                self.input_stream.start_stream()
                
        except Exception as e:
            logger.error(f"Failed to start recording: {e}")
            self.is_recording = False
            
    def stop_recording(self):
        """Stop recording from microphone"""
        self.is_recording = False
        
        if self.input_stream:
            self.input_stream.stop_stream()
            self.input_stream.close()
            self.input_stream = None
            
    def _record_callback(self, in_data, frame_count, time_info, status):
        """Callback for audio input stream"""
        if self.record_callback:
            self.record_callback(in_data)
        else:
            self.audio_queue.put(in_data)
            
        return (None, pyaudio.paContinue if self.is_recording else pyaudio.paComplete)
        
    def _recording_loop(self):
        """Recording loop for manual processing"""
        silence_chunks = 0
        max_silence_chunks = int(self.silence_duration * self.sample_rate / self.chunk_size)
        
        while self.is_recording:
            try:
                data = self.input_stream.read(self.chunk_size, exception_on_overflow=False)
                rms = self._calculate_rms(data)
                
                # Voice Activity Detection
                if rms > self.vad_threshold:
                    silence_chunks = 0
                    self.audio_queue.put(data)
                else:
                    silence_chunks += 1
                    if silence_chunks < max_silence_chunks:
                        self.audio_queue.put(data)
                        
            except Exception as e:
                logger.error(f"Recording loop error: {e}")
                break
                
    async def record_until_silence(self) -> Optional[bytes]:
        """Record audio until silence is detected"""
        if not self.is_recording:
            self.start_recording()
            
        audio_chunks = []
        silence_chunks = 0
        max_silence_chunks = int(self.silence_duration * self.sample_rate / self.chunk_size)
        
        try:
            while self.is_recording:
                try:
                    # Get audio data with timeout
                    data = self.audio_queue.get(timeout=0.1)
                    rms = self._calculate_rms(data)
                    
                    audio_chunks.append(data)
                    
                    # Check for silence
                    if rms > self.vad_threshold:
                        silence_chunks = 0
                    else:
                        silence_chunks += 1
                        
                    # Stop if we've had enough silence
                    if silence_chunks >= max_silence_chunks and len(audio_chunks) > 10:
                        break
                        
                except queue.Empty:
                    continue
                    
            if audio_chunks:
                return b''.join(audio_chunks)
            return None
            
        except Exception as e:
            logger.error(f"Record until silence error: {e}")
            return None
            
    async def play_audio(self, audio_data: bytes):
        """Play audio data through speakers"""
        await self.playback_queue.put(audio_data)
        
        if not self.is_playing:
            asyncio.create_task(self._playback_loop())
            
    async def play_audio_stream(self, audio_stream: AsyncGenerator[bytes, None]):
        """Play streaming audio with minimal latency"""
        try:
            # Initialize output stream for immediate playback
            if not self.output_stream:
                self.output_stream = self.audio.open(
                    format=self.format,
                    channels=self.channels,
                    rate=self.sample_rate,
                    output=True,
                    frames_per_buffer=self.chunk_size
                )
                
            async for chunk in audio_stream:
                if chunk:
                    # Convert to appropriate format and play immediately
                    self._play_chunk_immediately(chunk)
                    await asyncio.sleep(0.01)  # Prevent buffer overflow
                    
        except Exception as e:
            logger.error(f"Streaming audio playback error: {e}")
            
    def _play_chunk_immediately(self, audio_data: bytes):
        """Play audio chunk immediately for streaming"""
        try:
            # Parse WAV header if present, otherwise assume raw PCM
            if audio_data.startswith(b'RIFF'):
                # WAV file format
                audio_io = io.BytesIO(audio_data)
                with wave.open(audio_io, 'rb') as wav_file:
                    frames = wav_file.readframes(wav_file.getnframes())
                    if self.output_stream:
                        self.output_stream.write(frames)
            else:
                # Raw PCM data
                if self.output_stream:
                    self.output_stream.write(audio_data)
                    
        except Exception as e:
            logger.error(f"Immediate chunk playback error: {e}")
            
    async def _playback_loop(self):
        """Playback loop for queued audio"""
        self.is_playing = True
        
        try:
            while self.is_playing or not self.playback_queue.empty():
                try:
                    audio_data = await asyncio.wait_for(
                        self.playback_queue.get(), 
                        timeout=1.0
                    )
                    
                    if not self.output_stream:
                        self.output_stream = self.audio.open(
                            format=self.format,
                            channels=self.channels,
                            rate=self.sample_rate,
                            output=True
                        )
                        
                    # Play the audio
                    self._play_chunk_immediately(audio_data)
                    
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    logger.error(f"Playback loop error: {e}")
                    break
                    
        finally:
            self.is_playing = False
            
    def stop_playback(self):
        """Stop audio playback"""
        self.is_playing = False
        
        if self.output_stream:
            self.output_stream.stop_stream()
            self.output_stream.close()
            self.output_stream = None
            
    def set_vad_threshold(self, threshold: float):
        """Set Voice Activity Detection threshold"""
        self.vad_threshold = threshold
        
    def set_silence_duration(self, duration: float):
        """Set silence duration for automatic stop"""
        self.silence_duration = duration