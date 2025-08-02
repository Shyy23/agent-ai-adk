import asyncio
from agent import call_agent_async

async def run_tests():
    # Test Case 1: Berita Valid
    print("\nTest Case 1: Berita Valid")
    await call_agent_async("latest research from MIT about AI")
    
    # Test Case 2: Berita Hoax
    print("\nTest Case 2: Potensial Hoax")
    await call_agent_async("AI takes over the world news")
    
    # Test Case 3: Clickbait
    print("\nTest Case 3: Potensial Clickbait")
    await call_agent_async("shocking AI discoveries 2025")
    
    # Test Case 4: Misleading
    print("\nTest Case 4: Potensial Misleading")
    await call_agent_async("AI dangers to humanity")

if __name__ == "__main__":
    asyncio.run(run_tests())