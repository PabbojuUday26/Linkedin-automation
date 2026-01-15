import time
import yaml
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from pathlib import Path
from logger import setup_logger

# Set up logging
logger = setup_logger('linkedin_bot')

class LinkedInJobBot:
    def __init__(self, config_path='../config/credentials.yaml'):
        self.load_config(config_path)
        self.driver = self.setup_browser()
        
    def load_config(self, config_path):
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as file:
                config = yaml.safe_load(file)
                self.username = config['linkedin']['username']
                self.password = config['linkedin']['password']
                self.resume_path = config['paths']['resume']
                self.headless = config['settings'].get('headless', False)
                logger.info("Configuration loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise

    def setup_browser(self):
        """Configure and return a Chrome WebDriver"""
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_argument("--disable-notifications")
            chrome_options.add_argument("--disable-infobars")
            chrome_options.add_argument("--disable-extensions")
            
            # Update this path to your chromedriver location if needed
            service = Service(executable_path='chromedriver')
            driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("Browser initialized successfully")
            return driver
        except Exception as e:
            logger.error(f"Failed to initialize browser: {e}")
            raise

    def login(self):
        """Log in to LinkedIn"""
        try:
            self.driver.get("https://www.linkedin.com/login")
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            
            # Enter credentials
            email_field = self.driver.find_element(By.ID, "username")
            email_field.send_keys(self.username)
            
            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(self.password)
            
            # Click login button
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            # Wait for login to complete
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.ID, "global-nav"))
            )
            logger.info("Login successful")
            return True
        except Exception as e:
            logger.error(f"Login failed: {e}")
            return False

    def search_jobs(self, keywords, location):
        """Search for jobs based on keywords and location"""
        try:
            self.driver.get("https://www.linkedin.com/jobs")
            
            # Wait for search input to be available
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_all_elements_located((By.CLASS_NAME, "jobs-search-box__text-input"))
            )
            
            # Enter search keywords
            search_keywords = self.driver.find_elements(By.CLASS_NAME, "jobs-search-box__text-input")[0]
            search_keywords.clear()
            search_keywords.send_keys(keywords)
            
            # Enter location
            search_location = self.driver.find_elements(By.CLASS_NAME, "jobs-search-box__text-input")[3]
            search_location.clear()
            search_location.send_keys(location)
            search_location.send_keys(Keys.RETURN)
            
            # Wait for results to load
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CLASS_NAME, "jobs-search-results-list"))
            )
            logger.info(f"Job search completed for {keywords} in {location}")
            return True
        except Exception as e:
            logger.error(f"Job search failed: {e}")
            return False

    def apply_for_job(self, easy_apply=True):
        """Apply for a job with optional Easy Apply"""
        try:
            # Wait for job listings to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_all_elements_located((By.CLASS_NAME, "job-card-container"))
            )
            
            # Get all job listings
            job_listings = self.driver.find_elements(By.CLASS_NAME, "job-card-container")
            
            for job in job_listings:
                try:
                    job.click()
                    time.sleep(2)  # Wait for job details to load
                    
                    # Check for Easy Apply button
                    if easy_apply:
                        try:
                            apply_button = WebDriverWait(self.driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'jobs-apply-button')]"))
                            )
                            apply_button.click()
                            logger.info("Easy Apply button clicked")
                            
                            # Handle the application process
                            if self.complete_easy_apply():
                                logger.info("Application submitted successfully")
                            else:
                                logger.warning("Failed to complete application")
                                self.dismiss_application()
                            
                        except (NoSuchElementException, TimeoutException):
                            logger.info("No Easy Apply option for this job, skipping")
                            continue
                    
                except Exception as e:
                    logger.error(f"Error processing job: {e}")
                    continue
                    
            return True
        except Exception as e:
            logger.error(f"Job application process failed: {e}")
            return False

    def complete_easy_apply(self):
        """Complete the Easy Apply form"""
        try:
            # Wait for the application form to appear
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "jobs-easy-apply-content"))
            )
            
            # Handle multi-page applications
            while True:
                try:
                    # Check if submit button is available
                    submit_button = self.driver.find_elements(
                        By.XPATH, "//button[contains(@aria-label, 'Submit application')]"
                    )
                    
                    if submit_button:
                        submit_button[0].click()
                        time.sleep(2)
                        logger.info("Application submitted")
                        return True
                    
                    # Click next button if available
                    next_button = self.driver.find_elements(
                        By.XPATH, "//button[contains(@aria-label, 'Continue to next step')]"
                    )
                    
                    if next_button:
                        next_button[0].click()
                        time.sleep(2)
                    else:
                        logger.warning("No next or submit button found")
                        return False
                        
                except Exception as e:
                    logger.error(f"Error in application process: {e}")
                    return False
                    
        except Exception as e:
            logger.error(f"Easy Apply process failed: {e}")
            return False

    def dismiss_application(self):
        """Discard the current application"""
        try:
            discard_button = self.driver.find_element(
                By.XPATH, "//button[contains(@data-control-name, 'discard_application_confirm_btn')]"
            )
            discard_button.click()
            time.sleep(1)
            logger.info("Application discarded")
        except Exception as e:
            logger.error(f"Failed to discard application: {e}")

    def close(self):
        """Close the browser"""
        try:
            self.driver.quit()
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")

if __name__ == "__main__":
    try:
        bot = LinkedInJobBot()
        if bot.login():
            if bot.search_jobs("Software Engineer", "United States"):
                bot.apply_for_job()
        bot.close()
    except Exception as e:
        logger.error(f"Main execution error: {e}")
