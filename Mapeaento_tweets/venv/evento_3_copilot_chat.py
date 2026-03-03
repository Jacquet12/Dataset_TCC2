from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import os
import urllib.parse

# ==============================
# CONFIGURAÇÃO DO EVENTO 3
# ==============================

EVENT = "copilot_chat_launch"
OUTPUT_FILE = "evento_3_copilot_chat.json"
MAX_TWEETS = 500

# 🔴 Query pensada para NÃO pegar "copilot de avião"
QUERY = '(GitHub Copilot OR Copilot Chat) lang:pt'

BASE_URL = "https://nitter.poast.org/search?f=tweets&q="


# ==============================
# UTILIDADES
# ==============================

def carregar_existentes():
    if not os.path.exists(OUTPUT_FILE):
        return [], set()

    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        dados = json.load(f)

    ids = {d["tweet_id"] for d in dados}
    return dados, ids


def salvar(dados):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


# ==============================
# COLETA
# ==============================

def coletar():
    existentes, ids_existentes = carregar_existentes()
    novos = []

    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    # esconder Selenium
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )

    url = BASE_URL + urllib.parse.quote(QUERY)
    driver.get(url)
    time.sleep(5)

    tentativas_sem_novos = 0

    while len(existentes) + len(novos) < MAX_TWEETS:

        items = driver.find_elements(By.CSS_SELECTOR, "div.timeline-item")
        novos_encontrados = 0

        for item in items:
            try:
                content_el = item.find_element(By.CSS_SELECTOR, "div.tweet-content")
                date_el = item.find_element(By.CSS_SELECTOR, "span.tweet-date a")
                user_el = item.find_element(By.CSS_SELECTOR, "a.username")

                tweet_id = date_el.get_attribute("href").split("/")[-1]

                if tweet_id in ids_existentes:
                    continue

                tweet = {
                    "event": EVENT,
                    "tweet_id": tweet_id,
                    "created_at": date_el.get_attribute("title"),
                    "username": user_el.text.replace("@", ""),
                    "content": content_el.get_attribute("textContent")
                }

                novos.append(tweet)
                ids_existentes.add(tweet_id)
                novos_encontrados += 1

                print(f"Tweets coletados: {len(existentes) + len(novos)}")

                if len(existentes) + len(novos) >= MAX_TWEETS:
                    break

            except Exception:
                continue

        if novos_encontrados == 0:
            tentativas_sem_novos += 1
        else:
            tentativas_sem_novos = 0

        # 🔴 se não aparecer nada novo após algumas tentativas → parar
        if tentativas_sem_novos >= 3:
            print("🚫 Nenhum tweet novo encontrado. Encerrando.")
            break

        # 🔴 clicar no "Load more"
        try:
            load_more = driver.find_element(By.CSS_SELECTOR, "div.show-more a")
            driver.execute_script("arguments[0].click();", load_more)
            time.sleep(3)
        except:
            print("🚫 Não há mais páginas.")
            break

    driver.quit()

    dados_finais = existentes + novos
    salvar(dados_finais)

    print("\n✅ Coleta finalizada")
    print("Evento:", EVENT)
    print("Total:", len(dados_finais))
    print("Novos adicionados:", len(novos))
    print("Arquivo:", OUTPUT_FILE)


# ==============================
# EXECUÇÃO
# ==============================

if __name__ == "__main__":
    coletar()
