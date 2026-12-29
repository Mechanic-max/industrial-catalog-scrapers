# Industrial Catalog Scrapers

A multi-supplier Python scraping suite for collecting B2B industrial product catalogs—including SKUs, tiered pricing, technical specifications, compliance data, product imagery, and technical/safety datasheets (TDS/MSDS)—across 8 industrial distributors and manufacturers.

> **Archived Project Notice:** This repository is an archived portfolio project. Supplier websites, catalog APIs, and DOM structures may have changed since these scrapers were written.

## Supported Suppliers

| Folder | Supplier | Focus Area | Extraction Method |
|---|---|---|---|
| `biofit/` | BioFit | Ergonomic & laboratory seating | Requests + Selenium (authenticated PDF downloads) |
| `dlb/` | DLB (`dlb.hu`) | Industrial & ESD footwear/equipment | Requests + Selenium + Scrapy Selector |
| `ellsworth/` | Ellsworth Adhesives | Adhesives, coatings, tapes, dispensing | Selenium + Scrapy Selector |
| `etilux/` | Etilux | Industrial labeling, adhesives, traceability | Selenium + Scrapy Selector |
| `krayden/` | Krayden | Specialty adhesives, sealants, chemistries | Requests + BeautifulSoup + Scrapy Selector |
| `nord_ex/` | Nord-Ex | Cleanroom, ESD, and industrial supplies | Requests + BeautifulSoup + Headless Selenium |
| `soscleanroom/` | SOS Cleanroom | Cleanroom consumables & equipment | Selenium + BigCommerce attribute API |
| `tapecase/` | TapeCase | Industrial tapes, foams, compliance specs | Selenium + Scrapy Selector |

## Project Structure

```text
industrial-catalog-scrapers/
├── biofit/scraper.py
├── dlb/scraper.py
├── ellsworth/scraper.py
├── etilux/scraper.py
├── krayden/scraper.py
├── nord_ex/scraper.py
├── soscleanroom/scraper.py
├── tapecase/scraper.py
├── .env.example
├── requirements.txt
├── .gitignore
└── README.md
```

## Tech Stack

- **Python 3**
- **Selenium**, **chromedriver-binary**, & **webdriver-manager**
- **Requests**, **BeautifulSoup4**, & **Scrapy Selector**
- **Pandas**, **OpenPyXL**, & **XlsxWriter** (Excel `.xlsx` and CSV export)
- **python-dotenv** (environment variable configuration)

## Setup & Usage

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

For `biofit/scraper.py`, copy `.env.example` to `.env` inside `biofit/` (or the repo root) and set `BIOFIT_EMAIL` and `BIOFIT_PASSWORD`.

To run any supplier scraper, navigate into its directory (uncommenting the link-collection step on the first run when applicable):

```bash
cd krayden
python scraper.py
```

Outputs are written locally inside the supplier directory (`output.xlsx` or `output.csv`, plus downloaded assets in `img/` and `pdf/`).

## Disclaimer

This code is provided for educational and portfolio demonstration purposes only. Always review and comply with each supplier's Terms of Service and `robots.txt` before running automated scrapers.
