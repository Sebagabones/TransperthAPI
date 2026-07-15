from fastapi import FastAPI, HTTPException, Query
from playwright.async_api import (
    async_playwright,
    TimeoutError as PlaywrightTimeoutError,
)
import time

app = FastAPI(
    title="Simplified Train Tracker API",
    description="A clean, single-purpose API to fetch train locations by route.",
    version="1.0.0",
)

# Hardcoded scraping configuration hidden from the user
TRAIN_WEBSITE_URL = "https://www.transperth.wa.gov.au/timetables/details?Train="
TIME_INPUT_SELECTOR = "#txtTimeFilter"
SUBMIT_BUTTON_SELECTOR = "#updateButton"
TRAIN_ROW_SELECTOR = "li.timing-point"


@app.get("/train-status")
async def get_train_status(
    route: str = Query(
        ..., description="The name or ID of the train route (e.g., 'North-Line')"
    ),
):

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        try:
            # 1. Automate navigating to the hidden tracking portal
            full_url = TRAIN_WEBSITE_URL + route + "+Line"

            await page.goto(full_url, wait_until="domcontentloaded")

            # 2. Automate entering the simple route string the user provided
            time_string = time.strftime("%H:%M")
            print(time_string)

            # await page.wait_for_selector(TIME_INPUT_SELECTOR, timeout=5000)
            # await page.fill(TIME_INPUT_SELECTOR, time_string)

            # 3. Automate clicking the submit action
            # await page.click(SUBMIT_BUTTON_SELECTOR)

            # 4. Wait for the dynamically rendered train results to load
            await page.wait_for_selector(TRAIN_ROW_SELECTOR, timeout=10000)

            # 5. Extract multiple data points and map them into a simplified output structure
            # Instead of just text strings, we parse the DOM elements into a clean list of objects
            # raw_trains = await page.locator(TRAIN_ROW_SELECTOR).all()
            extracted_data = await page.eval_on_selector_all(
                TRAIN_ROW_SELECTOR,
                "elements => elements.map(el => el.textContent.trim()).filter(text => text.length > 0)",
            )

            return {
                "route_queried": route,
                "active_trains_count": len(extracted_data),
                "trains": extracted_data,
            }

        except PlaywrightTimeoutError:
            raise HTTPException(
                status_code=404,
                detail=f"No live tracking data found for route '{route}'. The route may be inactive or invalid.",
            )
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Internal scraping automation error: {str(e)}"
            )
        finally:
            await browser.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
