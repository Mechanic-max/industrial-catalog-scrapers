import csv
import os
import re
import time

import pandas as pd
import requests
import urllib3
from dotenv import load_dotenv
from scrapy.selector import Selector
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from urllib3.exceptions import InsecureRequestWarning

urllib3.disable_warnings(InsecureRequestWarning)
load_dotenv()

DOWNLOAD_DIRECTORY = "pdf"
OUT_NAME = "output.xlsx"


class BiofitScraper:
    """Scrapes BioFit laboratory & ergonomic seating product catalogs, images, and datasheets."""

    count = 0

    headers = {
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
            "image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Cache-Control": "max-age=0",
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        ),
        "sec-ch-ua": '"Google Chrome";v="119", "Chromium";v="119", "Not?A_Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def start(self):
        options = Options()
        options.add_experimental_option("detach", True)
        # options.add_argument("--headless")
        # options.add_argument("--no-sandbox")
        # options.add_argument("--disable-gpu")
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.110 Safari/537.36"
        )
        options.add_argument("start-maximized")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        self.driver = webdriver.Chrome(options=options)

    def target_url(self, url):
        print("Main_links:", url)
        response = self.session.get(url=url).content
        resp = Selector(text=response)
        all_category_links = resp.xpath(
            '//div[@class="grid-x large-up-4 medium-up-2"]/div[@class="cell"][1]//a[contains(@href,"category")]/@href'
        ).getall()
        for link in all_category_links:
            full_link = "https://www.biofit.com" + str(link)
            if full_link in (
                "https://www.biofit.com/category/by-environment",
                "https://www.biofit.com/category/by-line-and-series",
            ):
                print("Skipping aggregate category:", full_link)
            else:
                self.next_page(full_link)

    def next_page(self, category_url):
        response = self.session.get(url=category_url).content
        resp = Selector(text=response)
        product_section = resp.xpath("//section[@class='c-cat-products']")
        if not product_section:
            sub_category_links = resp.xpath(
                '//div[@class="grid-x grid-padding-x grid-padding-y large-up-3 c-4block"]//h4/a[contains(@href,"category")]/@href'
            ).getall()
            for link in sub_category_links:
                self.next_page(link)
        else:
            self.link_scrap(resp)
            next_button = resp.xpath(
                '//ul[@class="c-pagination-links"]//a[contains(text(),"Next")]/@href'
            ).extract_first()
            if next_button:
                next_url = "https://www.biofit.com" + str(next_button).strip()
                self.next_page(next_url)

    def link_scrap(self, resp):
        product_links = resp.xpath(
            '//section[@class="c-cat-products"]//a[contains(@href,"product")]/h4/parent::a/@href'
        ).getall()
        for pro in product_links:
            pro = str(pro)
            print("Saving Link:", pro)
            with open("Biofit_links.csv", "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([pro])

    def run_main(self):
        os.makedirs("img", exist_ok=True)
        os.makedirs(DOWNLOAD_DIRECTORY, exist_ok=True)
        self.login()
        with open("Biofit_links.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                link = row[0]
                print("Currently Scraping:", link)
                self.driver.get(link)
                time.sleep(5)
                html = self.driver.page_source
                resp = Selector(text=html)
                self.scrape(resp, link)

    def login(self):
        email = os.getenv("BIOFIT_EMAIL")
        password = os.getenv("BIOFIT_PASSWORD")
        if not email or not password:
            raise ValueError(
                "BIOFIT_EMAIL and BIOFIT_PASSWORD environment variables must be set."
            )

        url = "https://www.biofit.com/login"
        self.start()
        self.driver.get(url)
        time.sleep(5)

        email_input = self.driver.find_element(By.XPATH, "//input[@id='email']")
        password_input = self.driver.find_element(By.XPATH, "//input[@id='password']")
        email_input.send_keys(email)
        password_input.send_keys(password)
        password_input.send_keys(Keys.ENTER)
        time.sleep(15)

        # Sync authenticated browser cookies into requests session for PDF downloads
        for cookie in self.driver.get_cookies():
            self.session.cookies.set(cookie["name"], cookie["value"])

    def scrape(self, resp, link):
        title = resp.xpath("normalize-space(//h1/text())").extract_first()
        desc = resp.xpath(
            "normalize-space(//h1/following-sibling::p/text())"
        ).extract_first()
        sku = resp.xpath(
            'normalize-space(//p[@class="c-product__catalog-number"]/text())'
        ).extract_first()
        if sku:
            sku = str(sku).replace("Manuf Code:", "").strip()
        old_sku = resp.xpath(
            'normalize-space(//p[@class="c-product__catalog-number"]/span/text())'
        ).extract_first()
        recommended_for = resp.xpath(
            'normalize-space(//strong[contains(text(),"Recommended For:")]/parent::p/text()[last()])'
        ).extract_first()
        use_in = resp.xpath(
            'normalize-space(//strong[contains(text(),"Use In:")]/parent::p/text()[last()])'
        ).extract_first()
        brand = "biofit"
        img_src = resp.xpath(
            'normalize-space(//div[@class="c-product__square-img-content  "]//img[@class="js-main-img"]/@src)'
        ).extract_first()

        specification = []
        specs = resp.xpath(
            '//div[@id="specifications"]//ul[@class="c-product-tabs__list"]/li'
        )
        for spec in specs:
            key = spec.xpath("normalize-space(.//strong/text())").extract_first()
            value = spec.xpath(
                "normalize-space(.//strong/following-sibling::text())"
            ).extract_first()
            specification.append({key: value})

        key_features = []
        kfeatures = resp.xpath(
            '//div[@id="key-features"]//ul[@class="c-product-tabs__list"]/li'
        )
        for kfeature in kfeatures:
            key = kfeature.xpath("normalize-space(.//strong/text())").extract_first()
            value = kfeature.xpath(
                "normalize-space(.//strong/following-sibling::text())"
            ).extract_first()
            key_features.append({key: value})

        datasheet_link = resp.xpath(
            """normalize-space(//a[contains(text(),"Download this item's spec sheet ")]/@href)"""
        ).extract_first()
        if datasheet_link:
            datasheet_link = "https://www.biofit.com" + str(datasheet_link)

        print("datasheet_link:", datasheet_link)

        part_num = f"{brand}-{sku}".lower()
        for ch in [" ", "/", ".", "(", ")", ":"]:
            part_num = part_num.replace(ch, "-")
        part_num = re.sub("--+", "", part_num)
        part_num = re.sub("-$", "", part_num).strip()

        img_name = f"{part_num}.jpeg"
        datasheet_name = f"{part_num}-datasheet.pdf"

        if img_src:
            try:
                r = requests.get(img_src, verify=False)
                with open(os.path.join("img", img_name), "wb") as f:
                    f.write(r.content)
            except Exception:
                print("Couldn't download img file:", img_src)

        if datasheet_link:
            pdf_headers = dict(self.headers)
            pdf_headers["Referer"] = link
            try:
                response = self.session.get(datasheet_link, headers=pdf_headers)
                with open(os.path.join(DOWNLOAD_DIRECTORY, datasheet_name), "wb") as f:
                    f.write(response.content)
            except Exception:
                print("Couldn't download datasheet file:", datasheet_link)

        specification_str = "\n".join(
            [f"{k}: {v}" for spec in specification for k, v in spec.items()]
        )
        key_features_str = "\n".join(
            [f"{k}: {v}" for kfeature in key_features for k, v in kfeature.items()]
        )

        try:
            df = pd.read_excel(OUT_NAME)
        except Exception as e:
            df = pd.DataFrame(
                {
                    "Link": [],
                    "Title": [],
                    "Part Num": [],
                    "Manufacturer": [],
                    "SKU": [],
                    "Old SKU": [],
                    "Item img": [],
                    "Datasheet": [],
                    "Recommended For": [],
                    "Use in": [],
                    "Desc": [],
                    "Specification": [],
                    "Key Features": [],
                }
            )
            print(e)

        item = {
            "Link": link,
            "Title": title,
            "Part Num": part_num,
            "Manufacturer": brand,
            "SKU": sku,
            "Old SKU": old_sku,
            "Item img": img_name,
            "Datasheet": datasheet_name,
            "Recommended For": recommended_for,
            "Use in": use_in,
            "Desc": desc,
            "Specification": specification_str,
            "Key Features": key_features_str,
        }
        for key, value in item.items():
            print(f"{key}: {value}")
        print(f"\nNumber of records saved in excel: {self.count}\n")
        self.count += 1

        df = pd.concat([df, pd.DataFrame([item])], ignore_index=True)
        df.to_excel(OUT_NAME, index=False)

    def close(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = BiofitScraper()
    base_url = "https://www.biofit.com/"
    # scraper.target_url(base_url)
    scraper.run_main()
    scraper.close()
