"""Shared Selenium setup for all TaskFlow end-to-end tests (pytest fixtures)."""
import os
import pathlib

import pytest
from selenium import webdriver

# Which deployment to test:
#   Docker Compose -> http://localhost:8080   (default)
#   Kubernetes     -> http://localhost:30080
APP_URL = os.getenv('APP_URL', 'http://localhost:8080').rstrip('/')
HEADLESS = os.getenv('HEADLESS', '1') != '0'      # HEADLESS=0 to watch the browser
SCREENSHOT_DIR = pathlib.Path(__file__).parent / 'screenshots'


@pytest.fixture(scope='session')
def app_url():
    return APP_URL


@pytest.fixture()
def driver(request):
    options = webdriver.ChromeOptions()
    if HEADLESS:
        options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1280,900')
    driver_path = os.getenv('CHROMEDRIVER_PATH')  # optional: only if the lab PC blocks downloads
    service = webdriver.ChromeService(executable_path=driver_path) if driver_path else None
    # Without CHROMEDRIVER_PATH, Selenium Manager downloads the matching ChromeDriver automatically
    browser = webdriver.Chrome(options=options, service=service)
    browser.implicitly_wait(2)
    yield browser
    # Save a screenshot of the final state of every test as evidence for the report
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    browser.save_screenshot(str(SCREENSHOT_DIR / f'{request.node.name}.png'))
    browser.quit()
