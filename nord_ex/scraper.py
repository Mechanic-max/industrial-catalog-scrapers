import csv
import os

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# Example category entry points:
# https://www.nord-ex.com/Catalog/Cleanrooms/
# https://www.nord-ex.com/Catalog/Antistatic-Equipment/
# https://www.nord-ex.com/Catalog/Adhesives/
# https://www.nord-ex.com/Catalog/Technical-Furnitures/
# https://www.nord-ex.com/Catalog/Storage/
# https://www.nord-ex.com/Catalog/Packaging/
# https://www.nord-ex.com/Catalog/Consumables/
# https://www.nord-ex.com/Catalog/Soldering/
# https://www.nord-ex.com/Catalog/Safety/


def get_items(category_url="https://www.nord-ex.com/Catalog/Adhesives/"):
    r_inside = requests.get(category_url, verify=False)
    soup_inside = BeautifulSoup(r_inside.text, features="html.parser")
    all_category_inside = soup_inside.find_all("section", class_="box")

    links_page = []
    for a in all_category_inside:
        href = a.find("a").get("href")
        print(href)
        links_page.append(href)

    final_links = []
    for link in links_page:
        for page in range(1, 10000):
            status = True
            paged_url = f"{link}?page={page}"
            print(paged_url)
            r_page = requests.get(paged_url, verify=False)
            soup_page = BeautifulSoup(r_page.text, features="html.parser")
            items = soup_page.find_all("h2", class_="pid_title")
            if not items:
                break

            for item in items:
                link_item = item.find("a").get("href")
                print(link_item)
                if link_item in final_links:
                    status = False
                    break
                final_links.append(link_item)
            if not status:
                break

    return final_links


def run_main():
    os.makedirs("img", exist_ok=True)
    os.makedirs("pdf", exist_ok=True)

    item_links = get_items()
    chrome_options = webdriver.ChromeOptions()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    try:
        for link in item_links:
            driver.get(link)
            print(link)

            try:
                title = driver.find_element(
                    By.XPATH, '//div[@class="page_title td"]/h1'
                ).text
                print(title)
            except Exception:
                title = " "

            try:
                catalog_number = driver.find_element(
                    By.XPATH, '//div[@class="prod_desc"]'
                ).text
                if "Catalog Number:" in catalog_number:
                    catalog_number = (
                        catalog_number.split("|")[0].split(":")[-1].strip()
                    )
                print(catalog_number)
            except Exception:
                catalog_number = " "

            try:
                img_logo = driver.find_element(
                    By.XPATH, '//div[@class="td img"]/img'
                ).get_attribute("src")
                print(img_logo)
            except Exception:
                img_logo = " "

            try:
                img_item = driver.find_element(
                    By.XPATH, '//a[@class="thumbnail"]/img'
                ).get_attribute("src")
                print(img_item)
            except Exception:
                img_item = " "

            try:
                r = requests.get(img_item, verify=False)
                with open(os.path.join("img", f"{catalog_number.lower()}.jpg"), "wb") as f:
                    f.write(r.content)
            except Exception:
                pass

            try:
                sub_category = driver.find_elements(
                    By.XPATH, '//div[@class="page_crumbs"]/div'
                )[-2].text
                print(sub_category)
            except Exception:
                sub_category = " "

            try:
                price = driver.find_element(
                    By.XPATH, '//div[@class="pil_price"]'
                ).text
                print(price)
            except Exception:
                price = " "

            msds_pdf = " "
            datasheet_pdf = " "
            try:
                for el in driver.find_elements(By.XPATH, '//a[@class="pif_files"]'):
                    href = el.get_attribute("href") or ""
                    if "MSDS.pdf" in href:
                        msds_pdf = href
                    if "datasheet.pdf" in href:
                        datasheet_pdf = href
            except Exception:
                pass

            print(msds_pdf)
            print(datasheet_pdf)

            try:
                if msds_pdf.strip():
                    r_msds = requests.get(msds_pdf, verify=False)
                    with open(
                        os.path.join("pdf", f"{catalog_number.lower()}-msds.pdf"), "wb"
                    ) as f:
                        f.write(r_msds.content)
            except Exception:
                pass

            try:
                if datasheet_pdf.strip():
                    r_ds = requests.get(datasheet_pdf, verify=False)
                    with open(
                        os.path.join("pdf", f"{catalog_number.lower()}-datasheet.pdf"),
                        "wb",
                    ) as f:
                        f.write(r_ds.content)
            except Exception:
                pass

            try:
                add_items = driver.find_elements(By.XPATH, '//div[@class="pif_img"]')
            except Exception:
                add_items = []

            add_items_list = []
            for el in add_items:
                try:
                    add_items_list.append(el.text)
                except Exception:
                    pass

            print(add_items_list)

            with open("output.csv", "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    [
                        link,
                        title,
                        catalog_number,
                        img_logo,
                        img_item,
                        sub_category,
                        price,
                        str(add_items_list),
                    ]
                )
    finally:
        driver.quit()


if __name__ == "__main__":
    run_main()
