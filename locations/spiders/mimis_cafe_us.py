import re
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class MimisCafeUSSpider(Spider):
    name = "mimis_cafe_us"
    item_attributes = {"brand": "Mimi's Cafe", "brand_wikidata": "Q17022081"}
    start_urls = ["https://www.mimiscafe.com/locations/?json=1"]

    def parse(self, response: TextResponse) -> Iterable[Request]:
        for location in response.json()["markers"]:
            item = DictParser.parse(location)
            item["ref"] = location["url"].removesuffix("?info=1").rstrip("/").split("/")[-1]
            item["branch"] = item.pop("name")
            item["website"] = location["url"].removesuffix("?info=1")
            yield Request(url=location["url"], meta={"item": item}, callback=self.parse_store)

    def parse_store(self, response: TextResponse) -> Iterable[Feature]:
        item = response.meta["item"]
        oh = OpeningHours()
        hours_text = " ".join(response.css("span.time ::text").getall())
        for day, open_time, close_time in re.findall(
            r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday):\s*(\d+:\d+\s*[ap]m)\s*-\s*(\d+:\d+\s*[ap]m)",
            hours_text,
        ):
            oh.add_range(
                sanitise_day(day), open_time.replace(" ", ""), close_time.replace(" ", ""), time_format="%I:%M%p"
            )
        item["opening_hours"] = oh
        apply_category(Categories.RESTAURANT, item)
        yield item
