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
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


# ==============================
# CONFIGURAÇÃO DO EVENTO
# ==============================
EVENT = "chatgpt_launch"

START_DATE = date(2022, 12, 1)
END_DATE   = date(2023, 1, 31)

DIAS_SORTEADOS = 10        
MAX_TWEETS_TOTAL = 500     
OUTPUT_FILE = "evento_1_chatgpt_launch.json"

BASE_QUERY = "ChatGPT lang:pt"

NITTER_BASE = "https://nitter.poast.org/search?f=tweets&q="

def gerar_dias_aleatorios(inicio, fim, n):
    dias = []
    atual = inicio
    while atual <= fim:
        dias.append(atual)
        atual += timedelta(days=1)
    return sorted(random.sample(dias, n))


def carregar_existentes():
    if not os.path.exists(OUTPUT_FILE):
        return [], set()

    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        dados = json.load(f)

    ids = {t["tweet_id"] for t in dados if "tweet_id" in t}
    return dados, ids


def criar_driver():
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def montar_query_dia(base_query, dia):
    dia_str = dia.isoformat()
    prox_dia = (dia + timedelta(days=1)).isoformat()
    return f"{base_query} since:{dia_str} until:{prox_dia}"


def extrair_tweets_pagina(driver):
    resultados = []

    itens = driver.find_elements(By.CSS_SELECTOR, "div.timeline-item")
    for item in itens:
        try:
            content_el = item.find_element(By.CSS_SELECTOR, "div.tweet-content")
            date_el = item.find_element(By.CSS_SELECTOR, "span.tweet-date a")

            content = content_el.get_attribute("textContent").strip()
            href = date_el.get_attribute("href")
            created_at = date_el.get_attribute("title") or date_el.text

            if "/status/" not in href or not content:
                continue

            tweet_id = href.split("/status/")[-1].split("?")[0]

            resultados.append({
                "event": EVENT,
                "tweet_id": tweet_id,
                "created_at": created_at.strip(),
                "content": content
            })
        except Exception:
            continue

    return resultados


def clicar_load_more(driver):
    try:
        btn = driver.find_element(By.CSS_SELECTOR, "div.show-more a")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(0.6)
        btn.click()
        return True
    except Exception:
        return False


def coletar():
    dados, seen_ids = carregar_existentes()
    driver = criar_driver()
    wait = WebDriverWait(driver, 15)

    dias = gerar_dias_aleatorios(START_DATE, END_DATE, DIAS_SORTEADOS)
    print("Dias sorteados:", dias)

    try:
        for dia in dias:
            if len(dados) >= MAX_TWEETS_TOTAL:
                break

            query = montar_query_dia(BASE_QUERY, dia)
            url = NITTER_BASE + urllib.parse.quote(query)
            print(f"\nColetando dia {dia} → {query}")

            driver.get(url)
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".timeline-item")))

            tentativas_sem_novos = 0

            while tentativas_sem_novos < 3 and len(dados) < MAX_TWEETS_TOTAL:
                novos = 0
                tweets_pagina = extrair_tweets_pagina(driver)

                for t in tweets_pagina:
                    if t["tweet_id"] in seen_ids:
                        continue

                    seen_ids.add(t["tweet_id"])
                    dados.append(t)
                    novos += 1

                    if len(dados) >= MAX_TWEETS_TOTAL:
                        break

                print(f"  +{novos} tweets (total: {len(dados)})")

                if novos == 0:
                    tentativas_sem_novos += 1
                else:
                    tentativas_sem_novos = 0

                if not clicar_load_more(driver):
                    break

                time.sleep(1.2)

            # salva incremental
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)

    finally:
        driver.quit()

    print("\nColeta finalizada.")
    print("Total de tweets:", len(dados))


if __name__ == "__main__":
    coletar()
