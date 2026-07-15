import os
from fastapi import FastAPI, HTTPException, Query
from playwright.async_api import (
    async_playwright,
    TimeoutError as PlaywrightTimeoutError,
)
from datetime import datetime, timedelta
from fastapi.middleware.cors import CORSMiddleware
import random
from dotenv import load_dotenv

load_dotenv()


app = FastAPI(
    title="Transperh Train Tracker API",
    description="Request a line and get all next stops",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows any local file or domain to access the API
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TRAIN_WEBSITE_URL = "https://www.transperth.wa.gov.au/timetables/details?Train="
TIME_INPUT_SELECTOR = "#txtTimeFilter"
SUBMIT_BUTTON_SELECTOR = "#updateButton"
TRAIN_ROW_SELECTOR = "li.timing-point"

raw_proxy_string = os.getenv("PROXY_LIST", "")

PROXY_POOL = []
if raw_proxy_string:
    # Split the long string into individual proxy items using commas
    for item in raw_proxy_string.split(","):
        parts = item.strip().split(":")

        # Verify it has all 4 expected components (IP, Port, User, Pass)
        if len(parts) == 4:
            ip, port, user, password = parts
            PROXY_POOL.append(
                {
                    "server": f"http://{ip}:{port}",
                    "username": user,
                    "password": password,
                }
            )

if not PROXY_POOL:
    print("WARNING: No proxies loaded from .env file. Running without proxy defense.")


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
        proxy = random.choice(PROXY_POOL)
        context = None

        try:
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                proxy=proxy,
            )
            page = await context.new_page()
            # Go To Line Website
            full_url = TRAIN_WEBSITE_URL + route + "+Line"

            await page.goto(full_url, wait_until="domcontentloaded")

            # Scrape each 15 minute period in the past hour
            delta = 15
            past_times = []
            for i in range(4):
                past_times.append(datetime.now() - timedelta(minutes=delta))
                delta += 15

            arriving_stations = []
            for past_time in past_times:
                time_string = past_time.strftime("%H:%M")
                print(time_string)

                await page.wait_for_selector(TIME_INPUT_SELECTOR, timeout=5000)
                await page.fill(TIME_INPUT_SELECTOR, time_string)
                await page.keyboard.press("Enter")

                await page.evaluate("document.querySelector('#updateButton').click()")
                await page.wait_for_timeout(2000)
                await page.wait_for_selector(
                    TRAIN_ROW_SELECTOR, state="visible", timeout=10000
                )

                extracted_data = await page.eval_on_selector_all(
                    TRAIN_ROW_SELECTOR,
                    "elements => elements.map(el => el.textContent.trim()).filter(text => text.length > 0)",
                )

                next_station_time = datetime.now() - (
                    datetime.now() - timedelta(minutes=61)
                )
                next_station = ""

                for data in extracted_data:
                    # Get time from string and convert it to datetime
                    parsed_time = datetime.strptime(data[:8], "%I:%M %p")
                    today = datetime.now().date()
                    final_datetime = parsed_time.replace(
                        year=today.year, month=today.month, day=today.day
                    )

                    time_since_departure = final_datetime - datetime.now()

                    if (
                        time_since_departure < next_station_time
                        and final_datetime > datetime.now()
                    ):
                        next_station_time = time_since_departure
                        next_station = data

                if next_station != "":
                    arriving_stations.append(next_station)

            return {
                "route_queried": route,
                "active_trains_count": len(arriving_stations),
                "trains": arriving_stations,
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
