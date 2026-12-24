import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select


def test_home_page_loads(driver, base_url):
    driver.get(base_url + "/")
    assert "Mini Shop" in driver.title
    assert driver.find_element(By.ID, "version").text.startswith("Version")


def test_products_are_listed(driver, base_url):
    driver.get(base_url + "/")
    rows = driver.find_elements(By.CSS_SELECTOR, "#products-table tr")
    assert len(rows) > 1, "product table should contain at least one product"


def test_add_user_workflow(driver, base_url):
    driver.get(base_url + "/")
    name = f"Selenium{int(time.time())}"
    driver.find_element(By.ID, "name").send_keys(name)
    driver.find_element(By.ID, "email").send_keys(f"{name.lower()}@test.com")
    driver.find_element(By.ID, "add-user-btn").click()
    assert "User added successfully" in driver.find_element(By.ID, "message").text
    assert name in driver.find_element(By.ID, "users-table").text


def test_place_order_workflow(driver, base_url):
    driver.get(base_url + "/")
    Select(driver.find_element(By.ID, "user_id")).select_by_index(0)
    Select(driver.find_element(By.ID, "product_id")).select_by_index(0)
    qty = driver.find_element(By.ID, "quantity")
    qty.clear()
    qty.send_keys("2")
    driver.find_element(By.ID, "order-btn").click()
    assert "Order placed successfully" in driver.find_element(By.ID, "message").text


def test_orders_page_shows_orders(driver, base_url):
    driver.get(base_url + "/orders")
    rows = driver.find_elements(By.CSS_SELECTOR, "#orders-table tr")
    assert len(rows) > 1, "at least one order should exist after placing an order"
