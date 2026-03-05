import json
import re
from langdetect import detect

INPUT_FILE = "dataset.json"
OUTPUT_FILE = "dataset_clean.json"


def is_portuguese(text):
    try:
        return detect(text) == "pt"
    except:
        return False


def normalize_text(text):

    text = text.lower()

    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    text = re.sub(r"#\w+", "", text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def is_retweet(text):

    text = text.lower()

    if text.startswith("rt "):
        return True

    if text.startswith("rt @"):
        return True

    return False


def is_bot(text):

    text = text.lower()

    if text.count("@") > 3:
        return True

    if text.count("#") > 5:
        return True

    if text.count("http") > 1:
        return True

    return False


def preprocess():

    with open(INPUT_FILE, encoding="utf-8") as f:
        data = json.load(f)

    seen_texts = set()
    clean = []

    removidos = {
        "retweet": 0,
        "curto": 0,
        "duplicado": 0,
        "bot": 0,
        "idioma": 0
    }

    for tweet in data:

        text = tweet.get("content", "").strip()

        if not text:
            continue

        if is_retweet(text):
            removidos["retweet"] += 1
            continue

        if len(text) < 20:
            removidos["curto"] += 1
            continue

        if is_bot(text):
            removidos["bot"] += 1
            continue

        if not is_portuguese(text):
            removidos["idioma"] += 1
            continue

        normalized = normalize_text(text)

        if normalized in seen_texts:
            removidos["duplicado"] += 1
            continue

        seen_texts.add(normalized)

        tweet["content"] = normalized

        clean.append(tweet)

    print("\nResumo limpeza")
    print("-------------------")
    print("Total inicial:", len(data))
    print("Retweets removidos:", removidos["retweet"])
    print("Tweets curtos:", removidos["curto"])
    print("Bots:", removidos["bot"])
    print("Idioma errado:", removidos["idioma"])
    print("Duplicados:", removidos["duplicado"])
    print("Total final:", len(clean))

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(clean, f, ensure_ascii=False, indent=2)

    print("\nDataset salvo em:", OUTPUT_FILE)


if __name__ == "__main__":
    preprocess()

#     Resumo limpeza
# -------------------
# Total inicial: 9015
# Retweets removidos: 0
# Tweets curtos: 326
# Bots: 133
# Idioma errado: 892
# Duplicados: 453
# Total final: 7211
