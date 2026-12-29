import csv
import os
import re
import time

import pandas as pd
import requests
import urllib3
from scrapy.selector import Selector
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from urllib3.exceptions import InsecureRequestWarning

urllib3.disable_warnings(InsecureRequestWarning)

item_links = [
    # "https://www.ellsworth.com/products/adhesives/",
    # "https://www.ellsworth.com/products/conformal-coatings/",
    # "https://www.ellsworth.com/products/dispensing-equipment-supplies/",
    # "https://www.ellsworth.com/products/encapsulants/",
    # "https://www.ellsworth.com/products/labeling-printing-inks/",
    # "https://www.ellsworth.com/products/lubricant-products/",
    # "https://www.ellsworth.com/products/maintenance-repair-products/",
    # "https://www.ellsworth.com/products/sealants/",
    # "https://www.ellsworth.com/products/soldering-materials-equipment/",
    "https://www.ellsworth.com/products/static-control-materials-equipment/",
    "https://www.ellsworth.com/products/surface-preparation-materials/",
    "https://www.ellsworth.com/products/tapes/",
    "https://www.ellsworth.com/products/thermally-conductive-materials/",
    "https://www.ellsworth.com/products/uv-curing-equipment/",
]
OUT_NAME = "output.xlsx"


class EllsworthScraper:
    """Scrapes specialty chemicals, adhesives, and equipment from Ellsworth Adhesives."""

    count = 0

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

    def normalize_price(self, price):
        price = str(price)
        for token in ["(", ")", "each", "$", ","]:
            price = price.replace(token, "")
        return price.strip()

    def target_url(self):
        self.start()
        for li in item_links:
            self.driver.get(li)
            time.sleep(5)
            print("Main_links:", li)
            self.max_page_limit()
            self.link_scrap()

    def max_page_limit(self):
        time.sleep(3)
        element = self.driver.find_element(
            By.XPATH, "//div[@class='results-products-options-perpage']/select"
        )
        select = Select(element)
        select.select_by_visible_text("50")
        time.sleep(5)

    def link_scrap(self):
        html = self.driver.page_source
        resp = Selector(text=html)
        total_pages = int(
            str(
                resp.xpath(
                    "//div[@class='results-products-options-pagination']/ul/li[last()-1]/a/text()"
                ).extract_first()
            ).strip()
        )

        for _ in range(total_pages):
            html = self.driver.page_source
            resp = Selector(text=html)
            product_links = resp.xpath(
                "//div[@class='results-products-item-info']/a/@href"
            ).getall()
            for pro in product_links:
                pro = "https://www.ellsworth.com" + str(pro)
                with open("links.csv", "a", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file)
                    writer.writerow([pro])
            self.driver.find_element(
                By.XPATH,
                "//div[@class='results-products-options-pagination']/ul/li[last()]/a",
            ).click()
            time.sleep(10)

    def scrape_products(self):
        os.makedirs("img", exist_ok=True)
        os.makedirs("pdf", exist_ok=True)
        self.start()
        with open("links.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                link = row[0]
                self.driver.get(link)
                time.sleep(2)
                print(link)

                try:
                    title = self.driver.find_element(
                        By.XPATH,
                        '//div[@class="equal-height-prodhead col-xs-12 col-md-6 prod-header-title"]/h1',
                    ).text
                    print(title)
                except Exception:
                    title = " "

                try:
                    part_num = self.driver.find_element(
                        By.XPATH, '//div[@class="col-lg-12 prd-num"]/span'
                    ).text
                    print(part_num)
                except Exception:
                    part_num = " "

                try:
                    manufacturer = self.driver.find_element(
                        By.XPATH,
                        '//div[@class="equal-height-prodhead mobile-equal-height-prodhead col-xs-6 col-md-3 add-to"]/a',
                    ).get_attribute("href")
                except Exception:
                    manufacturer = " "

                try:
                    manufacturer_sku = self.driver.find_element(
                        By.XPATH, '//span[@itemprop="mpn"]'
                    ).get_attribute("content")
                    print(manufacturer_sku)
                except Exception:
                    manufacturer_sku = " "

                try:
                    item_img = self.driver.find_element(
                        By.XPATH, '//div[@class="col-md-5 prod-detail-img"]/img'
                    ).get_attribute("src")
                    print(item_img)
                except Exception:
                    item_img = " "

                part_num = str(part_num).upper()
                for ch in [" ", "/", ".", "(", ")"]:
                    part_num = part_num.replace(ch, "-")
                part_num = re.sub("--+", "", part_num)
                part_num = re.sub("-$", "", part_num).strip()

                title = str(title)
                for ch in ["/", ".", "(", ")"]:
                    title = title.replace(ch, "-")
                title = re.sub("--+", "", title)
                title = re.sub("-$", "", title).strip()

                m = re.search(r"manufacturers/([^/]+)", str(manufacturer))
                if m:
                    manufacturer = m.group(1)
                manufacturer = str(manufacturer).upper().strip()
                print("manufacturer:", manufacturer)

                if manufacturer and part_num:
                    part_num = f"{manufacturer}-{part_num}"

                item_img_final = f"{part_num}.jpeg"
                msds_final = f"{part_num}-MSDS.pdf"
                datasheet_final = f"{part_num}-DATASHEET.pdf"

                try:
                    if part_num:
                        r = requests.get(item_img, verify=False)
                        with open(os.path.join("img", item_img_final), "wb") as f:
                            f.write(r.content)
                except Exception:
                    pass

                html = self.driver.page_source
                resp = Selector(text=html)

                qty_1 = resp.xpath(
                    "(//span[@itemprop='eligibleQuantity'])[1]/text()"
                ).extract_first()
                price_1 = self.normalize_price(
                    resp.xpath(
                        "(//span[@itemprop='eligibleQuantity'])[1]/parent::td/following-sibling::td[1]/span[1]/span/text()"
                    ).extract_first()
                )
                price_each_1 = self.normalize_price(
                    resp.xpath(
                        "(//span[@itemprop='eligibleQuantity'])[1]/parent::td/following-sibling::td[1]/span[1]/text()"
                    ).extract_first()
                )
                qty_2 = resp.xpath(
                    "(//span[@itemprop='eligibleQuantity'])[2]/text()"
                ).extract_first()
                price_2 = self.normalize_price(
                    resp.xpath(
                        "(//span[@itemprop='eligibleQuantity'])[2]/parent::td/following-sibling::td[1]/span[1]/span/text()"
                    ).extract_first()
                )
                price_each_2 = self.normalize_price(
                    resp.xpath(
                        "(//span[@itemprop='eligibleQuantity'])[2]/parent::td/following-sibling::td[1]/span[1]/text()"
                    ).extract_first()
                )
                qty_3 = resp.xpath(
                    "(//span[@itemprop='eligibleQuantity'])[3]/text()"
                ).extract_first()
                price_3 = self.normalize_price(
                    resp.xpath(
                        "(//span[@itemprop='eligibleQuantity'])[3]/parent::td/following-sibling::td[1]/span[1]/span/text()"
                    ).extract_first()
                )
                price_each_3 = self.normalize_price(
                    resp.xpath(
                        "(//span[@itemprop='eligibleQuantity'])[3]/parent::td/following-sibling::td[1]/span[1]/text()"
                    ).extract_first()
                )
                price_comments = resp.xpath(
                    "//span[@class='red-hilite']/text()"
                ).extract_first()

                try:
                    self.driver.find_element(
                        By.XPATH, '//a[@data-original-title="Made in the USA"]'
                    )
                    made_in_usa = "yes"
                except Exception:
                    made_in_usa = "no"

                try:
                    self.driver.find_element(
                        By.XPATH,
                        '//a[@data-original-title="This is a hazardous material, shipping restrictions and surcharges may apply."]',
                    )
                    hazardous_materials = "yes"
                except Exception:
                    hazardous_materials = "no"

                try:
                    desc = self.driver.find_element(
                        By.XPATH, '//div[@id="collapseDesc"]'
                    ).text
                    print(desc)
                except Exception:
                    desc = " "

                try:
                    products_details_items = self.driver.find_elements(
                        By.XPATH, '//div[@id="collapseOne"]/div/table/tbody/tr'
                    )
                except Exception:
                    products_details_items = []

                typical_use = " "
                chemical_composition = " "
                brand = " "
                color = " "

                for info in products_details_items:
                    info_tr = info.get_attribute("innerHTML")
                    if "Typical Use:</td>" in info_tr:
                        try:
                            typical_use = (
                                info_tr.split("\n")[2]
                                .replace("<td>", "")
                                .replace("</td>", "")
                                .strip()
                            )
                        except Exception:
                            typical_use = " "
                    if "Chemical Composition:</td>" in info_tr:
                        try:
                            chemical_composition = (
                                info_tr.split("\n")[2]
                                .replace("<td>", "")
                                .replace("</td>", "")
                                .strip()
                            )
                        except Exception:
                            chemical_composition = " "
                    if "Brand:</td>" in info_tr:
                        try:
                            brand = (
                                info_tr.split("\n")[2]
                                .replace("<td>", "")
                                .replace("</td>", "")
                                .strip()
                            )
                        except Exception:
                            brand = " "
                    if "Color:</td>" in info_tr:
                        try:
                            color = (
                                info_tr.split("\n")[2]
                                .replace("<td>", "")
                                .replace("</td>", "")
                                .strip()
                            )
                        except Exception:
                            color = " "

                try:
                    tds_url = self.driver.find_element(
                        By.XPATH, '//a[@id="lnkTDSDoc"]'
                    ).get_attribute("href")
                    print(tds_url)
                    if part_num:
                        r = requests.get(tds_url, verify=False)
                        with open(os.path.join("pdf", datasheet_final), "wb") as f:
                            f.write(r.content)
                except Exception:
                    pass

                try:
                    sds_url = self.driver.find_element(
                        By.XPATH, '//a[@id="lnkSDSDoc"]'
                    ).get_attribute("href")
                    print(sds_url)
                    if part_num:
                        r_sds = requests.get(sds_url, verify=False)
                        with open(os.path.join("pdf", msds_final), "wb") as f:
                            f.write(r_sds.content)
                except Exception:
                    pass

                if part_num:
                    part_num = str(part_num).replace(" ", "-")

                if chemical_composition == "Yes":
                    chemical_composition = ""

                try:
                    df = pd.read_excel(OUT_NAME)
                except Exception as e:
                    df = pd.DataFrame(
                        {
                            "link": [],
                            "title": [],
                            "part_num": [],
                            "manufacturer": [],
                            "manufacturer_SKU": [],
                            "item_img": [],
                            "MSDS": [],
                            "DATASHEET": [],
                            "qty_1": [],
                            "price_1": [],
                            "price_each_1": [],
                            "qty_2": [],
                            "price_2": [],
                            "price_each_2": [],
                            "qty_3": [],
                            "price_3": [],
                            "price_each_3": [],
                            "price_comments": [],
                            "made_in_usa": [],
                            "hazardous_materials": [],
                            "desc": [],
                            "typical_use": [],
                            "chemical_composition": [],
                            "color": [],
                        }
                    )
                    print(e)

                item = {
                    "link": link,
                    "title": title,
                    "part_num": part_num,
                    "item_img": item_img_final,
                    "MSDS": msds_final,
                    "DATASHEET": datasheet_final,
                    "qty_1": qty_1,
                    "price_1": price_1,
                    "price_each_1": price_each_1,
                    "qty_2": qty_2,
                    "price_2": price_2,
                    "price_each_2": price_each_2,
                    "qty_3": qty_3,
                    "price_3": price_3,
                    "price_each_3": price_each_3,
                    "price_comments": price_comments,
                    "made_in_usa": made_in_usa,
                    "hazardous_materials": hazardous_materials,
                    "desc": desc,
                    "manufacturer": manufacturer,
                    "Brand": brand,
                    "manufacturer_SKU": manufacturer_sku,
                    "typical_use": typical_use,
                    "chemical_composition": chemical_composition,
                    "color": color,
                }
                df = pd.concat([df, pd.DataFrame(item, index=[0])], ignore_index=True)
                df.to_excel(OUT_NAME, index=False)

    def exit(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = EllsworthScraper()
    # scraper.target_url()
    scraper.scrape_products()
    scraper.exit()
