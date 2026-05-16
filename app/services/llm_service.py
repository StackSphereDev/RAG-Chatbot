import aiohttp
import json
from typing import Dict, List, Optional
from app.core.config import settings
from app.core.exceptions import LLMError


class LLMService:
    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
    
    async def _make_request(self, endpoint: str, data: Dict) -> Dict:
        """Make HTTP request to Ollama API"""
        try:
            url = f"{self.base_url}{endpoint}"
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise LLMError(f"LLM API request failed: {response.status} - {error_text}")
                    
                    return await response.json()
                    
        except aiohttp.ClientError as e:
            raise LLMError(f"Failed to connect to LLM service: {str(e)}")
        except Exception as e:
            raise LLMError(f"LLM service error: {str(e)}")
    
    async def check_model_available(self) -> bool:
        """Check if the specified model is available"""
        try:
            data = {"model": self.model}
            result = await self._make_request("/api/show", data)
            return "model" in result
            
        except LLMError:
            return False
    
    async def generate_response(
        self, 
        query: str, 
        context: List[str], 
        chat_history: List[Dict] = None
    ) -> str:
        """Generate response using LLM with context and history"""
        try:
            # Prepare context text
            context_text = "\n\n".join([f"Context {i+1}: {ctx}" for i, ctx in enumerate(context)])
            
            # Prepare chat history
            history_text = ""
            if chat_history:
                history_lines = []
                for msg in chat_history[-5:]:  # Last 5 messages
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    if role in ["user", "assistant"]:
                        history_lines.append(f"{role.capitalize()}: {content}")
                history_text = "\n".join(history_lines)
            
            # Create prompt
            system_prompt = """You are a helpful AI assistant that answers questions based ONLY on the provided context.

Rules:
1. Answer ONLY using information from the provided context
2. If the context doesn't contain the answer, say "I cannot find the answer in the provided documents"
3. Be concise and accurate
4. If multiple contexts are provided, synthesize information from all relevant contexts
5. Do not make up information or use external knowledge"""

            prompt = f"""{system_prompt}

Chat History:
{history_text}

Context Information:
{context_text}

User Question: {query}

Answer:"""

            # Prepare request data
            data = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "max_tokens": 1000
                }
            }
            
            # Make request
            result = await self._make_request("/api/generate", data)
            
            # Extract response
            response = result.get("response", "")
            
            # Clean up response
            response = response.strip()
            
            # Validate response
            if not response:
                raise LLMError("Empty response from LLM")
            
            return response
            
        except LLMError:
            raise
        except Exception as e:
            raise LLMError(f"Failed to generate response: {str(e)}")
    
    async def generate_streaming_response(
        self, 
        query: str, 
        context: List[str], 
        chat_history: List[Dict] = None
    ):
        """Generate streaming response using LLM"""
        try:
            print(f"LLM Service: Starting streaming response for query: {query[:50]}...")
            print(f"LLM Service: Base URL: {self.base_url}, Model: {self.model}")
            
            # Prepare context text
            context_text = "\n\n".join([f"Context {i+1}: {ctx}" for i, ctx in enumerate(context)])
            
            # Prepare chat history
            history_text = ""
            if chat_history:
                history_lines = []
                for msg in chat_history[-5:]:  # Last 5 messages
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    if role in ["user", "assistant"]:
                        history_lines.append(f"{role.capitalize()}: {content}")
                history_text = "\n".join(history_lines)
            
            # Create prompt
            system_prompt = """You are a helpful AI assistant that answers questions based ONLY on the provided context.

Rules:
1. Answer ONLY using information from the provided context
2. If the context doesn't contain the answer, say "I cannot find the answer in the provided documents"
3. Be concise and accurate
4. If multiple contexts are provided, synthesize information from all relevant contexts
5. Do not make up information or use external knowledge"""

            prompt = f"""{system_prompt}

Chat History:
{history_text}

Context Information:
{context_text}

User Question: {query}

Answer:"""

            # Prepare request data
            data = {
                "model": self.model,
                "prompt": prompt,
                "stream": True,
                "options": {
                    "temperature": 0.1,
                    "top_p": 0.9,
                    "max_tokens": 1000
                }
            }
            
            # Make streaming request
            url = f"{self.base_url}/api/generate"
            print(f"LLM Service: Making request to {url}")
            
            async with aiohttp.ClientSession() as session:
                print("LLM Service: Creating HTTP session...")
                async with session.post(url, json=data) as response:
                    print(f"LLM Service: Response status: {response.status}")
                    if response.status != 200:
                        error_text = await response.text()
                        print(f"LLM Service: Error response: {error_text}")
                        raise LLMError(f"LLM API request failed: {response.status} - {error_text}")
                    
                    print("LLM Service: Starting to read streaming response...")
                    async for line in response.content:
                        if line:
                            try:
                                line_str = line.decode('utf-8').strip()
                                if line_str:
                                    chunk_data = json.loads(line_str)
                                    if "response" in chunk_data:
                                        yield chunk_data["response"]
                                    if chunk_data.get("done", False):
                                        break
                            except json.JSONDecodeError:
                                continue
                                
        except LLMError:
            raise
        except Exception as e:
            raise LLMError(f"Failed to generate streaming response: {str(e)}")


# Global LLM service instance
llm_service = LLMService()
