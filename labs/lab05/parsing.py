from bs4 import BeautifulSoup


def get_text(card, selector):
    # Отримує текст елемента або порожній рядок
    element = card.select_one(selector)

    if element is None:
        return ""

    return element.get_text(" ", strip=True)


def parse_page(html, source_file):
    # Перетворює HTML-сторінку на список первинних записів
    soup = BeautifulSoup(html, "html.parser")

    cards = soup.select("main#measurements article.measurement")

    if not cards:
        raise ValueError(f"{source_file}: container or cards not found")

    records = []

    for card_index, card in enumerate(cards, start=1):
        time_element = card.select_one("time")

        observed_at = (
            time_element.get("datetime", "") if time_element is not None else ""
        )

        record = {
            "source_file": source_file,
            "card_index": card_index,
            "record_id": card.get("data-id", "").strip(),
            "observed_at": observed_at,
            "group": get_text(card, ".group"),
            "x": get_text(card, ".x"),
            "y": get_text(card, ".y"),
        }

        records.append(record)

    return records
