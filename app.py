import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from playwright.async_api import (
    async_playwright,
    TimeoutError as PlaywrightTimeoutError,
)
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="Dynamic Web Scraper API",
    description="An API that spins up a browser instance to scrape JS-rendered pages.",
    version="2.0.0",
)


class ScrapeRequest(BaseModel):
    url: HttpUrl
    selector: str
    timeout_ms: int = 10000  # Default to wait up to 10 seconds


@app.post("/scrape")
async def scrape_dynamic_website(payload: ScrapeRequest):
    target_url = str(payload.url)

    # Initialize the asynchronous Playwright engine
    async with async_playwright() as p:
        # Launch a headless Chromium browser instance
        browser = await p.chromium.launch(headless=True)

        # Emulate a standard desktop browser environment
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720},
        )

        page = await context.new_page()

        try:
            # 1. Navigate to the page
            # 'wait_until="domcontentloaded"' gets us through the initial load quickly
            await page.goto(target_url, wait_until="domcontentloaded")

            # 2. THE FIX: Explicitly wait for your selector to appear in the DOM
            # This halts execution until the JavaScript loads the target element
            await page.wait_for_selector(payload.selector, timeout=payload.timeout_ms)

            # 3. Target and evaluate the elements to pull their text content
            # This executes standard querySelectorAll mapping in the browser context
            extracted_data = await page.eval_on_selector_all(
                payload.selector,
                "elements => elements.map(el => el.textContent.trim()).filter(text => text.length > 0)",
            )

            return {
                "url": target_url,
                "selector": payload.selector,
                "count": len(extracted_data),
                "results": extracted_data,
            }

        except PlaywrightTimeoutError:
            raise HTTPException(
                status_code=408,
                detail=f"Timed out waiting for selector '{payload.selector}' to load within {payload.timeout_ms}ms.",
            )
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"An error occurred while scraping: {str(e)}"
            )
        finally:
            # Ensure the browser cleanly terminates to prevent memory leaks
            await browser.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
