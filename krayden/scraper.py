import csv
import os
import time

import pandas as pd
import requests
import urllib3
from bs4 import BeautifulSoup
from scrapy.selector import Selector
from urllib3.exceptions import InsecureRequestWarning

urllib3.disable_warnings(InsecureRequestWarning)

headers = {
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
        "image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    ),
    "sec-ch-ua": '"Not.A/Brand";v="8", "Chromium";v="114", "Google Chrome";v="114"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}

# Example category entry points:
# https://krayden.com/buy/product-category.html
# https://krayden.com/buy/chemistries/
# https://krayden.com/buy/industry-attribute
# https://krayden.com/buy/manufacturer.html
# https://krayden.com/buy/equip-supply-types/
# https://krayden.com/buy/product-types/
# https://krayden.com/buy/attributes/
# https://krayden.com/buy/cure-types
OUT_NAME = "output.xlsx"


class KraydenScraper:
    """Scrapes specialty industrial adhesives, coatings, and datasheets from Krayden."""

    def target_url(self, link):
        html = requests.get(link, headers=headers, verify=False).content
        resp = Selector(text=html)
        self.next_page(resp)

    def link_scrap(self, resp):
        product_links = resp.xpath("//h2[@class='product-name']/a/@href").getall()
        for pro in product_links:
            pro = str(pro)
            print(pro)
            with open("Krayden_links.csv", "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([pro])

    def next_page(self, resp):
        self.link_scrap(resp)
        next_button = resp.xpath("//a[@class='next i-next']/@href").extract_first()
        if next_button:
            next_button = str(next_button).strip()
            print(f"\nNext Page Link: {next_button}\n")
            html = requests.get(next_button, headers=headers, verify=False).content
            next_page_resp = Selector(text=html)
            time.sleep(0.5)
            self.next_page(next_page_resp)

    def main_run(self):
        os.makedirs("img", exist_ok=True)
        os.makedirs("pdf", exist_ok=True)
        with open("Krayden_links.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                link = row[0]
                r = requests.get(link, headers=headers, verify=False)
                time.sleep(2)
                print(link)

                soup = BeautifulSoup(r.text, features="html.parser")

                try:
                    table = soup.find_all("table", id="product-attribute-specs-table")
                except Exception:
                    table = []

                try:
                    details = soup.find_all("div", class_="std")[1].get_text().strip()
                    print(details)
                except Exception:
                    details = " "

                try:
                    price = soup.find_all("span", class_="price")[0].get_text().replace(
                        "$", ""
                    )
                    print(price)
                except Exception:
                    price = " "

                try:
                    title = (
                        soup.find_all("div", class_="product-name")[0]
                        .find("h1")
                        .get_text()
                    )
                    print(title)
                except Exception:
                    title = " "

                try:
                    img = soup.find("p", class_="product-image").find("img").get("src")
                    print(img)
                except Exception:
                    img = " "

                try:
                    spec_rows = table[0].find_all("tr")
                except Exception:
                    spec_rows = []

                manufacturer = " "
                part_number = " "
                for tr in spec_rows:
                    label = tr.find("th").get_text()
                    if label == "Manufacturer":
                        try:
                            manufacturer = tr.find("td").get_text()
                        except Exception:
                            manufacturer = " "
                    if label == "Part Number":
                        try:
                            part_number = tr.find("td").get_text()
                        except Exception:
                            part_number = " "

                part_number = part_number.upper().replace(" ", "-")
                item_img_final = f"{part_number}.jpeg"
                datasheet_final = f"{part_number}-DATASHEET.pdf"

                try:
                    img_resp = requests.get(img, verify=False)
                    with open(os.path.join("img", item_img_final), "wb") as f:
                        f.write(img_resp.content)
                except Exception:
                    pass

                product_pricing_all = " "
                try:
                    product_pricing = soup.find(
                        "ul", class_="tier-prices product-pricing"
                    ).find_all("li")
                    for li in product_pricing:
                        product_pricing_all = " ".join(f"{li.text}".split())
                except Exception:
                    product_pricing_all = " "

                typical_use = " "
                cure_time = " "
                dielectric_strength = " "
                elongation = " "
                hardness = " "
                service_temperature = " "
                specific_gravity = " "
                tack_free_time = " "
                tensile_strength = " "
                viscosity = " "
                application = " "
                color = " "
                characteristics = " "
                cure_type = " "
                specifications = " "
                chemistry = " "
                packaging = " "
                product_category = " "
                brand = " "
                industry = " "
                manufacturer_sku = " "
                related_search_terms = " "

                for tr in spec_rows:
                    label = tr.find("th").get_text()
                    if label == "Part Number":
                        try:
                            part_number = tr.find("td").get_text()
                        except Exception:
                            part_number = " "
                    elif label == "Product Information":
                        for j in tr.find("td").find_all("div", recursive=False):
                            j_str = str(j)
                            if "Typical Use:</strong>" in j_str:
                                typical_use = j.text.replace("Typical Use:", "").strip()
                            if "Cure Time:</strong>" in j_str:
                                cure_time = j.text.replace("Cure Time:", "").strip()
                            if "Dielectric Strength:</strong>" in j_str:
                                dielectric_strength = j.text.replace(
                                    "Dielectric Strength:", ""
                                ).strip()
                            if "Elongation:</strong>" in j_str:
                                elongation = j.text.replace("Elongation:", "").strip()
                            if "Hardness:</strong>" in j_str:
                                hardness = j.text.replace("Hardness:", "").strip()
                            if "Service Temperature:</strong>" in j_str:
                                service_temperature = j.text.replace(
                                    "Service Temperature:", ""
                                ).strip()
                            if "Specific Gravity:</strong>" in j_str:
                                specific_gravity = j.text.replace(
                                    "Specific Gravity:", ""
                                ).strip()
                            if "Tack Free Time:</strong>" in j_str:
                                tack_free_time = j.text.replace(
                                    "Tack Free Time:", ""
                                ).strip()
                            if "Tensile Strength:</strong>" in j_str:
                                tensile_strength = j.text.replace(
                                    "Tensile Strength:", ""
                                ).strip()
                            if "Viscosity:</strong>" in j_str:
                                viscosity = j.text.replace("Viscosity:", "").strip()
                    elif label == "Technical Data Sheet":
                        try:
                            bad_pdf = tr.find("td").find("a").get("href").split("/")
                            my_pdf = f"https://krayden.com/{bad_pdf[-2]}/{bad_pdf[-1]}"
                            r_pdf = requests.get(my_pdf, headers=headers, verify=False)
                            soup_pdf = BeautifulSoup(
                                r_pdf.text, features="html.parser"
                            )
                            pdf = (
                                soup_pdf.find("div", id="content")
                                .find(string="View Fullscreen")
                                .find_previous()
                                .get("href")
                            )
                            pdf = pdf.split("&")[0].split("/")
                            pdf_url = f"https://krayden.com/{pdf[-2]}/{pdf[-1]}"
                            pdf_resp = requests.get(pdf_url, verify=False)
                            with open(os.path.join("pdf", datasheet_final), "wb") as f:
                                f.write(pdf_resp.content)
                        except Exception:
                            pass
                    elif label == "Application":
                        application = tr.find("td").get_text()
                    elif label == "Color":
                        color = tr.find("td").get_text()
                    elif label == "Characteristics":
                        characteristics = tr.find("td").get_text()
                    elif label == "Cure Type":
                        cure_type = tr.find("td").get_text()
                    elif label == "Specifications":
                        specifications = tr.find("td").get_text()
                    elif label == "Chemistry":
                        chemistry = tr.find("td").get_text()
                    elif label == "Packaging":
                        packaging = tr.find("td").get_text()
                    elif label == "Product Category":
                        product_category = tr.find("td").get_text()
                    elif label == "Brand":
                        brand = tr.find("td").get_text()
                    elif label == "Industry":
                        industry = tr.find("td").get_text()
                    elif label == "Manufacturer SKU":
                        manufacturer_sku = tr.find("td").get_text()
                    elif label == "Related Search Terms":
                        related_search_terms = tr.find("td").get_text()

                try:
                    df = pd.read_excel(OUT_NAME)
                except Exception as e:
                    df = pd.DataFrame(
                        {
                            "title": [],
                            "link": [],
                            "price": [],
                            "item_img_final": [],
                            "DATASHEET_final": [],
                            "manufacturer": [],
                            "part_number": [],
                            "product_pricing_all": [],
                            "typical_use": [],
                            "cure_time": [],
                            "dielectric_strength": [],
                            "elongation": [],
                            "hardness": [],
                            "service_temperature": [],
                            "specific_gravity": [],
                            "tack_free_time": [],
                            "tensile_strength": [],
                            "viscosity": [],
                            "application": [],
                            "color": [],
                            "characteristics": [],
                            "cure_type": [],
                            "specifications": [],
                            "chemistry": [],
                            "packaging": [],
                            "product_category": [],
                            "brand": [],
                            "industry": [],
                            "manufacturer_SKU": [],
                            "related_Search_Terms": [],
                            "details": [],
                        }
                    )
                    print(e)

                item = {
                    "title": title,
                    "link": link,
                    "price": price,
                    "item_img_final": item_img_final,
                    "DATASHEET_final": datasheet_final,
                    "manufacturer": manufacturer,
                    "part_number": part_number,
                    "product_pricing_all": product_pricing_all,
                    "typical_use": typical_use,
                    "cure_time": cure_time,
                    "dielectric_strength": dielectric_strength,
                    "elongation": elongation,
                    "hardness": hardness,
                    "service_temperature": service_temperature,
                    "specific_gravity": specific_gravity,
                    "tack_free_time": tack_free_time,
                    "tensile_strength": tensile_strength,
                    "viscosity": viscosity,
                    "application": application,
                    "color": color,
                    "characteristics": characteristics,
                    "cure_type": cure_type,
                    "specifications": specifications,
                    "chemistry": chemistry,
                    "packaging": packaging,
                    "product_category": product_category,
                    "brand": brand,
                    "industry": industry,
                    "manufacturer_SKU": manufacturer_sku,
                    "related_Search_Terms": related_search_terms,
                    "details": details,
                }
                df = pd.concat([df, pd.DataFrame(item, index=[0])], ignore_index=True)
                df.to_excel(OUT_NAME, index=False)


if __name__ == "__main__":
    scraper = KraydenScraper()
    links = [
        "https://krayden.com/buy/attributes/electrically-conductive/",
    ]
    for link in links:
        scraper.target_url(link)
    # scraper.main_run()
