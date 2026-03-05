import json
import os
import time
import random
import urllib.parse
from datetime import date, timedelta

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


# ==============================
# CONFIGURAÇÃO
# ==============================

EVENTS = {
    "chatgpt": date(2022, 11, 30),
    "gemini": date(2023, 12, 6),
    "copilot": date(2023, 9, 26),
    "deepseek": date(2024, 11, 23),
}

DIAS_ANALISE = 30
MAX_TWEETS_POR_DIA = 300
ARQUIVO = "tweets_all_events.json"

NITTER_INSTANCES = [
    "https://nitter.net",
    "https://nitter.poast.org"
]


# ==============================
# UTIL
# ==============================

def carregar():
    if not os.path.exists(ARQUIVO):
        return [], set()

    with open(ARQUIVO, "r", encoding="utf-8") as f:
        dados = json.load(f)

    ids = {t["tweet_id"] for t in dados}
    return dados, ids


def salvar(dados):
    with open(ARQUIVO, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def criar_driver():
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")

    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )


def extrair_tweets(driver):
    resultados = []
    itens = driver.find_elements(By.CSS_SELECTOR, ".timeline-item")

    for item in itens:
        try:
            content = item.find_element(By.CSS_SELECTOR, ".tweet-content").text.strip()
            date_el = item.find_element(By.CSS_SELECTOR, ".tweet-date a")
            href = date_el.get_attribute("href")

            if "/status/" not in href:
                continue

            tweet_id = href.split("/status/")[-1].split("?")[0].split("#")[0]

            resultados.append({
                "tweet_id": tweet_id,
                "content": content
            })

        except:
            continue

    return resultados


def load_more(driver):
    try:
        btn = driver.find_element(By.CSS_SELECTOR, ".show-more a")
        btn.click()
        time.sleep(random.uniform(1.5, 2.5))
        return True
    except:
        return False


# ==============================
# COLETA
# ==============================

def coletar():

    dados, seen_ids = carregar()
    driver = criar_driver()

    try:
        for evento, launch_date in EVENTS.items():

            print(f"\n===== EVENTO: {evento} =====")

            for rel in range(DIAS_ANALISE):

                dia = launch_date + timedelta(days=rel)
                prox = dia + timedelta(days=1)

                existentes = [
                    t for t in dados
                    if t.get("event") == evento and t.get("dia_relativo") == rel
                ]

                if len(existentes) >= MAX_TWEETS_POR_DIA:
                    print(f"Dia {dia} já completo.")
                    continue

                print(f"\nDia {dia}")

                query = f'{evento} since:{dia} until:{prox} lang:pt'

                for inst in NITTER_INSTANCES:

                    try:
                        url = f"{inst}/search?f=tweets&q=" + urllib.parse.quote(query)
                        print("Instância:", inst)

                        driver.get(url)
                        time.sleep(3)

                        total_dia = len(existentes)
                        sem_novos = 0

                        while total_dia < MAX_TWEETS_POR_DIA and sem_novos < 3:

                            tweets = extrair_tweets(driver)
                            novos = 0

                            for t in tweets:
                                if t["tweet_id"] in seen_ids:
                                    continue

                                dados.append({
                                    "event": evento,
                                    "dia_relativo": rel,
                                    "date": dia.isoformat(),
                                    "tweet_id": t["tweet_id"],
                                    "content": t["content"]
                                })

                                seen_ids.add(t["tweet_id"])
                                novos += 1
                                total_dia += 1

                                if total_dia >= MAX_TWEETS_POR_DIA:
                                    break

                            print(f"+{novos} (dia: {total_dia})")

                            if novos == 0:
                                sem_novos += 1
                            else:
                                sem_novos = 0

                            if not load_more(driver):
                                break

                        salvar(dados)
                        break

                    except:
                        print("Erro na instância, trocando...")
                        continue

    finally:
        driver.quit()

    print("\nColeta finalizada.")
    print("Total geral:", len(dados))


if __name__ == "__main__":
    coletar()