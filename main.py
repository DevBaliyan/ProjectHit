import undetected_chromedriver as uc

# from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.keys import Keys
from time import sleep
# import ctypes
import DataManager as Data
import re


def script():
    driver.execute_script('''document.addEventListener("mouseleave", (event) => event.stopImmediatePropagation(), true);
    document.addEventListener("mouseout", (event) => event.stopImmediatePropagation(), true);
    
    Object.defineProperty(document, 'fullscreenElement', {
            get: function() { return true; }
        });
    console.log(`Done`);''')


def UpdateFile(filename, data):
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(data)



class elementWait:
    @staticmethod
    def WaitForElement(driver, byMethod, locator, wait_time=100, pause=0.5, message="Element was not found within the specified time."):
        try:
            element = WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((byMethod, locator))
                )
            sleep(pause)
            return element
        except TimeoutException:
            print(message)
            return 0



class Fetch:
    def __init__(self, driver):
        self.rank = 1
        self.driver = driver
        self.added = 0

    def fetchQuesSummaryBySection(self, tn):
        quesList = self.driver.find_elements(By.CSS_SELECTOR, "div.buttonslist")
        dic = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'H': 7}
        
        while True:
            try:
                quesList[self.rank - 1].click()
            except:
                print("BREAK--1")
                break

            print(self.rank)
            try:
                ques = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tbody/tr[1]').text
            except:
                ques = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tr/td[2]/div/div[1]/table').text

            finally:
                parent_div = self.driver.find_element(By.ID, f'answer_area_{self.rank}')
                tables = parent_div.find_elements(By.TAG_NAME, "table")

                opts = []
                for el in tables:
                    txt = el.text.strip()
                    if txt:
                        opts.append(txt)
                    else:
                        # fallback → try to fetch <img src>
                        try:
                            img = el.find_element(By.TAG_NAME, "img")
                            opts.append(img.get_attribute("src"))
                        except:
                            opts.append("")  # if even img not found
                sleep(0.5)
                ans_letter = self.driver.find_element(By.ID, f"correct_answer_span_{self.rank}").text
                ans = opts[dic[ans_letter]]

            print(ans, end=' ')#ques, opts, 
            if dm.addQuestionFromSummary(ques, opts, ans, tn, tn):
                self.added += 1
                print("Added")
            else:
                UpdateFile(f'{tn}.csv', f"{tn},'{ques}',{opts},{ans}\n")
            sleep(0.5)
            self.rank += 1

    def fetchQuesSummaryBySection_(self, tn):
        quesList = self.driver.find_elements(By.CSS_SELECTOR, "div.buttonslist")
        dic = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'H': 7}
        totalQues = len(quesList)

        while True:
            if self.rank > totalQues:
                break
            print(self.rank)

            try:
                ques = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tbody/tr[1]').text
            except:
                ques = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tr/td[2]/div/div[1]/table').text

            finally:
                parent_div = self.driver.find_element(By.ID, f'answer_area_{self.rank}')
                tables = parent_div.find_elements(By.TAG_NAME, "table")

                opts = []
                for el in tables:
                    txt = el.text.strip()
                    if txt:
                        opts.append(txt)
                    else:
                        # fallback → try to fetch <img src>
                        try:
                            img = el.find_element(By.TAG_NAME, "img")
                            opts.append(img.get_attribute("src"))
                        except:
                            opts.append("")  # if even img not found
                sleep(0.5)
                while not self.driver.find_element(By.ID, f"correct_answer_span_{self.rank}").text:
                    sleep(0.5)
                ans_letter = self.driver.find_element(By.ID, f"correct_answer_span_{self.rank}").text
                ans = opts[dic[ans_letter]]
            elementWait.WaitForElement(self.driver, By.XPATH, '/html/body/div[3]/div[2]/div[3]/span/a').click()

            print(ans, end=' ')#ques, opts, 
            if dm.addQuestionFromSummary(ques, opts, ans, tn, tn):
                self.added += 1
                print("Added")
            else:
                UpdateFile(f'{tn}.csv', f"{tn},'{ques}',{opts},{ans}\n")
            sleep(0.5)
            self.rank += 1

    def navigateSections(self, tn):
        sectionList = self.driver.find_elements(By.XPATH, '//*[@id="section"]/div')
        for section in sectionList:
            section.click()
            self.fetchQuesSummaryBySection_(tn)
            sleep(5)
        print(f"Added {self.added} questions to {tn}")


class Navigator:
    def __init__(self, driver):
        self.driver = driver
        self.currentTest = 0
    def Login(self):
        try:
            elementWait.WaitForElement(self.driver, By.XPATH, '//*[@id="pageid-1"]/header/div/div/div[3]/ul/li[1]/a').click()
            sleep(1)
            self.driver.find_element(By.NAME, "username").send_keys('100031465\tAB4683\n')
            sleep(5)
        except:
            pass
        finally:
            elementWait.WaitForElement(self.driver, By.XPATH, '//*[@id="content"]/div/app-dashboard/div[1]/div[2]/div/div[3]/div/div[1]/div[3]/div/a').click()
            elementWait.WaitForElement(self.driver, By.XPATH, '//*[@id="content"]/div/app-tests-menus/div/div[2]/div/div[1]/div/a').click()

            elementWait.WaitForElement(driver, By.XPATH, '//*[@id="content"]/div/app-tests-menus/div/div[2]/div/div[7]/div/a')
            element = driver.find_element(By.XPATH, '//*[@id="content"]/div/app-tests-menus/div/div[2]/div/div[7]/div/a')
            driver.execute_script("arguments[0].scrollIntoView(true);", element)
            driver.execute_script("arguments[0].click();", element)
            del element


    def openTestSummary(self):
        elementWait.WaitForElement(self.driver, By.CLASS_NAME, "mk-result-btn-n-design")
        while True:
            elementWait.WaitForElement(self.driver, By.CLASS_NAME, "mk-result-btn-n-design", message="List not loaded")
            testList = self.driver.find_elements(By.CLASS_NAME, "mk-result-btn-n-design")
            if self.currentTest >= len(testList):
                print(self.currentTest, len(testList), "BREAK")
                break

            sleep(0.8)
            i = testList[self.currentTest]
            #driver.execute_script("arguments[0].scrollIntoView(true);", i)
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", i)
            sleep(2)
            i.click()
            
            testName = elementWait.WaitForElement(self.driver, By.XPATH, '//*[@id="content"]/div/app-result-analysis/div/div[1]/h1').text[:-7]
            print(testName)

            
            elementWait.WaitForElement(self.driver, By.XPATH,'//*[@id="content"]/div/app-result-analysis/div/div[2]/div/div[2]/div[1]/div/div[1]/a').click()
            sleep(2)
            driver.switch_to.window(driver.window_handles[-1])
            elementWait.WaitForElement(driver, By.XPATH,
                                       '/html/body/table/tbody/tr/td/form/table/tbody/tr[1]/td/table/tbody/tr/td/div[3]/div[2]/input').click()
            elementWait.WaitForElement(driver, By.XPATH, '//*[@id="qno_1"]/table/tbody/tr[1]/td')
            fetch.navigateSections(testName)
            
            driver.get("https://student.hitbullseye.com/testzone/tests-list/Open%20Tests")
            sleep(10)

            self.currentTest += 1
            fetch.rank, fetch.added = 1, 0


#Driver Code
options = uc.ChromeOptions()#.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
#options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
options.add_argument("--start-maximized")
options.add_argument("--disable-popup-blocking")
options.add_argument(r"--user-data-dir=D:\Python\ProjectAutomation\DevExp")#Error if the directory is corrupt


# Reattach to the existing browser
driver = uc.Chrome(options=options)
print("Navigating to the test page...")
driver.get("https://www.hitbullseye.com/")
dm = Data.DataManager('Hitbull.db')

navigator = Navigator(driver)
fetch = Fetch(driver)

input()

navigator.Login()
#navigator.openTestSummary()

input()
#dm.close()
