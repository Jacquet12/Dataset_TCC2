import json
import os

# Pasta atual (onde estão os JSONs)
PASTA = "."
ARQUIVO_SAIDA = "json_final.json"

def merge_jsons():
    todos_dados = []
    seen_ids = set()

    arquivos = [f for f in os.listdir(PASTA) if f.endswith(".json") and f != ARQUIVO_SAIDA]

    print("Arquivos encontrados:")
    for a in arquivos:
        print(" -", a)

    for arquivo in arquivos:
        try:
            with open(os.path.join(PASTA, arquivo), "r", encoding="utf-8") as f:
                dados = json.load(f)

            if not isinstance(dados, list):
                print(f"⚠ Ignorando {arquivo} (não é lista)")
                continue

            for item in dados:
                tweet_id = item.get("tweet_id")

                if not tweet_id:
                    continue

                if tweet_id in seen_ids:
                    continue

                seen_ids.add(tweet_id)
                todos_dados.append(item)

            print(f"✔ {arquivo} processado ({len(dados)} registros)")

        except Exception as e:
            print(f"Erro ao processar {arquivo}: {e}")

    # Salvar final
    with open(ARQUIVO_SAIDA, "w", encoding="utf-8") as f:
        json.dump(todos_dados, f, ensure_ascii=False, indent=2)

    print("\nMerge finalizado.")
    print("Total único de tweets:", len(todos_dados))


if __name__ == "__main__":
    merge_jsons()