import json

# ==============================
# ARQUIVOS
# ==============================

FILE_1 = "evento_2_gpt4_launch.json"
FILE_2 = "evento_2_gpt4.json"
OUTPUT_FILE = "evento_2_gpt4_merged.json"


def carregar(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def salvar(dados, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def merge():
    dados_1 = carregar(FILE_1)
    dados_2 = carregar(FILE_2)

    mapa = {}

    # Primeiro arquivo
    for tweet in dados_1:
        mapa[tweet["tweet_id"]] = tweet

    # Segundo arquivo (não sobrescreve se já existir)
    for tweet in dados_2:
        if tweet["tweet_id"] not in mapa:
            mapa[tweet["tweet_id"]] = tweet

    resultado = list(mapa.values())

    salvar(resultado, OUTPUT_FILE)

    print("✅ Merge finalizado")
    print("Tweets arquivo 1:", len(dados_1))
    print("Tweets arquivo 2:", len(dados_2))
    print("Total sem duplicados:", len(resultado))
    print("Arquivo gerado:", OUTPUT_FILE)


if __name__ == "__main__":
    merge()
