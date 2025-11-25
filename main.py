#!/usr/bin/env python3
"""
AI 談話ロボット - Raspberry Pi版
Google STT → ChatGPT → Fish Audio TTS (with MCP)
streamingによる低レイテンシ実装
"""

import asyncio
import logging
import signal
import sys
from typing import Optional
from modules.stt import GoogleSTTHandler
from modules.chatgpt import ChatGPTHandler
from modules.fish_tts import FishAudioTTSHandler
from modules.audio_handler import AudioHandler
from config import Config

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AITalkingRobot:
    def __init__(self):
        self.stt = GoogleSTTHandler()
        self.chatgpt = ChatGPTHandler()
        self.tts = None  # Will be initialized in async context
        self.audio = AudioHandler()
        self.running = False
        self.conversation_active = False
        
        # Performance optimization settings
        self.enable_streaming = True
        self.enable_quick_response = True
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.tts = FishAudioTTSHandler()
        await self.tts.__aenter__()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.tts:
            await self.tts.__aexit__(exc_type, exc_val, exc_tb)
        self.audio.cleanup()
        
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info("Shutdown signal received")
            self.running = False
            
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
    async def initialize(self):
        """Initialize all components"""
        logger.info("Initializing AI Talking Robot...")
        
        try:
            # Initialize TTS MCP connection
            await self.tts.initialize_mcp_connection()
            
            # Preload voice model for faster first synthesis
            await self.tts.preload_voice_model()
            
            # Set up audio parameters
            self.audio.set_vad_threshold(1500)  # Adjust based on environment
            self.audio.set_silence_duration(2.0)
            
            logger.info("Initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Initialization failed: {e}")
            return False
            
    async def listen_for_wake_word(self) -> bool:
        """Listen for wake word or voice activity"""
        logger.info("Listening for wake word...")
        
        try:
            # Simple voice activity detection
            self.audio.start_recording()
            await asyncio.sleep(0.5)  # Brief delay for mic to initialize
            
            # Wait for voice activity
            audio_data = await self.audio.record_until_silence()
            self.audio.stop_recording()
            
            if audio_data:
                # Quick STT check for wake word
                transcript = await self.stt.recognize_once(audio_data)
                if transcript:
                    logger.info(f"Detected speech: {transcript}")
                    # Simple wake word detection (expand as needed)
                    wake_words = ["こんにちは", "おはよう", "すみません", "ヘイ", "もしもし"]
                    if any(word in transcript for word in wake_words):
                        return True
                    
            return False
            
        except Exception as e:
            logger.error(f"Wake word detection error: {e}")
            return False
            
    async def conversation_loop(self):
        """Main conversation loop with streaming"""
        logger.info("Starting conversation...")
        
        # Greeting
        greeting = "こんにちは！何かお話ししましょうか？"
        logger.info(f"Robot: {greeting}")
        
        if self.enable_streaming:
            await self.tts.synthesize_and_play_streaming(greeting)
        else:
            audio_data = await self.tts.synthesize_complete(greeting)
            if audio_data:
                await self.audio.play_audio(audio_data)
                
        self.conversation_active = True
        
        while self.running and self.conversation_active:
            try:
                # Listen for user input
                logger.info("Listening...")
                self.audio.start_recording()
                
                # Record user speech
                audio_data = await self.audio.record_until_silence()
                self.audio.stop_recording()
                
                if not audio_data:
                    continue
                    
                # Speech-to-Text
                transcript = await self.stt.recognize_once(audio_data)
                if not transcript:
                    continue
                    
                logger.info(f"User: {transcript}")
                
                # Check for exit commands
                if any(word in transcript.lower() for word in ["終了", "バイバイ", "さようなら", "やめる"]):
                    break
                    
                # Generate response with ChatGPT
                if self.enable_streaming:
                    # Streaming response for lower latency
                    response_chunks = []
                    async for chunk in self.chatgpt.generate_response_stream(transcript):
                        response_chunks.append(chunk)
                        
                    full_response = ''.join(response_chunks)
                else:
                    full_response = await self.chatgpt.generate_response(transcript)
                    
                if not full_response:
                    full_response = "すみません、よく聞こえませんでした。"
                    
                logger.info(f"Robot: {full_response}")
                
                # Text-to-Speech and playback
                if self.enable_streaming:
                    await self.tts.synthesize_and_play_streaming(full_response)
                else:
                    audio_data = await self.tts.synthesize_complete(full_response)
                    if audio_data:
                        await self.audio.play_audio(audio_data)
                        
            except KeyboardInterrupt:
                logger.info("Conversation interrupted by user")
                break
            except Exception as e:
                logger.error(f"Conversation error: {e}")
                # Continue conversation even if there's an error
                continue
                
        # Goodbye message
        goodbye = "またお話ししましょう！さようなら。"
        logger.info(f"Robot: {goodbye}")
        
        if self.enable_streaming:
            await self.tts.synthesize_and_play_streaming(goodbye)
        else:
            audio_data = await self.tts.synthesize_complete(goodbye)
            if audio_data:
                await self.audio.play_audio(audio_data)
                
        self.conversation_active = False
        
    async def run(self):
        """Main run loop"""
        self.setup_signal_handlers()
        self.running = True
        
        # Initialize system
        if not await self.initialize():
            logger.error("Failed to initialize robot")
            return
            
        logger.info("AI Talking Robot started successfully")
        logger.info("Optimization settings:")
        logger.info(f"  - Streaming enabled: {self.enable_streaming}")
        logger.info(f"  - Quick response enabled: {self.enable_quick_response}")
        
        try:
            while self.running:
                # Wait for wake word
                if await self.listen_for_wake_word():
                    logger.info("Wake word detected, starting conversation")
                    await self.conversation_loop()
                    
                # Brief pause between wake word detection cycles
                await asyncio.sleep(1.0)
                
        except Exception as e:
            logger.error(f"Main loop error: {e}")
        finally:
            logger.info("AI Talking Robot shutting down...")
            self.running = False

async def main():
    """Entry point"""
    try:
        async with AITalkingRobot() as robot:
            await robot.run()
    except KeyboardInterrupt:
        logger.info("Program terminated by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        logger.info("Program ended")

if __name__ == "__main__":
    # Check Python version
    if sys.version_info < (3, 8):
        logger.error("Python 3.8 or higher is required")
        sys.exit(1)
        
    # Run the robot
    asyncio.run(main())