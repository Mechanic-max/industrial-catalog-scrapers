import csv
import re
import time

import pandas as pd
import urllib3
from scrapy.selector import Selector
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from urllib3.exceptions import InsecureRequestWarning

urllib3.disable_warnings(InsecureRequestWarning)

item_links = [
    "https://www.etilux.com/en-us/labeling-marking/",
    "https://www.etilux.com/en-us/adhesives-packing/",
    "https://www.etilux.com/en-us/traceability-solutions/",
    "https://www.etilux.com/en-us/audiovisual-solutions/",
]
OUT_NAME = "output.xlsx"


class EtiluxScraper:
    """Scrapes labeling, adhesive, and industrial identification products from Etilux."""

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

    def target_url(self):
        self.start()
        for li in item_links:
            self.driver.get(li)
            time.sleep(5)
            print("Main_links:", li)
            self.next_page()

    def normalize_price(self, price):
        price = str(price)
        for token in ["(", ")", "each"]:
            price = price.replace(token, "")
        return price.strip()

    def next_page(self):
        self.link_scrap()
        html = self.driver.page_source
        resp = Selector(text=html)
        next_button = resp.xpath(
            "//a[@class='btn btn-paging btn-page-next']/@href"
        ).extract_first()
        if next_button:
            next_url = "https://www.etilux.com" + str(next_button).strip()
            self.driver.get(next_url)
            time.sleep(5)
            self.next_page()

    def link_scrap(self):
        html = self.driver.page_source
        resp = Selector(text=html)
        product_links = resp.xpath("//a[@class='product-title']/@href").getall()
        for pro in product_links:
            pro = "https://www.etilux.com" + str(pro)
            print(pro)
            with open("etilux_links.csv", "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([pro])

    def run_main(self):
        self.start()
        with open("etilux_links.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                link = row[0]
                self.driver.get(link)
                time.sleep(2)
                print(link)

                try:
                    title = self.driver.find_element(
                        By.XPATH, '//h1[@class="font-product-title"]'
                    ).text
                    print(title)
                except Exception:
                    title = " "

                try:
                    img_src = self.driver.find_element(
                        By.XPATH,
                        '//div[contains(@class,"carousel-image-m-item")]/img[1]',
                    ).get_attribute("src")
                    print(img_src)
                except Exception:
                    img_src = " "

                try:
                    price = (
                        self.driver.find_element(By.XPATH, '//span[@class="prices"]')
                        .find_element(By.XPATH, 'span[@class="lbl-price"]')
                        .text
                    )
                    print(price)
                except Exception:
                    price = " "

                try:
                    discount = (
                        self.driver.find_element(By.XPATH, '//span[@class="prices"]')
                        .find_element(By.XPATH, 'span[@class="list-prices"]')
                        .find_element(
                            By.XPATH,
                            'span[@class="list-price-discount discount-percentage"]',
                        )
                        .text
                    )
                    print(discount)
                except Exception:
                    discount = ""

                try:
                    desc = self.driver.find_element(
                        By.XPATH, '//div[@class="description"]'
                    ).text
                    print(desc)
                except Exception:
                    desc = " "

                try:
                    add_info = self.driver.find_elements(
                        By.XPATH,
                        '//table[@class="gvi gvi-name-value font-name-value"]/tbody/tr',
                    )
                except Exception:
                    add_info = []

                product_reference = " "
                brand_manufacturer = " "
                type_of_adhesive = " "
                colour = " "

                for info in add_info:
                    html_info = info.get_attribute("innerHTML")
                    if "Product Reference</td>" in html_info:
                        try:
                            product_reference = (
                                html_info.strip()
                                .split("\n")[-1]
                                .strip()
                                .replace('<td class="value">', "")
                                .replace("</td>", "")
                            )
                        except Exception:
                            product_reference = " "
                    if "Brand Manufacturer</td>" in html_info:
                        try:
                            brand_manufacturer = (
                                html_info.strip()
                                .split("\n")[-1]
                                .strip()
                                .replace('<td class="value">', "")
                                .replace("</td>", "")
                            )
                        except Exception:
                            brand_manufacturer = " "
                    if "Type of adhesive</td>" in html_info:
                        try:
                            type_of_adhesive = (
                                html_info.strip()
                                .split("\n")[-1]
                                .strip()
                                .replace('<td class="value">', "")
                                .replace("</td>", "")
                            )
                        except Exception:
                            type_of_adhesive = " "
                    if "Colour</td>" in html_info:
                        try:
                            colour = (
                                html_info.strip()
                                .split("\n")[-1]
                                .strip()
                                .replace('<td class="value">', "")
                                .replace("</td>", "")
                            )
                        except Exception:
                            colour = " "

                title = str(title)
                for ch in ["/", ".", "(", ")"]:
                    title = title.replace(ch, "-")
                title = re.sub("--+", "", title)
                title = re.sub("-$", "", title).strip()

                part_num = f"{brand_manufacturer}-{product_reference}".lower()
                for ch in [" ", "/", ".", "(", ")"]:
                    part_num = part_num.replace(ch, "-")
                part_num = re.sub("--+", "", part_num)
                part_num = re.sub("-$", "", part_num).strip()

                item_img_final = f"{part_num}.jpeg"
                price = self.normalize_price(price)

                try:
                    df = pd.read_excel(OUT_NAME)
                except Exception as e:
                    df = pd.DataFrame(
                        {
                            "link": [],
                            "title": [],
                            "part_num": [],
                            "manufacturer": [],
                            "item_img": [],
                            "MSDS": [],
                            "datasheet": [],
                            "product_reference": [],
                            "price": [],
                            "discont": [],
                            "desc": [],
                            "type_of_adhesive": [],
                            "color": [],
                        }
                    )
                    print(e)

                item = {
                    "link": link,
                    "title": title,
                    "part_num": part_num,
                    "manufacturer": brand_manufacturer,
                    "item_img": item_img_final,
                    "product_reference": product_reference,
                    "price": price,
                    "discont": discount,
                    "desc": desc,
                    "type_of_adhesive": type_of_adhesive,
                    "color": colour,
                }
                df = pd.concat([df, pd.DataFrame(item, index=[0])], ignore_index=True)
                df.to_excel(OUT_NAME, index=False)

    def exit(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = EtiluxScraper()
    # scraper.target_url()
    scraper.run_main()
    scraper.exit()
