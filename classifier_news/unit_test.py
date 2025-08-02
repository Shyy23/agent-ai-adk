import pytest
from agent import classify_news, search_and_classify

@pytest.mark.asyncio
async def test_classify_news():
    # Test case untuk klasifikasi berita
    title = "Scientists Discover New AI Breakthrough"
    content = "Researchers at MIT have developed a new AI model that can understand human emotions with 99% accuracy."
    
    result = await classify_news(title, content)
    assert "status" in result
    assert "classification" in result
    assert "reasoning" in result

@pytest.mark.asyncio
async def test_search_and_classify():
    # Test case untuk pencarian dan klasifikasi
    query = "AI breakthrough 2025"
    result = await search_and_classify(query)
    
    assert "status" in result
    assert "results" in result
    assert len(result["results"]) > 0