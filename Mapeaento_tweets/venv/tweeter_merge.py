import json
import os

OUTPUT_FILE = "dataset.json"


def carregar_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

            if isinstance(data, list):
                return data

            return []
    except Exception as e:
        print("Erro ao ler:", path, e)
        return []


def merge_json():

    arquivos = [
        f for f in os.listdir(".")
        if f.endswith(".json")
    ]

    tweets = []
    seen_ids = set()

    print("Arquivos encontrados:", len(arquivos))
    print()

    for arquivo in arquivos:

        if arquivo == OUTPUT_FILE:
            continue

        print("Processando:", arquivo)

        dados = carregar_json(arquivo)

        for tweet in dados:

            tweet_id = tweet.get("tweet_id")

            if not tweet_id:
                continue

            if tweet_id in seen_ids:
                continue

            seen_ids.add(tweet_id)
            tweets.append(tweet)

    print()
    print("Total de tweets únicos:", len(tweets))

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(tweets, f, ensure_ascii=False, indent=2)

    print("Arquivo final criado:", OUTPUT_FILE)


if __name__ == "__main__":
    merge_json()