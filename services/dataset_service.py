"""Small, on-demand importer for the Shopify Product Catalogue on Hugging Face."""
import requests

DATASET = "Shopify/product-catalogue"
API = "https://datasets-server.huggingface.co"


def _get_json(path, params=None):
    response = requests.get(f"{API}/{path}", params=params, timeout=45)
    response.raise_for_status()
    payload = response.json()
    if payload.get("error"):
        raise RuntimeError(payload["error"])
    return payload


def _first_value(row, keys, default=""):
    for key in keys:
        value = row.get(key)
        if value is not None and value != "":
            if isinstance(value, (dict, list)):
                if isinstance(value, list):
                    return ", ".join(str(x) for x in value[:5])
                return str(value)
            return str(value)
    return default


def import_shopify_products(session, Product, limit=250):
    # Discover the available config/split instead of assuming the dataset schema.
    configs = _get_json("splits", {"dataset": DATASET}).get("splits", [])
    if not configs:
        raise RuntimeError("Hugging Face did not return any available dataset splits.")
    split_info = configs[0]
    config = split_info.get("config", "default")
    split = split_info.get("split", "train")

    rows_payload = _get_json("rows", {
        "dataset": DATASET, "config": config, "split": split,
        "offset": 0, "length": min(max(int(limit), 1), 1000)
    })
    imported = 0
    for item in rows_payload.get("rows", []):
        row = item.get("row", item)
        title = _first_value(row, ["title", "name", "product_title", "product_name"])
        if not title:
            continue
        source_key = _first_value(row, ["id", "product_id", "handle", "url"], title)
        external_id = f"shopify:{source_key}"
        if Product.query.filter_by(external_id=external_id).first():
            continue
        description = _first_value(row, ["description", "body_html", "body", "product_description"])
        category = _first_value(row, ["category", "product_type", "type", "categories"])
        brand = _first_value(row, ["vendor", "brand", "manufacturer"])
        price = _first_value(row, ["price", "variant_price", "price_usd"])
        image = _first_value(row, ["image", "image_url", "image_link", "featured_image", "images"])
        if image.startswith("[") or image.startswith("{"):
            # Some catalogue rows encode image metadata as JSON text.
            try:
                import json
                parsed = json.loads(image)
                if isinstance(parsed, list) and parsed:
                    image = parsed[0].get("src", "") if isinstance(parsed[0], dict) else str(parsed[0])
                elif isinstance(parsed, dict):
                    image = parsed.get("src", parsed.get("url", ""))
            except Exception:
                pass
        session.add(Product(title=title[:300], description=description,
                            category=category[:160], brand=brand[:200],
                            price=price[:80], image=image[:500],
                            dataset_source=DATASET, external_id=external_id))
        imported += 1
    session.commit()
    if imported == 0 and not rows_payload.get("rows"):
        raise RuntimeError("The dataset endpoint returned no product rows.")
    return imported
