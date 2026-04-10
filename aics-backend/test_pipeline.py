import asyncio
from pipeline.ingestion_pipeline import run_pipeline

async def test():
    print("Running pipeline...")
    signals = await run_pipeline()
    print(f"Got {len(signals)} analyzed signals")
    for s in signals[:5]: # print top 5
        print(f"Score: {s.confidence*14:.1f} | Source: {s.source} | Text: {s.text[:100]}...")

if __name__ == "__main__":
    asyncio.run(test())
