import os

import pytest
from selenium import webdriver

APP_URL = os.getenv("APP_URL", "http://localhost:30080")
SELENIUM_URL = os.getenv("SELENIUM_URL", "http://localhost:4444/wd/hub")
SHOT_DIR = os.path.join(os.path.dirname(__file__), "screenshots")


@pytest.fixture
def base_url():
    return APP_URL.rstrip("/")


@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--window-size=1366,900")
    drv = webdriver.Remote(command_executor=SELENIUM_URL, options=opts)
    drv.implicitly_wait(10)
    yield drv
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a screenshot whenever a test fails."""
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" and rep.failed:
        drv = item.funcargs.get("driver")
        if drv:
            os.makedirs(SHOT_DIR, exist_ok=True)
            drv.save_screenshot(os.path.join(SHOT_DIR, f"{item.name}.png"))
