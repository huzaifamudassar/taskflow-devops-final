"""Selenium end-to-end tests for TaskFlow (Section D).

Run (app must be running):
    pip install -r requirements.txt
    pytest -v --html=report.html --self-contained-html
Against Kubernetes:   set APP_URL=http://localhost:30080  (PowerShell: $env:APP_URL="http://localhost:30080")
"""
import json
import time

from conftest import SCREENSHOT_DIR

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


def wait(driver, seconds=15):
    # The task list is re-drawn after every API call, so an element found a moment ago
    # can become "stale"; ignoring that error lets the wait simply look it up again.
    return WebDriverWait(driver, seconds, ignored_exceptions=[StaleElementReferenceException])


def unique(name):
    return f'{name} {int(time.time() * 1000)}'


def add_task(driver, title):
    field = driver.find_element(By.ID, 'task-title')
    field.clear()
    field.send_keys(title)
    driver.find_element(By.ID, 'add-button').click()
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, 'task-list'), title))


def task_row(driver, title):
    xpath = f"//article[contains(@class,'task')][.//span[@class='task-title' and text()='{title}']]"
    return wait(driver).until(EC.presence_of_element_located((By.XPATH, xpath)))


# ---------------------------------------------------------------- Test 1
def test_01_homepage_loads(driver, app_url):
    """Homepage opens, has the right title, heading, form and task list."""
    driver.get(app_url)
    assert 'TaskFlow' in driver.title
    heading = wait(driver).until(EC.visibility_of_element_located((By.TAG_NAME, 'h1')))
    assert heading.text == 'TaskFlow'
    assert driver.find_element(By.ID, 'task-form').is_displayed()
    assert driver.find_element(By.ID, 'task-list').is_displayed()


# ---------------------------------------------------------------- Test 2
def test_02_form_validation_rejects_empty_title(driver, app_url):
    """Submitting the form with an empty title shows a validation message."""
    driver.get(app_url)
    wait(driver).until(EC.element_to_be_clickable((By.ID, 'add-button'))).click()
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, 'message'), 'Please enter a task title.'))
    assert 'error' in driver.find_element(By.ID, 'message').get_attribute('class')


# ---------------------------------------------------------------- Test 3
def test_03_add_task_is_saved_and_counted(driver, app_url):
    """Form submit -> POST /api/tasks -> task appears in list and total counter goes up."""
    driver.get(app_url)
    wait(driver).until(lambda d: d.find_element(By.ID, 'total-count').text.isdigit()
                       and 'Loading' not in d.find_element(By.ID, 'task-list').text)
    before = int(driver.find_element(By.ID, 'total-count').text)
    title = unique('Selenium task')
    add_task(driver, title)
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, 'message'), 'Task added successfully.'))
    wait(driver).until(lambda d: int(d.find_element(By.ID, 'total-count').text) == before + 1)
    # reload the page: the task must still be there (it came from the database)
    driver.refresh()
    assert task_row(driver, title).is_displayed()


# ---------------------------------------------------------------- Test 4
def test_04_frontend_to_backend_to_database(driver, app_url):
    """Frontend badge shows backend+DB connected, and the API (through Nginx) returns JSON."""
    driver.get(app_url)
    wait(driver).until(EC.text_to_be_present_in_element(
        (By.ID, 'system-status-text'), 'Backend + database connected'))

    # Call the backend API through the frontend's /api proxy and check its JSON response
    driver.get(f'{app_url}/api/health')
    health = json.loads(driver.find_element(By.TAG_NAME, 'body').text)
    assert health['status'] == 'ok'
    assert health['database'] == 'connected'

    driver.get(f'{app_url}/api/tasks')
    tasks = json.loads(driver.find_element(By.TAG_NAME, 'body').text)
    assert isinstance(tasks, list)


# ---------------------------------------------------------------- Test 5
def test_05_navigation_between_views(driver, app_url):
    """Clicking the 'System info' tab shows live backend info; 'Tasks' tab goes back."""
    driver.get(app_url)
    driver.find_element(By.ID, 'nav-about').click()
    wait(driver).until(EC.visibility_of_element_located((By.ID, 'about-view')))
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, 'info-database'), 'connected'))
    assert driver.current_url.endswith('#about')
    assert not driver.find_element(By.ID, 'tasks-view').is_displayed()
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    driver.save_screenshot(str(SCREENSHOT_DIR / 'test_05_system_info_view.png'))  # evidence of backend/DB info

    driver.find_element(By.ID, 'nav-tasks').click()
    wait(driver).until(EC.visibility_of_element_located((By.ID, 'tasks-view')))
    assert not driver.find_element(By.ID, 'about-view').is_displayed()


# ---------------------------------------------------------------- Test 6
def test_06_update_status_and_delete_buttons(driver, app_url):
    """Status dropdown (PATCH) and Delete button (DELETE) work end to end."""
    driver.get(app_url)
    title = unique('Status test')
    add_task(driver, title)

    Select(task_row(driver, title).find_element(By.CLASS_NAME, 'status-select')).select_by_visible_text('Completed')
    wait(driver).until(lambda d: Select(task_row(d, title).find_element(By.CLASS_NAME, 'status-select'))
                       .first_selected_option.text == 'Completed')

    def click_delete(d):
        task_row(d, title).find_element(By.CLASS_NAME, 'delete').click()
        return True
    wait(driver).until(click_delete)
    wait(driver).until(EC.text_to_be_present_in_element((By.ID, 'message'), 'Task deleted.'))
    wait(driver).until_not(EC.text_to_be_present_in_element((By.ID, 'task-list'), title))
