from typing import Any, Iterable
from urllib.parse import urljoin

from locations.categories import Categories, Clothes, apply_category, apply_clothes
from locations.items import Feature
from locations.storefinders.yext import YextSpider


class ArmaniExchangeSpider(YextSpider):
    name = "armani_exchange"
    item_attributes = {"brand": "Armani Exchange", "brand_wikidata": "Q56045740"}
    api_key = "dc0b95e72e875efef0d86fb40ee6a9f2"
    search_filter = '{"c_brandSlug": {"$eq": "ax-armani-exchange"}}'
    drop_attributes = {"image"}

    def parse_item(self, item: Feature, location: dict, **kwargs: Any) -> Iterable[Feature]:
        item["website"] = urljoin("https://locations.armani.com/", location["slug"])
        apply_category(Categories.SHOP_CLOTHES, item)
        apply_clothes([Clothes.MEN, Clothes.WOMEN], item)
        yield item
