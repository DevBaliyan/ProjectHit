#TASKLIST
#Update Database Schema to handle Input type question.
# import runpy
# runpy.run_path(r'C:\Users\Devba\PycharmProjects\HitbullAutomation\.venv\Scripts\activate_this.py')

import undetected_chromedriver as uc

# from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
# from selenium.webdriver.common.keys import Keys
from time import sleep
# import ctypes
import DataManager as Data
# import re

# ImageHashing Related
import hashlib
import requests
from PIL import Image
from io import BytesIO
# import base64

#
import json
from google import genai
from google.genai import types
# from types import MethodType
import random


class OptionFetchError(Exception):
    """Exception raised when unable to fetch options from the page"""

    def __init__(self, message="Error occurred while fetching options from the page"):
        self.message = message
        super().__init__(self.message)


def hsh(img: Image.Image) -> str:
    buf = BytesIO()
    img.save(buf, format="PNG")  # normalize format
    return hashlib.md5(buf.getvalue()).hexdigest()


def script_OLD():
    driver.execute_script('''document.addEventListener("mouseleave", (event) => event.stopImmediatePropagation(), true);
    document.addEventListener("mouseout", (event) => event.stopImmediatePropagation(), true);

    Object.defineProperty(document, 'fullscreenElement', {
            get: function() { return true; }
        });
    console.log(`Done`);''')


def script(driver):

    driver.execute_script(
        """
        // Basic mouse event blocking
        document.addEventListener("mouseleave", (event) => event.stopImmediatePropagation(), true);
        document.addEventListener("mouseout", (event) => event.stopImmediatePropagation(), true);

        // Make fullscreenElement appear truthy (note: typically this returns an element or null)
        Object.defineProperty(document, 'fullscreenElement', {
          get: function() { return true; }
        });

        console.log('Done');

        // Force visibility APIs to always report "visible"
        Object.defineProperty(document, "hidden", {
          get: function () { return false; }
        });
        Object.defineProperty(document, "visibilityState", {
          get: function () { return "visible"; }
        });

        // Prevent sites from listening to visibility / focus / blur / mouse leave/out events
        const blockedEvents = [
          "visibilitychange",
          "blur",
          "focus",
          "mouseleave",
          "mouseout",
          "lostpointercapture"
        ];

        const stopEvent = (e) => {
          e.stopImmediatePropagation();
          e.preventDefault();
        };

        blockedEvents.forEach(eventName => {
          window.addEventListener(eventName, stopEvent, true);
          document.addEventListener(eventName, stopEvent, true);
        });

        // Prevent redirection if page is hidden
        const originalAssign = window.location.assign;
        const originalReplace = window.location.replace;

        window.location.assign = function (url) {
          if (document.hidden) {
            console.log("Blocked redirect to:", url);
          } else {
            return originalAssign.call(window.location, url);
          }
        };

        window.location.replace = function (url) {
          if (document.hidden) {
            console.log("Blocked replace to:", url);
          } else {
            return originalReplace.call(window.location, url);
          }
        };

        // Expose manual triggers for Selenium
        window.triggerEvent = function (name) {
          let ev = new Event(name, { bubbles: true, cancelable: true });
          document.dispatchEvent(ev);
          window.dispatchEvent(ev);
        };
        """
    )

def UpdateFile(filename, data):
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(data)


class elementWait:
    @staticmethod
    def WaitForElement(driver, byMethod, locator, wait_time=100, pause=0.5,
                       message="Element was not found within the specified time."):
        try:
            element = WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((byMethod, locator))
            )
            sleep(pause)
            return element
        except TimeoutException:
            print(message)
            return 0


class Search:
    def __init__(self, api_key: str):
        """Initialize the client with an API key"""
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-flash"

    @staticmethod
    def pil_to_part(image: Image.Image) -> types.Part:
        """Convert a PIL image to a genai Part using bytes."""
        buf = BytesIO()
        image.save(buf, format="PNG")
        img_bytes = buf.getvalue()
        return types.Part.from_bytes(
            data=img_bytes,
            mime_type="image/png"
        )

    def SingleThinking(self, searchQuery, customPrompt=None):
        """Send text + images to Gemini and stream response"""
        parts = []
        for item in searchQuery:
            if isinstance(item, str):
                parts.append(types.Part.from_text(text=item))
            elif isinstance(item, Image.Image):
                parts.append(Search.pil_to_part(item))
            else:
                raise TypeError(f"Unsupported type: {type(item)}")

        contents = [types.Content(role="user", parts=parts)]

        generate_content_config = types.GenerateContentConfig(
            temperature=0.5,
            thinking_config=types.ThinkingConfig(thinking_budget=10000),
            # test Previous value 8000, working exceptional but slow.
            response_mime_type="application/json",
            response_schema=genai.types.Schema(
                type=genai.types.Type.OBJECT,
                required=["response"],
                properties={
                    "response": genai.types.Schema(type=genai.types.Type.INTEGER),
                },
            ),
            system_instruction=[
                types.Part.from_text(text="""Input format:
Sequence: question text; optional "Question Context Images:" + image objects; "Options:"; then, per option: "Option Text:" text (optional) and/or "Option Context Images:" + image objects. Image-only options may appear as images. Options are in order starting at 1.
Rules:
Consider all text and images.
Select a single best option.
Output one digit (1–8) only. No letters, words, or extra text.""" if customPrompt is None else customPrompt),
            ],
        )
        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=generate_content_config,
        )
        self.res = response
        self.con = contents
        try:
            result = json.loads(response.text)['response']
        except KeyError:
            print("Incorrect result format!")
            return None
        if isinstance(result, int):
            return result
        else:
            return 0

    ##        for chunk in self.client.models.generate_content_stream(
    ##            model=self.model,
    ##            contents=contents,
    ##            config=generate_content_config,
    ##        ):
    ##            print(chunk.text, end="")

    def simple_ask(self, question: str):
        """
        Handles text-only MCQs.
        Returns dict like {"response": <int>}
        """
        contents = [types.Content(role="user", parts=[types.Part.from_text(text=question)])]

        generate_content_config = types.GenerateContentConfig(
            temperature=0.3,
            response_mime_type="application/json",
            response_schema=genai.types.Schema(
                type=genai.types.Type.OBJECT,
                required=["response"],
                properties={
                    "response": genai.types.Schema(type=genai.types.Type.INTEGER),
                },
            ),
            system_instruction=[
                types.Part.from_text(text="""You are given a multiple-choice question with options in order 1–8.
Rules:
- Consider all text.
- Select only ONE correct option.
- Output one digit (1–8) only. No letters, words, or explanation."""), ],
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=generate_content_config,
        )
        return eval(response.text)  # → {"response": n}


# Lower Case Comparison might interfere with hashing.
class Attempter:
    def __init__(self, driver):
        self.rank = 1
        self.driver = driver
        self.searchQuery = []
        self.addedTo_ds = 0

    def attempt_(self, test):
        WebDriverWait(self.driver, 20).until(
            EC.presence_of_element_located(
                (By.CLASS_NAME, 'details')
            )
        )
        sleep(1)
        if test == -1:
            testPaths = self.driver.find_elements(By.LINK_TEXT, 'Resume Test') or self.driver.find_elements(By.LINK_TEXT, 'Start Now')
            if not testPaths:
                return

            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", testPaths[0])
            sleep(1)

            testPaths[0].click()
            testName = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="firstpage"]/table/tbody/tr[1]/td/table/tbody/tr/td[2]'))).text
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.LINK_TEXT, 'Next >>'))).click()
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.ID, 'disclaimer'))).click()
            self.driver.find_element(By.NAME, 'start').click()

            print(self.driver.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0"))
            sleep(0.5)
            print(self.driver.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0"))
            WebDriverWait(self.driver, 5).until(
                lambda d: d.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0")
            )

            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, 'current_qno')))
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.ID, 'floatingWindow'))).click()

            self.attempt(testName)
            sleep(0.5)
            #input('Continue- ') #test
            self.attempt_(-1)


        elif isinstance(test, int): #New #test #change
##            testPaths = self.driver.find_elements(By.LINK_TEXT, 'Resume Test') or self.driver.find_elements(By.LINK_TEXT, 'Start Now')[test:] #temp
            testPaths = self.driver.find_elements(By.LINK_TEXT, 'Start Now')[test:]
            if not testPaths:
                return

            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", testPaths[0])
            sleep(1)

            testPaths[0].click()
            testName = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="firstpage"]/table/tbody/tr[1]/td/table/tbody/tr/td[2]'))).text
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.LINK_TEXT, 'Next >>'))).click()
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.ID, 'disclaimer'))).click()
            self.driver.find_element(By.NAME, 'start').click()

            print(self.driver.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0"))
            sleep(0.5)
            print(self.driver.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0"))
            WebDriverWait(self.driver, 5).until(
                lambda d: d.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0")
            )

            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, 'current_qno')))
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.ID, 'floatingWindow'))).click()

            self.attempt(testName)
            sleep(0.5)
            #input('Continue- ') #test
            self.attempt_(test)
            return


        tests = self.driver.find_elements(By.XPATH,
                                          '//*[@id="content"]/div/app-tests-list-secure/div/div[2]/div[1]/div[3]/div/div/table/tr/td[1]')
        testPaths = self.driver.find_elements(By.XPATH,
                                             '//*[@id="content"]/div/app-tests-list-secure/div/div[2]/div[1]/div[3]/div/div/table/tr/td[3]')
        tests.pop(0)
        testPaths.pop(0)
        tests = list(map(lambda el: el.text, tests))
        status = list(map(lambda el: el.text, testPaths))

        if isinstance(test, str):
            test = tests.index(test)
            if 'Start Now' == status[test].strip():
                pass
            elif 'Resume' == status[test].strip():
                pass
            elif status[test].strip() == 'Result & Analysis':
                print('Test Already Completed')
            else:
                raise Exception(f"Test {test} not found!")


        elif isinstance(test, int) and False: #Temp Change: and False
            if status[test] == 'Start Now':
                testPaths[test].find_element(By.TAG_NAME, 'a').click()
                print('Starting- ')
            elif status[test] == 'Resume':
                testPaths[test].find_element(By.TAG_NAME, 'a').click()
                print('Resuming- ')
            elif status[test] == 'Result & Analysis':
                print('Test Already Completed')
            else:
                print('Issue with Test')
        return


    def attempt(self, tn, qNo=0):

        script(driver)

        quesList = self.driver.find_elements(By.CSS_SELECTOR, "div.buttonslist")
        totalQues = len(quesList)
        self.rank = qNo if qNo else self.rank

        while True:

            self.searchQuery.clear()

            if self.rank > totalQues:
                self.rank = 1
                self.driver.find_element(By.ID, 'activator').click()
                WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable((By.NAME, 'rd')))
                sleep(0.25)
                self.driver.find_element(By.NAME, 'rd').click()
                WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable((By.ID, 'close_confirmed'))).click()
                print('All QQuestion Completed')
                return

            print(self.rank, end='- ')

            # ---- Fetch Question ----
            try:
                ques_el = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tbody/tr[1]')
            except NoSuchElementException:
                ques_el = self.driver.find_element(By.XPATH,
                                                   f'//*[@id="qno_{self.rank}"]/table/tr/td[2]/div/div[1]/table')

                left_split = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tr/td[1]/div')
                dirText = left_split.text
                if dirText:
                    self.searchQuery.insert(0, dirText)

                directionImages = left_split.find_elements(By.TAG_NAME, "img")
                if directionImages:
                    self.searchQuery.append(f"Direction Context Images: ")
                    for dir_img in directionImages:
                        try:
                            src = dir_img.get_attribute("src")
                            img_bytes = requests.get(src).content
                            img = Image.open(BytesIO(img_bytes))
                            self.searchQuery.append(img)
                            # Try closing the image and see if it can still be seen used for queries.
                        except Exception as e:
                            print("Error hashing question image:", e)

            ques_text = ques_el.text.strip()
            self.searchQuery.append(ques_text)

            # Handle question images (if any)
            ques_imgs = ques_el.find_elements(By.TAG_NAME, "img")
            if ques_imgs:
                self.searchQuery.append(f"Question Context Images: ")
            for qimg in ques_imgs:
                try:
                    src = qimg.get_attribute("src")
                    img_bytes = requests.get(src).content
                    img = Image.open(BytesIO(img_bytes))
                    self.searchQuery.append(img)
                    hash_val = hsh(img)
                    ques_text += f" <imgd>{hash_val}</imgd>"
                except Exception as e:
                    print("Error hashing question image:", e)

            # ---- Fetch Options ----
            parent_div = self.driver.find_element(By.ID, f'answer_area_{self.rank}')
            tables = parent_div.find_elements(By.TAG_NAME, "table")
            opts = []
            lengthBeforeOptions = len(self.searchQuery)
            self.searchQuery.append('Options: ')

            onlyImagesInOptions = True
            for optionIndex, el in enumerate(tables):
                txt = el.text.strip()
                self.searchQuery.append(f"Option {optionIndex+1}: ")
                if txt:
                    onlyImagesInOptions = False
                    self.searchQuery.append(txt)
                    # Option text, but may also contain inline images
                    option_imgs = el.find_elements(By.TAG_NAME, "img")
                    if option_imgs:
                        self.searchQuery.append(f"Option {optionIndex+1} Context Images: ")
                    for oimg in option_imgs:
                        try:
                            src = oimg.get_attribute("src")
                            img_bytes = requests.get(src).content
                            img = Image.open(BytesIO(img_bytes))
                            self.searchQuery.append(img)
                            hash_val = hsh(img)
                            txt += f" <imgd>{hash_val}</imgd>"
                        except Exception as e:
                            print("Error hashing option image:", e)
                            raise OptionFetchError(f"Failed to fetch option at 343 {self.rank}: {str(e)}")
                    opts.append(txt)
                else:
                    # Option is only an image
                    try:
                        img = el.find_element(By.TAG_NAME, "img")
                        src = img.get_attribute("src")
                        img_bytes = requests.get(src).content
                        img = Image.open(BytesIO(img_bytes))
                        self.searchQuery.append(img)
                        hash_val = hsh(img)
                        opts.append(f"<imgd>{hash_val}</imgd>")
                    except Exception as e:
                        print(e)
                        opts.append("")


            correctRank = dm.fetchAnswerRank_(ques_text, opts) or ds.fetchAnswerRank_(ques_text, opts)
            self.ques_text, self.opts, self.correctRank = ques_text, opts, correctRank#Debugging
            testName = tn + ' ' + driver.find_element('css selector', 'a.section_change.active').text #Temps
            sleep(0.5)
            print(correctRank)
            if not correctRank:
                testName = tn + ' ' + driver.find_element('css selector', 'a.section_change.active').text #active_section
                try:
                    print('only----', onlyImagesInOptions)
                    correctRank = (s.SingleThinking(self.searchQuery) if not onlyImagesInOptions else
                        s.SingleThinking(attempt.searchQuery, 'Options Contain images. Output must be the rank of correct option.'))
                    print('1st Try-', correctRank)
                    #print(s.v1) #test
                    if correctRank > len(tables) and len(tables):
                        print('Inside If')
                        print(self.searchQuery[lengthBeforeOptions+1:])

                        self.searchQuery.append(f'LLM OUTPUT/RESPONSE: {correctRank}')
                        print(s.res)
                        correctRank = s.SingleThinking(self.searchQuery[lengthBeforeOptions+1:],
                                                       'OUTPUT MUST BE THE RANK OF THE CORRECT OPTION AND NOT ANYTHING ELSE. Here I am inputting Options and LLM Response. '
                                                       'Identify the rank of the Option. Consider ranks starting from 1.')
                        #? #update #idea I think I can use chat history for a kind of fine-tuned model to return just rank.
                        print('2nd Try-', correctRank)
                        #print(s.res) #test
                        
                        if correctRank > len(tables):
                            print('Trying If any element matches the rank;- ')
                            correctRank = opts.index(str(correctRank))
                            if correctRank > len(tables):
                                raise IndexError #change #update

                #IF API Limit is reached or any similar error from Client Side
                except genai.errors.ClientError as e:
                    print(e)
                    input('Continue ? ')
                    correctRank = s.SingleThinking(self.searchQuery)
                if tables:
                    correctIndex = correctRank - 1
                    ds.addQuestionFromSummary(ques_text, opts, opts[correctIndex], testName, testName) #changed
                    self.addedTo_ds += 1
                    print('Added- ', self.searchQuery, correctRank)
                else:
                    print("No Options, Maybe a input type question.")


            sl = int(15 + random.random()*25)
            # print('Sleeping for', sl)
            sleep(sl)  #??! #sleep
            if tables:
                correctIndex = correctRank - 1
                tables[correctIndex].find_element(By.NAME, f'radio_{self.rank}').click()

            else:
                parent_div.find_element(By.TAG_NAME, 'input').clear() #temp
                parent_div.find_element(By.TAG_NAME, 'input').send_keys(correctRank) #new #test #SendingRankNotIndex
                print('Input Type')
            sleep(0.5)

            # ---- Click Save And Next Button ----
            elementWait.WaitForElement(
                self.driver, By.LINK_TEXT, 'Save & Next', message='134'
            ).click()

            sleep(0.5)
            self.rank += 1

            #Break If the function attempt was called with a value of qNo. Might be needed for just one question.
            if qNo:
                break


# noinspection PyUnboundLocalVariable
class Fetch:
    def __init__(self, driver):
        self.rank = 1
        self.driver = driver
        self.added = 0
        self.searchQuery = []  # List containing query and supporting data like images.
        self.currentTestIndex = 0

    def fetch(self, test):
        WebDriverWait(self.driver, 20).until(
            EC.presence_of_element_located(
                (By.XPATH,
                 '//*[@id="content"]/div/app-tests-list-secure/div/div[2]/div[1]/div[3]/div/div/table/tr[2]/td[3]')
            )
        )
        sleep(1)
        if test == -1:
            testPaths = self.driver.find_elements(By.LINK_TEXT, 'Result & Analysis')

            #Open Test By Clicking on the link
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", testPaths[self.currentTestIndex])
            sleep(1)

            if self.currentTestIndex > 9 or self.currentTestIndex > len(testPaths) - 1:
                return

            testPaths[self.currentTestIndex].click()

            #Insert Logic to switch Tabs


            print(self.driver.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0"))
            sleep(0.5)
            print(self.driver.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0"))
            WebDriverWait(self.driver, 5).until(
                lambda d: d.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0")
            )
            testName = ''
            for i in range(50):
                testName = elementWait.WaitForElement(self.driver, By.XPATH,
                                                      '//*[@id="content"]/div/app-result-analysis/div/div[1]/h1',
                                                      message='193').text
                if testName:
                    break
                sleep(0.5)
            else:
                raise Exception("Test Name not found")

            sleep(1)
            driver.execute_script("window.scrollTo(0, 0);")
            elementWait.WaitForElement(self.driver, By.XPATH,
                                       '//*[@id="content"]/div/app-result-analysis/div/div[2]/div/div[2]/div[1]/div/div[1]/a',
                                       message='197').click()
            sleep(2)

            # Summary Opens in a new Tab. Refresh the current tab to improve Efficiency
            driver.back()

            # Switch to Summary tab and open summary and finally fetch the summary
            driver.switch_to.window(driver.window_handles[-1])
            elementWait.WaitForElement(driver, By.XPATH,
                                       '/html/body/table/tbody/tr/td/form/table/tbody/tr[1]/td/table/tbody/tr/td/div[3]/div[2]/input',
                                       message='201').click()
            elementWait.WaitForElement(driver, By.XPATH, '//*[@id="qno_1"]/table/tbody/tr[1]/td', message='202')
            # fetch.navigateSections(testName) #Currently Using AAlternate method
            fetch.fetchSummary_(testName)

            driver.switch_to.window(driver.window_handles[0])
            self.currentTestIndex += 1

            #input('Continue- ') #test
            self.fetch(-1)


    def fetchSummary(self, tn):
        quesList = self.driver.find_elements(By.CSS_SELECTOR, "div.buttonslist")
        dic = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'H': 7}
        totalQues = len(quesList)
        self.rank = 1

        while True:
            if self.rank > totalQues:
                break
            print(self.rank)

            # ---- Fetch Question ----
            try:
                ques_el = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tbody/tr[1]')
            except:
                ques_el = self.driver.find_element(By.XPATH,
                                                   f'//*[@id="qno_{self.rank}"]/table/tr/td[2]/div/div[1]/table')

            ques_text = ques_el.text.strip()
            # self.searchQuery.append(ques_text)

            # Handle question images (if any)
            ques_imgs = ques_el.find_elements(By.TAG_NAME, "img")
            # if ques_imgs:
                # self.searchQuery.append(f"Question Context Images: ")
            for qimg in ques_imgs:
                try:
                    src = qimg.get_attribute("src")
                    img_bytes = requests.get(src).content
                    img = Image.open(BytesIO(img_bytes))
                    # self.searchQuery.append(img)
                    hash_val = hsh(img)
                    ques_text += f" <imgd>{hash_val}</imgd>"
                except Exception as e:
                    print("Error hashing question image:", e)

            # ---- Fetch Options ----
            parent_div = self.driver.find_element(By.ID, f'answer_area_{self.rank}')
            tables = parent_div.find_elements(By.TAG_NAME, "table")
            opts = []
            # self.searchQuery.append("Options: ")

            for el in tables:
                txt = el.text.strip()
                if txt:
                    # self.searchQuery.append(f"Option Text: {txt}")
                    # Option text, but may also contain inline images
                    option_imgs = el.find_elements(By.TAG_NAME, "img")
                    # if option_imgs:
                        # self.searchQuery.append("Option Context Images: ")
                    for oimg in option_imgs:
                        try:
                            src = oimg.get_attribute("src")
                            img_bytes = requests.get(src).content
                            img = Image.open(BytesIO(img_bytes))
                            # self.searchQuery.append(img)
                            hash_val = hsh(img)
                            txt += f" <imgd>{hash_val}</imgd>"
                        except Exception as e:
                            print("Error hashing option image:", e)
                    opts.append(txt)
                else:
                    # Option is only an image
                    try:
                        img = el.find_element(By.TAG_NAME, "img")
                        src = img.get_attribute("src")
                        img_bytes = requests.get(src).content
                        img = Image.open(BytesIO(img_bytes))
                        # self.searchQuery.append(img)
                        hash_val = hsh(img)
                        opts.append(f"<imgd>{hash_val}</imgd>")
                    except Exception as e:
                        print("Issue With Options;")
                        opts.append("")
                        raise OptionFetchError(f"Failed to fetch option at rank {self.rank}: {str(e)}")

            sleep(0.5)

            # ---- Fetch Correct Answer Wait if not visible ----
            while not self.driver.find_element(By.ID, f"correct_answer_span_{self.rank}").text:
                sleep(0.5)
            ans_letter = self.driver.find_element(By.ID, f"correct_answer_span_{self.rank}").text
            ans = opts[dic[ans_letter]]

            # ---- Save Data ----
            elementWait.WaitForElement(
                self.driver, By.XPATH, '/html/body/div[3]/div[2]/div[3]/span/a', message='134'
            ).click()

            print(ans, end=' ')
            active_section = driver.find_element('css selector', 'a.section_change.active').text
            testName = tn + ' ' + active_section
            print(testName)

            if dm.addQuestionFromSummary(ques_text, opts, ans, testName, testName):
                self.added += 1
                print("Added")
            else:
                UpdateFile(f'{active_section}.csv', f"{testName}, {self.rank}, '{ques_text}',{opts},{ans}\n")
                print("Not Added")

            sleep(0.5)
            self.rank += 1

    def fetchSummary_(self, tn):

        quesList = self.driver.find_elements(By.CSS_SELECTOR, "div.buttonslist")
        dic = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'H': 7}
        totalQues = len(quesList)

        while True:

            self.searchQuery.clear()

            if self.rank > totalQues:
                self.rank = 1
                self.driver.find_element(By.ID, 'activator').click()
                sleep(1.55)
                WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable((By.ID, 'close_confirmed'))).click()
                print('All QQuestion Completed')
                return

            print(self.rank, end='- ')

            # ---- Fetch Question ----
            try:
                ques_el = self.driver.find_element(By.XPATH, f'//*[@id="qno_{self.rank}"]/table/tbody/tr[1]')
            except NoSuchElementException:
                ques_el = self.driver.find_element(By.XPATH,
                                                   f'//*[@id="qno_{self.rank}"]/table/tr/td[2]/div/div[1]/table')

            ques_text = ques_el.text.strip()
            # self.searchQuery.append(ques_text)

            # Handle question images (if any)
            ques_imgs = ques_el.find_elements(By.TAG_NAME, "img")
            # if ques_imgs:
            # self.searchQuery.append(f"Question Context Images: ")
            for qimg in ques_imgs:
                try:
                    src = qimg.get_attribute("src")
                    img_bytes = requests.get(src).content
                    img = Image.open(BytesIO(img_bytes))
                    # self.searchQuery.append(img)
                    hash_val = hsh(img)
                    ques_text += f" <imgd>{hash_val}</imgd>"
                except Exception as e:
                    print("Error hashing question image:", e)

            # ---- Fetch Options ----
            parent_div = self.driver.find_element(By.ID, f'answer_area_{self.rank}')
            tables = parent_div.find_elements(By.TAG_NAME, "table")
            opts = []
            # self.searchQuery.append("Options: ")

            for el in tables:
                txt = el.text.strip()
                if txt:
                    # self.searchQuery.append(f"Option Text: {txt}")
                    # Option text, but may also contain inline images
                    option_imgs = el.find_elements(By.TAG_NAME, "img")
                    # if option_imgs:
                    # self.searchQuery.append("Option Context Images: ")
                    for oimg in option_imgs:
                        try:
                            src = oimg.get_attribute("src")
                            img_bytes = requests.get(src).content
                            img = Image.open(BytesIO(img_bytes))
                            # self.searchQuery.append(img)
                            hash_val = hsh(img)
                            txt += f" <imgd>{hash_val}</imgd>"
                        except Exception as e:
                            print("Error hashing option image:", e)
                    opts.append(txt)
                else:
                    # Option is only an image
                    try:
                        img = el.find_element(By.TAG_NAME, "img")
                        src = img.get_attribute("src")
                        img_bytes = requests.get(src).content
                        img = Image.open(BytesIO(img_bytes))
                        # self.searchQuery.append(img)
                        hash_val = hsh(img)
                        opts.append(f"<imgd>{hash_val}</imgd>")
                    except Exception as e:
                        print("Issue With Options;")
                        opts.append("")
                        raise OptionFetchError(f"Failed to fetch option at rank {self.rank}: {str(e)}")

            sleep(0.5)

            # ---- Fetch Correct Answer Wait if not visible ----
            while not self.driver.find_element(By.ID, f"correct_answer_span_{self.rank}").text:
                sleep(0.5)
            ans_letter = self.driver.find_element(By.ID, f"correct_answer_span_{self.rank}").text
            ans = opts[dic[ans_letter]]

            # ---- Save Data ----
            elementWait.WaitForElement(
                self.driver, By.XPATH, '/html/body/div[3]/div[2]/div[3]/span/a', message='134'
            ).click()

            print(ans, end=' ')
            active_section = driver.find_element('css selector', 'a.section_change.active').text
            testName = tn + ' ' + active_section
            print(testName)

            if dm.addQuestionFromSummary(ques_text, opts, ans, testName, testName):
                self.added += 1
                print("Added")
            else:
                UpdateFile(f'{active_section}.csv', f"{testName}, {self.rank}, '{ques_text}',{opts},{ans}\n")
                print("Not Added")

            sleep(0.5)
            self.rank += 1



    def navigateSections(self, tn):
        sectionList = self.driver.find_elements(By.XPATH, "//*[starts-with(@id, 'sectiondiv_')]/div")

        for section in sectionList:
            section.click()
            self.fetchQuesSummaryBySection(tn + section.text)
            sleep(5)
        print(f"Added {self.added} questions to {tn}")


class Navigator:
    def __init__(self, driver):
        self.driver = driver
        self.currentTest = 0
    def Login(self, user, pwd):
        WebDriverWait(self.driver, 15).until(
            lambda d: d.execute_script("return document.readyState === 'complete'")
        )
        WebDriverWait(self.driver, 15).until(
            lambda d: d.execute_script("return typeof jQuery === 'undefined' || jQuery.active === 0")
        )
        try:
            #elementWait.WaitForElement(self.driver, By.XPATH, '//*[@id="pageid-1"]/header/div/div/div[3]/ul/li[1]/a', message='160').click()
            driver.execute_script('opeloginremote();')
            sleep(1)
            self.driver.find_element(By.NAME, "username").send_keys(f'{user}\t{pwd}\n')
            print('Entered')
            sleep(5)
        except:
            pass
        finally:
            elementWait.WaitForElement(self.driver, By.XPATH, '//*[@id="content"]/div/app-dashboard/div[1]/div[2]/div/div[3]/div/div[1]/div[3]/div/a', message='167').click()
            print('Ele 1')
            elementWait.WaitForElement(self.driver, By.XPATH, '//*[@id="content"]/div/app-tests-menus/div/div[2]/div/div[1]/div/a', message='168').click()
            print('Ele 2')

            elementWait.WaitForElement(driver, By.XPATH, '//*[@id="content"]/div/app-tests-menus/div/div[2]/div/div[7]/div/a', message='170')
            element = driver.find_element(By.XPATH, '//*[@id="content"]/div/app-tests-menus/div/div[2]/div/div[7]/div/a')
            driver.execute_script("arguments[0].scrollIntoView(true);", element)
            print('Scroll')
            driver.execute_script("arguments[0].click();", element)
            print('OpenYourSummary')
            del element

    def Logout(self):
        driver.find_element(By.XPATH, '//*[@id="userDropdown"]').click()
        logout_btn = WebDriverWait(self.driver, 15).until(EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, 'Log Out')))
        sleep(0.5)
        logout_btn.click()


# Driver Code
options = uc.ChromeOptions()  # .add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
# options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
options.add_argument("--start-maximized")
options.add_argument("--disable-popup-blocking")
options.add_argument(r"--user-data-dir=D:\Python\ProjectAutomation\DevExp") # Error if the directory is corrupt DevExp ChromeDev


# Reattach to the existing browser
driver = uc.Chrome(options=options, headless=True)
print("Navigating to the test page...")
driver.get("https://www.hitbullseye.com/")
dm = Data.DataManager('Hitbull_Latest_v1_1.db')
ds = Data.DataManager('Mukul.db')

navigator = Navigator(driver)
fetch = Fetch(driver)
attempt = Attempter(driver)

print("Here-? ")

# navigator.Login(user='100029776', pwd='Mani@123')


# Search Object
s = Search('AIzaSyCpdQ6mbYdoEoJljMeBD6nwoIEMQCvh4W0')
#attempt.attempt_(-1)
##fetch.fetch(-1)

# dm.close()
input()
# {
#     '100029776': 'Mani@123', #Chaudhary
#     '8252234934': 'Ayu@2609.', #Depression
#     '100031465': 'AB4683', #Gaurav
#     '100028765': '5859A8', #Ujjwal
#     '100028132': 'Jakhar@123', #Deepak
#     '100031884': '3EDBF1', #Mukul
#     '100031057': '389145', #Bhanot
#     '100031298': '83DB75', #Parate
#     '100031230': 'BF1A33',
#     '100032373': "6B8B51", #Mahir Sajad
#     '100027133': '1807@LPU', #Arman
#     '100199075': 'AA7F71', #Shubham
#     '100031625': '069808', #Abdul
# }
#FETCHALL

user_dic = {
    '100031625': '069808',
    '100031240': '8A867C',
    '100029776': 'Mani@123', #Chaudhary
    '100032373': "6B8B51", #Mahir Sajad
    '100027133': '1807@LPU', #Arman
    }

# user_dic = {'100031230': 'BF1A33'}
# user_dic = {'100030576': '4A45CA'}
for key, value in user_dic.items():
    navigator.Login(user=key, pwd=value)
    # fetch.fetch(-1)
    # fetch.currentTestIndex = 0

    attempt.attempt_(-1) #change #test

    navigator.Logout()

    sleep(10)

#Improve Memory Efficiency. Close PIL image Objects.
#Show the Number of questions added after fetching the summary.
