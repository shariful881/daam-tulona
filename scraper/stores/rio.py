"""rio — Rio International, ক্যাটাগরি পাতার কার্ড (cardsite)।"""
from scraper.stores import cardsite

CONF = {"card": ".product.style-2", "link": ".product-name a", "new": ".new-price", "old": ".old-price"}


def parse_page(html):
    return cardsite.parse_page(html, CONF)


def scrape(url, max_pages=1, delay=6):
    return cardsite.scrape(url, max_pages, delay, CONF)
