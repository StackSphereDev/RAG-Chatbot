import asyncio
import aiohttp
from app.core.config import settings

async def test_ollama():
    """Test Ollama connection and model availability"""
    base_url = settings.ollama_base_url
    model = settings.ollama_model
    
    print(f"Testing Ollama at {base_url}")
    print(f"Using model: {model}")
    
    try:
        # Test basic connection
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{base_url}/api/version") as response:
                if response.status == 200:
                    version = await response.json()
                    print(f"✅ Ollama is running: {version}")
                else:
                    print(f"❌ Ollama not responding: {response.status}")
                    return False
        
        # Test model availability
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{base_url}/api/show", json={"model": model}) as response:
                if response.status == 200:
                    model_info = await response.json()
                    print(f"✅ Model '{model}' is available")
                    return True
                else:
                    error = await response.text()
                    print(f"❌ Model '{model}' not available: {error}")
                    return False
                    
    except aiohttp.ClientError as e:
        print(f"❌ Cannot connect to Ollama: {e}")
        return False

async def test_simple_generation():
    """Test simple text generation"""
    base_url = settings.ollama_base_url
    model = settings.ollama_model
    
    try:
        data = {
            "model": model,
            "prompt": "Say 'Hello World' in one word.",
            "stream": False
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{base_url}/api/generate", json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ Generation test successful: {result.get('response', 'No response')}")
                    return True
                else:
                    error = await response.text()
                    print(f"❌ Generation failed: {error}")
                    return False
                    
    except Exception as e:
        print(f"❌ Generation test error: {e}")
        return False

if __name__ == "__main__":
    print("=== Ollama Status Test ===")
    
    # Test connection
    connected = asyncio.run(test_ollama())
    
    if connected:
        print("\n=== Generation Test ===")
        asyncio.run(test_simple_generation())
    else:
        print("\n❌ Please start Ollama first:")
        print("   - Install Ollama: https://ollama.ai/")
        print("   - Start Ollama: ollama serve")
        print("   - Pull model: ollama pull mistral")
