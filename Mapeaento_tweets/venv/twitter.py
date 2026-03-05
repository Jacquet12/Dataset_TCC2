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

DIAS_ANALISE = 30
MAX_TWEETS_POR_DIA = 200

ARQUIVO = "tweets_all_events.json"
PROFILE_DIR = "./chrome_profile"


EVENTS = {
    "chatgpt": {
        "date": date(2022, 11, 30),
        "query": "chatgpt lang:pt -filter:retweets"
    },
    "gemini": {
        "date": date(2023, 12, 6),
        "query": "gemini lang:pt -filter:retweets"
    },
    "copilot": {
        "date": date(2023, 9, 26),
        "query": "copilot lang:pt -filter:retweets"
    },
    "deepseek": {
        "date": date(2024, 11, 23),
        "query": "deepseek lang:pt -filter:retweets"
    }
}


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


def add_tweet(dados, seen_ids, tweet):

    if tweet["tweet_id"] in seen_ids:
        return False

    dados.append(tweet)
    seen_ids.add(tweet["tweet_id"])

    return True


# ==============================
# DRIVER
# ==============================

def criar_driver():

    options = Options()

    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")

    options.add_argument(f"user-data-dir={PROFILE_DIR}")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    return driver


# ==============================
# LOGIN MANUAL
# ==============================

def garantir_login(driver):

    driver.get("https://x.com/login")

    print("\nFaça login manual no Twitter/X.")
    input("Depois pressione ENTER aqui...")


# ==============================
# EXTRAIR TWEETS
# ==============================

def extrair_tweets(driver):

    resultados = []

    tweets = driver.find_elements(By.CSS_SELECTOR, 'article[data-testid="tweet"]')

    for tweet in tweets:

        try:

            text = tweet.find_element(
                By.CSS_SELECTOR,
                'div[data-testid="tweetText"]'
            ).text.strip()

            if len(text) < 15:
                continue

            link = tweet.find_element(
                By.CSS_SELECTOR,
                'a[href*="/status/"]'
            ).get_attribute("href")

            tweet_id = link.split("/status/")[1].split("?")[0]

            resultados.append({
                "tweet_id": tweet_id,
                "content": text
            })

        except:
            continue

    return resultados


# ==============================
# SCROLL
# ==============================

def scroll(driver):

    driver.execute_script(
        "window.scrollTo(0, document.body.scrollHeight);"
    )

    time.sleep(random.uniform(3, 5))


# ==============================
# COLETA
# ==============================

def coletar():

    dados, seen_ids = carregar()

    driver = criar_driver()

    garantir_login(driver)

    try:

        for evento, info in EVENTS.items():

            launch_date = info["date"]
            base_query = info["query"]

            print("\n=========================")
            print("EVENTO:", evento)
            print("=========================")

            for rel in range(DIAS_ANALISE):

                dia = launch_date + timedelta(days=rel)
                prox = dia + timedelta(days=1)

                existentes = [
                    t for t in dados
                    if t.get("event") == evento
                    and t.get("dia_relativo") == rel
                ]

                if len(existentes) >= MAX_TWEETS_POR_DIA:
                    print("Dia já completo:", dia)
                    continue

                print("\nDia:", dia)

                query = f"{base_query} since:{dia} until:{prox}"

                url = "https://x.com/search?q=" + urllib.parse.quote(query) + "&f=live"

                print("Busca:", query)

                driver.get(url)

                time.sleep(6)

                total_dia = len(existentes)
                sem_novos = 0

                while total_dia < MAX_TWEETS_POR_DIA and sem_novos < 5:

                    tweets = extrair_tweets(driver)

                    novos = 0

                    for t in tweets:

                        tweet_data = {
                            "event": evento,
                            "dia_relativo": rel,
                            "date": dia.isoformat(),
                            "tweet_id": t["tweet_id"],
                            "content": t["content"],
                            "source": "twitter"
                        }

                        if add_tweet(dados, seen_ids, tweet_data):

                            novos += 1
                            total_dia += 1

                        if total_dia >= MAX_TWEETS_POR_DIA:
                            break

                    print(f"+{novos} tweets (dia: {total_dia})")

                    if novos == 0:
                        sem_novos += 1
                    else:
                        sem_novos = 0

                    scroll(driver)

                    salvar(dados)

                print("Total do dia:", total_dia)

    finally:

        driver.quit()

    print("\nColeta finalizada.")
    print("Total geral:", len(dados))


# ==============================
# MAIN
# ==============================

if __name__ == "__main__":
    coletar()