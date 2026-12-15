"""motionview — নিজে-খোঁজা কার্ড (autocard), ?page=N।"""
from scraper.stores import autocard

CONF = {"product": r"motionview\.com\.bd/product/"}


def parse_page(html, base=""):
    return autocard.parse_page(html, CONF, base)


def scrape(url, max_pages=1, delay=6):
    return autocard.scrape(url, max_pages, delay, CONF)
