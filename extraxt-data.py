
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup


def telegram_html_to_json(html_file, output_file):
    """
    Convert a Telegram Desktop HTML export into JSON.

    Args:
        html_file: Path to Telegram HTML export.
        output_file: Path for the generated JSON file.

    Returns:
        List of extracted messages.
    """

    html_file = Path(html_file)
    output_file = Path(output_file)

    # Read HTML
    with open(html_file, "r", encoding="utf-8") as file:
        soup = BeautifulSoup(file, "html.parser")


    messages = []

    # Extract group title if available
    chat_title = None
    title_element = soup.find(
        "div", class_="page_header"
    )

    if title_element:
        chat_title = title_element.get_text(
            " ", strip=True
        )

    # Find all Telegram message containers
    message_elements = soup.find_all(
        "div",
        class_=lambda c: c and "message" in c.split()
    )

    for element in message_elements:

        # Message ID
        element_id = element.get("id", "")
        match = re.search(r"message(\d+)", element_id)

        if not match:
            continue

        message_id = int(match.group(1))

        # Sender
        sender_element = element.find(
            "div", class_="from_name"
        )

        sender = (
            sender_element.get_text(" ", strip=True)
            if sender_element else None
        )

        # Date
        date_element = element.find(
            "div", class_="date"
        )

        message_date = None

        if date_element:
            message_date = (
                date_element.get("title")
                or date_element.get("datetime")
                or date_element.get_text(strip=True)
            )

        # Message text
        text_element = element.find(
            "div", class_="text"
        )

        text = None

        if text_element:
            text = text_element.get_text(
                separator="\n",
                strip=True
            )

        # Reply relationship
        reply_to_message_id = None

        reply_element = element.find(
            "div", class_="reply_to"
        )

        if reply_element:
            reply_link = reply_element.find("a")

            if reply_link:
                href = reply_link.get("href", "")

                reply_match = re.search(
                    r"(?:go_to_message|message)(\d+)",
                    href
                )

                if reply_match:
                    reply_to_message_id = int(
                        reply_match.group(1)
                    )

                if reply_to_message_id is None:
                    onclick = reply_link.get(
                        "onclick", ""
                    )

                    reply_match = re.search(
                        r"GoToMessage\((\d+)\)",
                        onclick
                    )

                    if reply_match:
                        reply_to_message_id = int(
                            reply_match.group(1)
                        )

        # Extract links
        links = []

        if text_element:
            for link in text_element.find_all("a"):
                url = link.get("href")

                if url:
                    links.append({
                        "text": link.get_text(
                            " ", strip=True
                        ),
                        "url": url
                    })

        # Extract media references
        media = []

        for tag in element.find_all(
            ["img", "video", "audio", "a"]
        ):
            reference = (
                tag.get("src")
                or tag.get("href")
            )

            if reference:
                media.append({
                    "type": tag.name,
                    "reference": reference
                })

        # Message type
        message_type = (
            "service"
            if "service" in element.get("class", [])
            else "message"
        )

        messages.append({
            "message_id": message_id,
            "sender": sender,
            "date": message_date,
            "text": text,
            "reply_to_message_id": reply_to_message_id,
            "message_type": message_type,
            "links": links,
            "media": media
        })

    # Sort chronologically by message ID
    messages.sort(key=lambda x: x["message_id"])

    # Final JSON structure
    result = {
        "chat_title": chat_title,
        "total_messages": len(messages),
        "messages": messages
    }

    # Save JSON
    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"Successfully exported {len(messages)} messages.")
    print(f"Output file: {output_file}")

    return messages
telegram_html_to_json(html_file="data/messages2.html",output_file="data/messages2.json" )