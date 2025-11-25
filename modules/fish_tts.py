import asyncio
import logging
import json
import websockets
import aiohttp
import io
from typing import AsyncGenerator, Optional, Dict, Any
import pyaudio
import wave
from config import Config

logger = logging.getLogger(__name__)

class FishAudioTTSHandler:
    def __init__(self):
        self.api_key = Config.FISH_AUDIO_API_KEY
        self.mcp_url = Config.FISH_AUDIO_MCP_URL
        self.voice_model = Config.VOICE_MODEL
        self.session: Optional[aiohttp.ClientSession] = None
        self.mcp_connection: Optional[websockets.WebSocketServerProtocol] = None
        self.audio_queue = asyncio.Queue()
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
        if self.mcp_connection:
            await self.mcp_connection.close()
            
    async def initialize_mcp_connection(self):
        """Initialize MCP (Model Context Protocol) connection for streaming"""
        try:
            self.mcp_connection = await websockets.connect(
                self.mcp_url,
                extra_headers={"Authorization": f"Bearer {self.api_key}"}
            )
            
            # Send initialization message
            init_message = {
                "jsonrpc": "2.0",
                "method": "initialize",
                "params": {
                    "capabilities": {
                        "streaming": True,
                        "audio_format": "wav",
                        "sample_rate": Config.AUDIO_SAMPLE_RATE
                    },
                    "voice_model": self.voice_model
                },
                "id": 1
            }
            
            await self.mcp_connection.send(json.dumps(init_message))
            response = await self.mcp_connection.recv()
            logger.info(f"MCP initialized: {response}")
            
        except Exception as e:
            logger.error(f"MCP connection failed: {e}")
            self.mcp_connection = None
            
    async def synthesize_streaming(self, text: str) -> AsyncGenerator[bytes, None]:
        """Stream TTS synthesis using MCP for low latency"""
        if not self.mcp_connection:
            await self.initialize_mcp_connection()
            
        if not self.mcp_connection:
            # Fallback to standard API if MCP fails
            async for chunk in self._synthesize_fallback(text):
                yield chunk
            return
            
        try:
            # Send TTS request via MCP
            tts_request = {
                "jsonrpc": "2.0",
                "method": "synthesize_stream",
                "params": {
                    "text": text,
                    "voice": self.voice_model,
                    "format": "wav",
                    "chunk_size": Config.STREAM_BUFFER_SIZE
                },
                "id": 2
            }
            
            await self.mcp_connection.send(json.dumps(tts_request))
            
            # Receive streaming audio chunks
            while True:
                response_raw = await self.mcp_connection.recv()
                response = json.loads(response_raw)
                
                if "error" in response:
                    logger.error(f"MCP TTS error: {response['error']}")
                    break
                    
                if "result" in response:
                    if response["result"].get("audio_chunk"):
                        # Decode base64 audio chunk
                        import base64
                        audio_data = base64.b64decode(response["result"]["audio_chunk"])
                        yield audio_data
                        
                    if response["result"].get("finished", False):
                        break
                        
        except Exception as e:
            logger.error(f"MCP streaming error: {e}")
            # Fallback to standard API
            async for chunk in self._synthesize_fallback(text):
                yield chunk
                
    async def _synthesize_fallback(self, text: str) -> AsyncGenerator[bytes, None]:
        """Fallback TTS synthesis using standard HTTP API"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
                
            # Fish Audio TTS API endpoint (example - adjust based on actual API)
            url = "https://api.fish.audio/v1/tts"
            
            payload = {
                "text": text,
                "voice": self.voice_model,
                "format": "wav",
                "sample_rate": Config.AUDIO_SAMPLE_RATE
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            async with self.session.post(url, json=payload, headers=headers) as response:
                if response.status == 200:
                    # Read response in chunks for streaming
                    async for chunk in response.content.iter_chunked(Config.STREAM_BUFFER_SIZE):
                        yield chunk
                else:
                    logger.error(f"TTS API error: {response.status}")
                    
        except Exception as e:
            logger.error(f"Fallback TTS error: {e}")
            
    async def synthesize_complete(self, text: str) -> Optional[bytes]:
        """Complete TTS synthesis (non-streaming)"""
        audio_chunks = []
        async for chunk in self.synthesize_streaming(text):
            audio_chunks.append(chunk)
            
        if audio_chunks:
            return b''.join(audio_chunks)
        return None
        
    def play_audio_chunk(self, audio_data: bytes):
        """Play audio chunk immediately (for streaming playback)"""
        try:
            # Parse WAV data
            audio_io = io.BytesIO(audio_data)
            with wave.open(audio_io, 'rb') as wav_file:
                frames = wav_file.readframes(wav_file.getnframes())
                
                # Initialize PyAudio for playback
                p = pyaudio.PyAudio()
                stream = p.open(
                    format=p.get_format_from_width(wav_file.getsampwidth()),
                    channels=wav_file.getnchannels(),
                    rate=wav_file.getframerate(),
                    output=True
                )
                
                # Play the audio
                stream.write(frames)
                stream.stop_stream()
                stream.close()
                p.terminate()
                
        except Exception as e:
            logger.error(f"Audio playback error: {e}")
            
    async def synthesize_and_play_streaming(self, text: str):
        """Synthesize and play audio with minimal latency"""
        try:
            async for audio_chunk in self.synthesize_streaming(text):
                # Play each chunk as it arrives for minimal latency
                self.play_audio_chunk(audio_chunk)
                # Small delay to prevent audio buffer issues
                await asyncio.sleep(0.01)
                
        except Exception as e:
            logger.error(f"Streaming synthesis and playback error: {e}")
            
    async def preload_voice_model(self):
        """Preload voice model for faster first synthesis"""
        try:
            # Send a short test synthesis to preload the model
            await self.synthesize_complete("テスト")
            logger.info("Voice model preloaded successfully")
        except Exception as e:
            logger.warning(f"Voice model preload failed: {e}")