import csv
import os
import re
import time

import chromedriver_binary  # noqa: F401
import pandas as pd
import requests
import urllib3
from scrapy.selector import Selector
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from urllib3.exceptions import InsecureRequestWarning

urllib3.disable_warnings(InsecureRequestWarning)

item_links = [
    # "https://www.tapecase.com/materials-and-products/adhesive",
    # "https://www.tapecase.com/materials-and-products/dispenser",
    # "https://www.tapecase.com/materials-and-products/electronics-tape",
    # "https://www.tapecase.com/materials-and-products/general-and-paint-masking-tape",
    # "https://www.tapecase.com/materials-and-products/label-protection",
    # "https://www.tapecase.com/materials-and-products/polyethylene-film-tape",
    # "https://www.tapecase.com/materials-and-products/reclosable-fastener",
    # "https://www.tapecase.com/materials-and-products/silicone-maskant",
    # "https://www.tapecase.com/materials-and-products/uhmw-tape",
    # "https://www.tapecase.com/materials-and-products/adhesive-transfer-tape",
    # "https://www.tapecase.com/materials-and-products/double-coated-tape",
    # "https://www.tapecase.com/materials-and-products/electroplating/anodizing/plating-masking-tape",
    # "https://www.tapecase.com/materials-and-products/gripping-tape",
    # "https://www.tapecase.com/materials-and-products/medical-tape",
    # "https://www.tapecase.com/materials-and-products/polyimide-tape",
    # "https://www.tapecase.com/materials-and-products/safety",
    # "https://www.tapecase.com/materials-and-products/specialty",
    # "https://www.tapecase.com/materials-and-products/vhb-tape",
    # "https://www.tapecase.com/materials-and-products/bumpon",
    # "https://www.tapecase.com/materials-and-products/duct-and-cloth-tape",
    # "https://www.tapecase.com/materials-and-products/foam-tape",
    # "https://www.tapecase.com/materials-and-products/hot-melt",
    # "https://www.tapecase.com/materials-and-products/packaging-tape",
    "https://www.tapecase.com/materials-and-products/packaging-tape/water-activated-tape",
    "https://www.tapecase.com/materials-and-products/packaging-tape/upvc-tape",
    "https://www.tapecase.com/materials-and-products/polyurethane-foam",
    "https://www.tapecase.com/materials-and-products/shock-absorbing-foam",
    "https://www.tapecase.com/materials-and-products/strapping-tape",
    "https://www.tapecase.com/materials-and-products/vibration-damping-elastomers",
    "https://www.tapecase.com/materials-and-products/carry-handles",
    "https://www.tapecase.com/materials-and-products/electrical-and-insulating-tape",
    "https://www.tapecase.com/materials-and-products/foil-tape",
    "https://www.tapecase.com/materials-and-products/label",
    "https://www.tapecase.com/materials-and-products/polyester-tape",
    "https://www.tapecase.com/materials-and-products/ptfe-tape",
    "https://www.tapecase.com/materials-and-products/silicone-gasket-tape",
    "https://www.tapecase.com/materials-and-products/surface-protection",
]
OUT_NAME = "output.xlsx"


class TapecaseScraper:
    """Scrapes industrial tapes, specs, compliance tables, and datasheets from TapeCase."""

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
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-infobars")
        options.add_argument("--ignore-certificate-errors")
        self.driver = webdriver.Chrome(options=options)

    def normalize_price(self, price):
        price = re.sub(r"(?<=[a-z])\r?\n", " ", str(price))
        for token in ["(", ")", "each", "$", ",", "Original Price", "/"]:
            price = price.replace(token, "")
        return price.strip()

    def target_url(self):
        self.start()
        for li in item_links:
            self.driver.get(li)
            time.sleep(5)
            print("Main_links:", li)
            self.check_link_type()

    def check_link_type(self):
        html = self.driver.page_source
        resp = Selector(text=html)
        product_link = resp.xpath("//a[contains(@href,'/products/')]").extract_first()
        if product_link:
            self.max_page_limit()
        else:
            self.category_scrap()

    def category_scrap(self):
        html = self.driver.page_source
        resp = Selector(text=html)
        product_links = resp.xpath(
            "//a[@class='roc-category-page-results__item']/@href"
        ).getall()
        for li in product_links:
            full_url = "https://www.tapecase.com" + str(li)
            self.driver.get(full_url)
            time.sleep(3)
            self.max_page_limit()

    def max_page_limit(self):
        html = self.driver.page_source
        resp = Selector(text=html)
        total_pages = resp.xpath(
            "//span[@class='hawk-pagination__total-text']/text()[last()]"
        ).extract_first()
        total_pages = (
            str(total_pages)
            .replace('"', "")
            .replace("of", "")
            .replace("'", "")
            .strip()
        )
        total_pages = int(total_pages)
        for _ in range(total_pages):
            self.link_scrap()
            try:
                self.driver.find_elements(
                    By.XPATH,
                    "//a[@class='hawk-pagination__item hawk-pagination__item--right']",
                )[0].click()
                time.sleep(3)
            except Exception:
                pass

    def link_scrap(self):
        html = self.driver.page_source
        resp = Selector(text=html)
        product_links = resp.xpath(
            "//a[@class='hawk-results__item-name-link']/@href"
        ).getall()
        for pro in product_links:
            pro = "https://www.tapecase.com" + str(pro)
            with open("tapecase_links.csv", "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([pro])

    def _extract_attr_table(self, xpath, field_map):
        result = {key: " " for key in field_map.values()}
        try:
            rows = self.driver.find_elements(By.XPATH, xpath)
        except Exception:
            rows = []
        for tr in rows:
            inner = tr.get_attribute("innerHTML")
            for label, key in field_map.items():
                if f"{label}</td>" in inner:
                    try:
                        result[key] = (
                            inner.split("\n")[2]
                            .replace("<td>", "")
                            .replace("</td>", "")
                            .split('">')[-1]
                        )
                    except Exception:
                        result[key] = " "
        return result

    def main_scrap(self, link):
        self.driver.get(link)
        time.sleep(4)
        html = self.driver.page_source
        resp = Selector(text=html)

        title = resp.xpath(
            'normalize-space(//p[@class="roc-pdp-main-info__product-name roc-pdp-main-info__product-name--desktop"]/text())'
        ).extract_first()

        img_main = resp.xpath(
            '//img[@class="roc-pdp-main-image__image roc-lazy-image--loaded"]/@src'
        ).extract_first()
        if "https://www.tapecase.com" not in str(img_main):
            img_main = "https://www.tapecase.com" + str(img_main)

        main_info = resp.xpath('//ul[@class="roc-pdp-main-info__list"]/li/text()').getall()
        main_info_list = [
            str(li).strip()
            for li in main_info
            if "Additional Product Information" not in str(li)
            and "Login to See Contract Pricing" not in str(li)
            and str(li).strip() != ""
        ]
        main_info_str = str(main_info_list) if main_info_list else " "
        print("main_info_list:", main_info_str)

        desc_attrs = self._extract_attr_table(
            '//div[@data-testid="product-page-tab-attribute-list-description-and-features-div"]/div[1]/div[1]/table/tbody/tr',
            {
                "Product Description": "product_description",
                "Applications": "applications",
                "Feature 1": "feature_1",
                "Feature 2": "feature_2",
                "Feature 3": "feature_3",
                "Feature 4": "feature_4",
                "Feature 5": "feature_5",
                "Feature 6": "feature_6",
                "Feature 7": "feature_7",
                "Feature 8": "feature_8",
                "Feature 9": "feature_9",
                "Feature 10": "feature_10",
            },
        )

        spec_attrs = self._extract_attr_table(
            '//div[@data-testid="product-page-tab-attribute-list-specifications-div"]/div[1]/div[1]/table/tbody/tr',
            {
                "Color": "color",
                "Total Thickness": "total_thickness",
                "Material/Backing": "material_backing",
                "Adhesive Type": "adhesive_type",
                "Tensile Strength": "tensile_strength",
                "Adhesive Strength": "adhesive_strength",
                "Temperature Performance": "temperature_performance",
                "Indoor/Outdoor": "indoor_outdoor",
                "Elongation": "elongation",
                "Clean Removal": "clean_removal",
                "UNSPSC": "UNSPSC",
                "Country of Origin": "country_of_origin",
                "Origin Criterion": "origin_criterion",
                "Certification Indicator": "certification_indicator",
                "Qualification Method": "qualification_method",
                "Cage Code": "cage_code",
                "ECCN Number": "ECCN_number",
            },
        )

        compliance_attrs = self._extract_attr_table(
            '//div[@data-testid="product-page-tab-attribute-list-compliance-div"]/div[1]/div[1]/table/tbody/tr',
            {
                "Storage Condition": "storage_condition",
                "RoHS Status": "roHS_status",
                "REACH Status": "REACH_status",
                "CMRT": "CMRT",
            },
        )

        table_check = resp.xpath(
            '//table[@class="roc-product-detail-table__table"]/tbody/tr'
        )
        if table_check:
            for details_table in table_check:
                size = details_table.xpath(
                    './/span[contains(text(),"Size: ")]/following-sibling::span/text()'
                ).extract_first()
                sku = details_table.xpath(
                    './/span[contains(text(),"SKU: ")]/following-sibling::a/span/text()'
                ).extract_first()
                upc = details_table.xpath(
                    './/span[contains(text(),"UPC: ")]/following-sibling::span/text()'
                ).extract_first()
                details_table_type = details_table.xpath(
                    './/td[@data-head="Type"]/text()'
                ).extract_first()
                details_table_width = details_table.xpath(
                    './/td[@data-head="Width"]//span[1]/text()'
                ).extract_first()
                details_table_length = details_table.xpath(
                    './/td[@data-head="Length"]//span[1]/text()'
                ).extract_first()
                details_table_color = details_table.xpath(
                    './/td[@data-head="Color"]/text()'
                ).extract_first()
                price = details_table.xpath(
                    './/td[@data-head="Pricing"]//span[@data-testid="pdp-main-price"]/text()'
                ).extract_first()
                details_table_qty = details_table.xpath(
                    './/div[contains(text(),"MOQ: ")]/text()[last()]'
                ).extract_first()

                part_num = str(sku).lower().replace("sku: ", "")
                for ch in [" ", "=", "/", ".", '"', "'", "(", ")"]:
                    part_num = part_num.replace(ch, "-")
                part_num = re.sub("--+", "", part_num)
                part_num = re.sub("-$", "", part_num).strip()

                item_img_final = f"{part_num}.jpeg"
                msds_final = f"{part_num}-msds.pdf"
                datasheet = f"{part_num}-datasheet.pdf"
                try:
                    price = self.normalize_price(price)
                except Exception:
                    price = ""

                clean_title = str(title)
                for ch in ["/", ".", "(", ")"]:
                    clean_title = clean_title.replace(ch, "-")
                clean_title = re.sub("--+", "", clean_title)
                clean_title = re.sub("-$", "", clean_title).strip()

                print(f"size: {size} | sku: {sku} | upc: {upc}")

                data_sheet_link = " "
                try:
                    data_sheet = self.driver.find_elements(
                        By.XPATH,
                        '//div[@data-testid="product-page-tab-resources-resources-div"]/div[1]/div[1]/table/tbody/tr',
                    )
                    for tr in data_sheet:
                        if "Data Sheet" in tr.get_attribute("innerHTML"):
                            data_sheet_link = tr.find_element(
                                By.XPATH, "td/a"
                            ).get_attribute("href")
                except Exception:
                    data_sheet_link = " "

                try:
                    r_ds = requests.get(data_sheet_link, verify=False)
                    with open(os.path.join("pdf", datasheet), "wb") as f:
                        f.write(r_ds.content)
                except Exception:
                    pass

                try:
                    r_img = requests.get(img_main, verify=False)
                    with open(os.path.join("img", item_img_final), "wb") as f:
                        f.write(r_img.content)
                except Exception:
                    pass

                try:
                    df = pd.read_excel(OUT_NAME)
                except Exception as e:
                    df = pd.DataFrame(
                        columns=[
                            "link",
                            "title",
                            "part_num",
                            "main_info_list",
                            "sizes",
                            "item_img",
                            "MSDS",
                            "datasheet",
                            "sku",
                            "upc",
                            "type_desc",
                            "width_desc",
                            "length_desc",
                            "color_desc",
                            "pricing_desc",
                            "qty_desc",
                            *desc_attrs.keys(),
                            *spec_attrs.keys(),
                            *compliance_attrs.keys(),
                        ]
                    )
                    print(e)

                item = {
                    "link": link,
                    "title": clean_title,
                    "part_num": part_num,
                    "main_info_list": main_info_str,
                    "sizes": size,
                    "item_img": item_img_final,
                    "MSDS": msds_final,
                    "datasheet": datasheet,
                    "sku": sku,
                    "upc": upc,
                    "type_desc": details_table_type,
                    "width_desc": details_table_width,
                    "length_desc": details_table_length,
                    "color_desc": details_table_color,
                    "pricing_desc": price,
                    "qty_desc": details_table_qty,
                    **desc_attrs,
                    **spec_attrs,
                    **compliance_attrs,
                }
                df = pd.concat([df, pd.DataFrame([item])], ignore_index=True)
                df.to_excel(OUT_NAME, index=False, engine="xlsxwriter")

    def run_main(self):
        os.makedirs("img", exist_ok=True)
        os.makedirs("pdf", exist_ok=True)
        self.start()
        with open("tapecase_links.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                link = row[0]
                print("Currently Scraping:", link)
                self.main_scrap(link)

    def exit(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = TapecaseScraper()
    # scraper.target_url()
    scraper.run_main()
    scraper.exit()
