import json
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature


class AuFilDesMarquesSpider(Spider):
    name = "au_fil_des_marques"
    item_attributes = {"brand": "Au Fil des Marques"}
    start_urls = ["https://www.aufildesmarques.com/pages/nos-magasins"]

    def parse(self, response: TextResponse) -> Iterable[Request]:
        for script in response.xpath("//script/text()").getall():
            if "magasin-" not in script or '"lat"' not in script:
                continue
            stores = json.loads(script[script.find("[") : script.rfind("]") + 1])
            for store in stores:
                yield response.follow(store["url"], self.parse_store, meta={"store": store})

    def parse_store(self, response: TextResponse) -> Iterable[Feature]:
        store = response.meta["store"]
        item = Feature()
        item["ref"] = str(store["id"])
        item["city"] = store["name"]
        item["street_address"] = store["address"]
        item["postcode"] = store["zip"]
        item["country"] = "CH" if len(store["zip"]) == 4 else "FR"
        item["lat"] = store["lat"]
        item["lon"] = store["lng"]
        item["website"] = response.url
        item["phone"] = response.xpath('//a[starts-with(@href, "tel:")]/@href').get()

        oh = OpeningHours()
        for line in store["hours"].split("\n"):
            day_name, _, ranges = line.partition(" : ")
            day = sanitise_day(day_name, DAYS_FR)
            if ranges == "fermé":
                oh.set_closed(day)
            else:
                for time_range in ranges.split(" / "):
                    start_time, end_time = time_range.split(" – ")
                    oh.add_range(day, start_time, end_time, time_format="%Hh%M")
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
