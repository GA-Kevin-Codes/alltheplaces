import re
from typing import AsyncIterator

from scrapy import Request, Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours


class CarstarSpider(Spider):
    name = "carstar"
    item_attributes = {"brand": "Carstar", "brand_wikidata": "Q64187891"}
    start_urls = [
        "https://www.carstar.com/locations/sitemap.xml",
        "https://www.carstar.ca/en/locations/sitemap.xml",
    ]

    async def start(self) -> AsyncIterator[Request]:
        for url in self.start_urls:
            yield Request(url, callback=self.parse_sitemap)

    def parse_sitemap(self, response):
        api_host = "document.carstar.ca" if "carstar.ca" in response.url else "document.carstar.com"
        for url in re.findall(r"<loc>([^<]+)</loc>", response.text):
            if store_id := re.search(r"-(\d+)/$", url):
                yield Request(
                    f"https://{api_host}/api/location/get-by-storeId/{store_id.group(1)}",
                    callback=self.parse_store,
                    meta={"website": url},
                )

    def parse_store(self, response):
        store = response.json()["data"]
        item = DictParser.parse(store)
        item["ref"] = str(store["storeId"])
        item["branch"] = item.pop("name")
        item["website"] = response.meta["website"]
        if store["googlePlaceId"]:
            item["extras"]["ref:google:place_id"] = store["googlePlaceId"]
        if email := store["locationDetail"]["email"]:
            item["email"] = email.split(";")[0]

        oh = OpeningHours()
        for rule in store["locationOperatingHours"]:
            day = DAYS[rule["dayOfWeekId"] - 1]
            if rule["isClosed"]:
                oh.set_closed(day)
            else:
                oh.add_range(day, rule["openTime"], rule["closeTime"], time_format="%H:%M:%S")
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_CAR_REPAIR, item)
        yield item
