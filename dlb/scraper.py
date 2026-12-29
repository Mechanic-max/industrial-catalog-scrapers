import csv
import os
import re
import time

import pandas as pd
import requests
from scrapy.selector import Selector
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

OUT_NAME = "output.xlsx"


class DlbScraper:
    """Scrapes product catalog data, variants, images, and datasheets from DLB (dlb.hu)."""

    count = 0

    headers = {
        "authority": "www.dlb.hu",
        "accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
            "image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7"
        ),
        "accept-language": "en-US,en;q=0.9",
        "cache-control": "max-age=0",
        "referer": "https://www.dlb.hu/catalog",
        "sec-ch-ua": '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        ),
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def target_url(self, url):
        print("Main_links:", url)
        response = self.session.get(url=url).content
        resp = Selector(text=response)
        all_category_links = resp.xpath(
            '//i[@class="fa fa-folder"]/following-sibling::a/@href'
        ).getall()
        for link in all_category_links:
            full_link = "https://www.dlb.hu" + str(link)
            self.sub_categories(full_link)

        all_simple_category_links = resp.xpath(
            '//i[@class="fa fa-list-ul"]/following-sibling::a/@href'
        ).getall()
        for li in all_simple_category_links:
            full_link = "https://www.dlb.hu" + str(li)
            self.link_scrap(full_link)

    def sub_categories(self, url):
        response = self.session.get(url=url).content
        resp = Selector(text=response)
        all_simple_category_links = resp.xpath(
            '//div[@class="card"]/div[@class="content"]/a/@href'
        ).getall()
        for li in all_simple_category_links:
            full_link = "https://www.dlb.hu" + str(li)
            self.link_scrap(full_link)

    def link_scrap(self, url):
        response = self.session.get(url=url).content
        resp = Selector(text=response)
        product_links = resp.xpath("//h4/a/@href").getall()
        for pro in product_links:
            pro = "https://www.dlb.hu" + str(pro)
            print("Saving Link:", pro)
            with open("DLB_links.csv", "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([pro])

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

    def run_main(self):
        os.makedirs("img", exist_ok=True)
        os.makedirs("img_without_sku", exist_ok=True)
        os.makedirs("pdf", exist_ok=True)
        self.start()
        with open("DLB_links.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                link = row[0]
                print("Currently Scraping:", link)
                self.driver.get(link)
                time.sleep(5)
                html = self.driver.page_source
                resp = Selector(text=html)
                self.scrape(resp, link)

    def _normalize_part_num(self, raw_value):
        part_num = str(raw_value).lower()
        for ch in [" ", "/", ".", "(", ")", ":", "*"]:
            part_num = part_num.replace(ch, "-")
        part_num = re.sub("--+", "", part_num)
        return re.sub("-$", "", part_num).strip()

    def scrape(self, resp, link):
        title = resp.xpath("normalize-space(//h3/text())").extract_first()
        img_src = resp.xpath('//img[@class="img-responsive"]/@src').extract_first()
        try:
            if img_src and "https://www.dlb.hu" not in img_src:
                img_src = "https://www.dlb.hu" + str(img_src)
        except Exception:
            img_src = None

        brand = "dlb"
        desc = resp.xpath(
            'normalize-space(//meta[@name="description"]/@content)'
        ).extract_first()
        order_no_check = resp.xpath("//th[contains(text(),'Order code')]").extract_first()
        column_name_1 = resp.xpath(
            'normalize-space(//th[contains(text(),"Order code")]/following-sibling::th[1]/text())'
        ).extract_first()
        column_name_2 = resp.xpath(
            'normalize-space(//th[contains(text(),"Order code")]/following-sibling::th[2]/text())'
        ).extract_first()
        column_name_3 = resp.xpath(
            'normalize-space(//th[contains(text(),"Order code")]/following-sibling::th[3]/text())'
        ).extract_first()

        if order_no_check:
            total_variants = resp.xpath(
                "//th[contains(text(),'Order code')]/parent::tr/parent::thead/following-sibling::tbody/tr"
            )
            for variants in total_variants:
                sku = variants.xpath("normalize-space(.//td[1]//text())").extract_first()
                column_value_1 = variants.xpath(
                    "normalize-space(.//td[2]//text())"
                ).extract_first()
                column_value_2 = variants.xpath(
                    "normalize-space(.//td[3]//text())"
                ).extract_first()
                column_value_3 = variants.xpath(
                    "normalize-space(.//td[4]//text())"
                ).extract_first()
                part_num = self._normalize_part_num(f"{brand}-{sku}")
                img_name = f"{part_num}.jpeg"
                datasheet_name = None
                if img_src:
                    r = requests.get(img_src, verify=False)
                    with open(os.path.join("img", img_name), "wb") as f:
                        f.write(r.content)
                self.save(
                    link,
                    title,
                    part_num,
                    brand,
                    sku,
                    desc,
                    img_name,
                    column_name_1,
                    column_value_1,
                    column_name_2,
                    column_value_2,
                    column_name_3,
                    column_value_3,
                    datasheet_name,
                )
        else:
            sku = None
            part_num = self._normalize_part_num(f"{brand}-{title}")
            img_name = f"{part_num}.jpeg"
            if img_src:
                r = requests.get(img_src, verify=False)
                with open(os.path.join("img_without_sku", img_name), "wb") as f:
                    f.write(r.content)

            datasheet_link = resp.xpath(
                '//a[contains(text(),"Download Datasheet")]/@href'
            ).extract_first()
            if datasheet_link:
                datasheet_link = "https://www.dlb.hu" + str(datasheet_link)
                datasheet_name = f"{part_num}-datasheet.pdf"
                print(f"\ndatasheet_link: {datasheet_link}\ndatasheet_name: {datasheet_name}\n")
                response = requests.get(datasheet_link)
                with open(os.path.join("pdf", datasheet_name), "wb") as f:
                    f.write(response.content)
            else:
                datasheet_name = None

            self.save(
                link,
                title,
                part_num,
                brand,
                sku,
                desc,
                img_name,
                None,
                None,
                None,
                None,
                None,
                None,
                datasheet_name,
            )

    def save(
        self,
        link,
        title,
        part_num,
        brand,
        sku,
        desc,
        img_name,
        column_name_1,
        column_value_1,
        column_name_2,
        column_value_2,
        column_name_3,
        column_value_3,
        datasheet_name,
    ):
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
                    "Desc": [],
                    "Item img": [],
                    "Column Name 1": [],
                    "Column Value 1": [],
                    "Column Name 2": [],
                    "Column Value 2": [],
                    "Column Name 3": [],
                    "Column Value 3": [],
                    "Datasheet": [],
                }
            )
            print(e)

        item = {
            "Link": link,
            "Title": title,
            "Part Num": part_num,
            "Manufacturer": brand,
            "SKU": sku,
            "Desc": desc,
            "Item img": img_name,
            "Column Name 1": column_name_1,
            "Column Value 1": column_value_1,
            "Column Name 2": column_name_2,
            "Column Value 2": column_value_2,
            "Column Name 3": column_name_3,
            "Column Value 3": column_value_3,
            "Datasheet": datasheet_name,
        }
        for key, value in item.items():
            print(f"{key}: {value}")
        print(f"\nNumber of records saved in excel: {self.count}\n")
        self.count += 1

        df = pd.concat([df, pd.DataFrame([item])], ignore_index=True)
        df.to_excel(OUT_NAME, index=False)


if __name__ == "__main__":
    scraper = DlbScraper()
    catalog_url = "https://www.dlb.hu/catalog"
    # scraper.target_url(catalog_url)
    scraper.run_main()
