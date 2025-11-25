import asyncio
import logging
from typing import AsyncGenerator, List, Dict, Optional
import openai
from config import Config

logger = logging.getLogger(__name__)

class ChatGPTHandler:
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=Config.OPENAI_API_KEY)
        self.conversation_history: List[Dict[str, str]] = []
        self.system_prompt = """あなたは親しみやすいAIアシスタントです。
ユーザーとの自然な会話を心がけ、簡潔で分かりやすい回答をしてください。
音声で読み上げられるため、読みやすい日本語で回答してください。"""
        
    def set_system_prompt(self, prompt: str):
        """Set custom system prompt for the conversation"""
        self.system_prompt = prompt
        
    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []
        
    def add_to_history(self, role: str, content: str):
        """Add message to conversation history"""
        self.conversation_history.append({"role": role, "content": content})
        
        # Keep only last 10 exchanges to prevent token overflow on Raspberry Pi
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]
            
    def _prepare_messages(self, user_input: str) -> List[Dict[str, str]]:
        """Prepare messages for API call including system prompt and history"""
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.conversation_history)
        messages.append({"role": "user", "content": user_input})
        return messages
        
    async def generate_response(self, user_input: str) -> Optional[str]:
        """Generate a complete response from ChatGPT"""
        try:
            messages = self._prepare_messages(user_input)
            
            response = await self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=messages,
                max_tokens=150,  # Limit for faster response on Pi
                temperature=0.7
            )
            
            assistant_response = response.choices[0].message.content.strip()
            
            # Add to conversation history
            self.add_to_history("user", user_input)
            self.add_to_history("assistant", assistant_response)
            
            return assistant_response
            
        except Exception as e:
            logger.error(f"ChatGPT API error: {e}")
            return None
            
    async def generate_response_stream(self, user_input: str) -> AsyncGenerator[str, None]:
        """Generate streaming response from ChatGPT for lower latency"""
        try:
            messages = self._prepare_messages(user_input)
            
            stream = await self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=messages,
                max_tokens=150,
                temperature=0.7,
                stream=True
            )
            
            full_response = ""
            async for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    content = chunk.choices[0].delta.content
                    full_response += content
                    yield content
                    
            # Add complete conversation to history
            if full_response:
                self.add_to_history("user", user_input)
                self.add_to_history("assistant", full_response)
                
        except Exception as e:
            logger.error(f"ChatGPT streaming error: {e}")
            yield f"申し訳ございませんが、エラーが発生しました: {str(e)}"
            
    async def generate_quick_response(self, user_input: str) -> Optional[str]:
        """Generate a quick, short response for faster interaction"""
        try:
            # Use a more concise system prompt for quick responses
            quick_prompt = "簡潔に1-2文で回答してください。"
            messages = [
                {"role": "system", "content": quick_prompt},
                {"role": "user", "content": user_input}
            ]
            
            response = await self.client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=messages,
                max_tokens=50,  # Very short for quick responses
                temperature=0.5
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Quick response error: {e}")
            return "すみません、少し待ってください。"