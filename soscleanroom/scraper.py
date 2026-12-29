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
from urllib3.exceptions import InsecureRequestWarning

urllib3.disable_warnings(InsecureRequestWarning)

item_links = [
    "https://www.soscleanroom.com/categories/wipers/",
    "https://www.soscleanroom.com/categories/swabs/",
    "https://www.soscleanroom.com/categories/solutions/",
    "https://www.soscleanroom.com/categories/gloves-apparel/",
    "https://www.soscleanroom.com/categories/mats/",
    "https://www.soscleanroom.com/categories/mops/",
    "https://www.soscleanroom.com/categories/facilities/lighting/",
    "https://www.soscleanroom.com/categories/facilities/",
    "https://www.soscleanroom.com/categories/microscopes/",
]
OUT_NAME = "output.xlsx"


class SoscleanroomScraper:
    """Scrapes cleanroom supplies, pack variants, images, and datasheets from SOS Cleanroom."""

    count = 0

    headers = {
        "authority": "www.soscleanroom.com",
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9",
        "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
        "origin": "https://www.soscleanroom.com",
        "sec-ch-ua": '"Google Chrome";v="119", "Chromium";v="119", "Not?A_Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "stencil-config": "{}",
        "stencil-options": '{"render_with":"products/bulk-discount-rates"}',
        "user-agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        ),
        "x-requested-with": "XMLHttpRequest",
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

    def target_url(self):
        self.start()
        for li in item_links:
            self.driver.get(li)
            time.sleep(5)
            print("Main_links:", li)
            self.next_page()

    def next_page(self):
        self.link_scrap()
        html = self.driver.page_source
        resp = Selector(text=html)
        next_button = resp.xpath(
            '//a[@class="pagination-link" and @aria-label="Next"]/@href'
        ).extract_first()
        if next_button:
            self.driver.get(next_button.strip())
            time.sleep(5)
            self.next_page()

    def link_scrap(self):
        html = self.driver.page_source
        resp = Selector(text=html)
        product_links = resp.xpath(
            '//li[@class="product"]//a[@class="button button--primary"]/@href'
        ).getall()
        for pro in product_links:
            pro = str(pro)
            print(pro)
            with open("Soscleanroom_links.csv", "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([pro])

    def run_main(self):
        os.makedirs("img", exist_ok=True)
        os.makedirs("pdf", exist_ok=True)
        self.start()
        with open("Soscleanroom_links.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                link = row[0]
                self.driver.get(link)
                time.sleep(3.5)
                print("Currently Scraping:", link)

                # Sync session cookies and XSRF token dynamically from active browser session
                xsrf_token = None
                for cookie in self.driver.get_cookies():
                    self.session.cookies.set(cookie["name"], cookie["value"])
                    if cookie["name"] == "XSRF-TOKEN":
                        xsrf_token = cookie["value"]

                html = self.driver.page_source
                resp = Selector(text=html)
                sku = None
                price = None
                variants = resp.xpath(
                    '//div[@class="mbc-packet-options"]//div[@class="form-field"]'
                    '/label[@class="form-label form-label--alternate form-label--inlineSmall"]'
                    "/following-sibling::input"
                )
                if variants:
                    product_id = resp.xpath(
                        '//input[@name="product_id"]/@value'
                    ).extract_first()
                    print("product_id:", product_id)
                    attr_url = (
                        f"https://www.soscleanroom.com/remote/v1/product-attributes/{product_id}"
                    )
                    req_headers = dict(self.headers)
                    req_headers["referer"] = link
                    if xsrf_token:
                        req_headers["x-xsrf-token"] = xsrf_token

                    for variant in variants:
                        value = variant.xpath("normalize-space(.//@value)").extract_first()
                        name = variant.xpath("normalize-space(.//@name)").extract_first()
                        name = name.replace("[", "%5B").replace("]", "%5D")
                        print(f"{name}={value}")
                        data = (
                            f"action=add&{name}={value}&mbc-delivery-option=onetime"
                            f"&product_id={product_id}&qty%5B%5D=1"
                        )
                        response = self.session.post(
                            url=attr_url, headers=req_headers, data=data
                        ).json()
                        print("response:", response)

                        sku = response["data"]["sku"]
                        price = response["data"]["price"]["without_tax"]["value"]
                        self.scrape(resp, link, sku, price)
                else:
                    self.scrape(resp, link, sku, price)

    def scrape(self, resp, link, sku, price):
        title = resp.xpath(
            'normalize-space(//h1[@class="productView-title"]/text())'
        ).extract_first()
        brand = resp.xpath(
            'normalize-space(//h2[@itemprop="brand"]//text()[last()])'
        ).extract_first()
        img_src = resp.xpath(
            'normalize-space(//img[@class="productView-image--default lazyautosizes lazyloaded"]/@src)'
        ).extract_first()
        if not price:
            price = resp.xpath(
                'normalize-space(//meta[@itemprop="price"]/@content)'
            ).extract_first()
        desc = resp.xpath('//div[@class="desc-body"]/text()').getall()
        if desc:
            desc = "\n".join(desc)
        if not sku:
            sku = resp.xpath(
                'normalize-space(//meta[@itemprop="mpn"]/@content)'
            ).extract_first()
        if not sku:
            sku = resp.xpath(
                'normalize-space(//dt[contains(text(),"SKU:")]/following-sibling::dd[1]/text())'
            ).extract_first()
        availability = resp.xpath(
            'normalize-space(//dt[contains(text(),"Availability:")]/following-sibling::dd[1]/text())'
        ).extract_first()
        upc = resp.xpath(
            'normalize-space(//meta[@itemprop="gtin"]/@content)'
        ).extract_first()
        item_type = resp.xpath(
            'normalize-space(//dt[contains(text(),"Type:")]/following-sibling::dd[1]/text())'
        ).extract_first()
        available_quantity = resp.xpath(
            'normalize-space(//strong[contains(text(),"Available Quantity Option:")]/parent::div/text())'
        ).extract_first()
        case_unit = resp.xpath(
            'normalize-space(//strong[contains(text(),"Case Unit")]/parent::div/text()[last()])'
        ).extract_first()
        datasheet_link = resp.xpath(
            'normalize-space(//div[contains(text(),"Datasheet:")]/a/@href)'
        ).extract_first()
        if not datasheet_link:
            datasheet_link = resp.xpath(
                'normalize-space(//a[contains(@href,"datasheet")]/@href)'
            ).extract_first()
        msds_link = resp.xpath(
            'normalize-space(//a[contains(@href,"msds")]/@href)'
        ).extract_first()

        part_num = f"{brand}-{sku}".lower()
        for ch in [" ", "/", ".", "(", ")"]:
            part_num = part_num.replace(ch, "-")
        part_num = re.sub("--+", "", part_num)
        part_num = re.sub("-$", "", part_num).strip()

        img_name = f"{part_num}.jpeg"
        datasheet_name = f"{part_num}-datasheet.pdf"
        msds_name = f"{part_num}-msds.pdf"

        if img_src:
            try:
                r = requests.get(img_src, verify=False)
                with open(os.path.join("img", img_name), "wb") as f:
                    f.write(r.content)
            except Exception:
                print("Couldn't download img file:", img_src)

        if datasheet_link:
            try:
                r = requests.get(datasheet_link, verify=False)
                with open(os.path.join("pdf", datasheet_name), "wb") as f:
                    f.write(r.content)
            except Exception:
                print("Couldn't download datasheet file:", datasheet_link)

        if msds_link:
            try:
                r = requests.get(msds_link, verify=False)
                with open(os.path.join("pdf", msds_name), "wb") as f:
                    f.write(r.content)
            except Exception:
                print("Couldn't download msds file:", msds_link)

        try:
            df = pd.read_excel(OUT_NAME)
        except Exception as e:
            df = pd.DataFrame(
                {
                    "Link": [],
                    "Title": [],
                    "Part Num": [],
                    "Manufacturer": [],
                    "Item img": [],
                    "MSDS": [],
                    "Datasheet": [],
                    "SKU": [],
                    "Price": [],
                    "Desc": [],
                    "Availability": [],
                    "UPC": [],
                    "Type": [],
                    "Available Quantity": [],
                    "Case Unit": [],
                }
            )
            print(e)

        item = {
            "Link": link,
            "Title": title,
            "Part Num": part_num,
            "Manufacturer": brand,
            "Item img": img_name,
            "MSDS": msds_name,
            "Datasheet": datasheet_name,
            "SKU": sku,
            "Price": price,
            "Desc": desc,
            "Availability": availability,
            "UPC": upc,
            "Type": item_type,
            "Available Quantity": available_quantity,
            "Case Unit": case_unit,
        }
        for key, value in item.items():
            print(f"{key}: {value}")
        print(f"\nNumber of records saved in excel: {self.count}\n")
        self.count += 1

        df = pd.concat([df, pd.DataFrame(item, index=[0])], ignore_index=True)
        df.to_excel(OUT_NAME, index=False)

    def exit(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = SoscleanroomScraper()
    # scraper.target_url()
    scraper.run_main()
    # scraper.exit()
