import json
import os
import time
import random
import urllib.parse
import re
from datetime import date, timedelta

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

# =====================================================
# CONFIGURAÇÃO
# =====================================================

OUTPUT_FILE = "tweets_all_events.json"
MAX_TWEETS_PER_EVENT = 1200
DIAS_SORTEADOS = 25
SCROLL_PAUSE = 1.5

NITTER_BASE = "https://nitter.poast.org/search?f=tweets&q="

# =====================================================
# FILTRO – IA REAL (ANTI "ia = iria")
# =====================================================

IA_TERMS_STRONG = [
    "chatgpt",
    "gpt",
    "gpt-4",
    "gpt4",
    "openai",
    "copilot",
    "bard",
    "gemini",
    "llm",
    "inteligência artificial",
    "inteligencia artificial",
    "modelo de linguagem",
    "chatbot",
]

IA_REGEX = re.compile(r"\bIA\b")

def is_valid_ia_tweet(text: str) -> bool:
    t = text.lower()
    for term in IA_TERMS_STRONG:
        if term in t:
            return True
    if IA_REGEX.search(text):
        return True
    return False

# =====================================================
# EVENTOS (APÓS GPT-4)
# =====================================================

EVENTS = [
    ("copilot", "Copilot", date(2023, 3, 1), date(2023, 12, 31)),
    ("bard", "Bard", date(2023, 3, 1), date(2023, 12, 31)),
    ("gemini", "Gemini", date(2023, 12, 1), date(2024, 6, 30)),

    ("ia_trabalho", "trabalho ChatGPT", date(2023, 4, 1), date(2024, 6, 30)),
    ("ia_educacao", "escola ChatGPT", date(2023, 4, 1), date(2024, 6, 30)),

    ("deepfake", "deepfake IA", date(2023, 6, 1), date(2024, 6, 30)),
    ("regulacao_ia", "lei IA", date(2023, 10, 1), date(2024, 6, 30)),
]

# =====================================================
# UTILIDADES
# =====================================================

def gerar_dias_aleatorios(inicio, fim, n):
    dias = []
    d = inicio
    while d <= fim:
        dias.append(d)
        d += timedelta(days=1)
    return random.sample(dias, min(n, len(dias)))


def carregar_existentes():
    if not os.path.exists(OUTPUT_FILE):
        return [], set()
    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        dados = json.load(f)
    ids = {d["tweet_id"] for d in dados}
    return dados, ids


def salvar_checkpoint(dados):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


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


def montar_query(keyword, dia):
    d1 = dia.isoformat()
    d2 = (dia + timedelta(days=1)).isoformat()
    return f"{keyword} lang:pt since:{d1} until:{d2}"


def extrair_tweets(driver, event, query):
    resultados = []
    itens = driver.find_elements(By.CSS_SELECTOR, "div.timeline-item")

    for item in itens:
        try:
            content_el = item.find_element(By.CSS_SELECTOR, "div.tweet-content")
            date_el = item.find_element(By.CSS_SELECTOR, "span.tweet-date a")
            user_el = item.find_element(By.CSS_SELECTOR, "a.username")

            content = content_el.get_attribute("textContent").strip()
            href = date_el.get_attribute("href")

            if "/status/" not in href or not content:
                continue

            if not is_valid_ia_tweet(content):
                continue

            tweet_id = href.split("/status/")[-1].split("?")[0]

            resultados.append({
                "event": event,
                "search_query": query,
                "tweet_id": tweet_id,
                "created_at": date_el.get_attribute("title") or date_el.text,
                "username": user_el.text.replace("@", ""),
                "content": content
            })
        except Exception:
            continue

    return resultados


def clicar_load_more(driver):
    try:
        btn = driver.find_element(By.CSS_SELECTOR, "div.show-more a")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(0.4)
        btn.click()
        return True
    except Exception:
        return False

# =====================================================
# COLETA PRINCIPAL
# =====================================================

def coletar():
    dados, seen_ids = carregar_existentes()
    print(f"📂 Tweets existentes: {len(dados)}")

    driver = None

    try:
        for event, keyword, start, end in EVENTS:
            event_count = sum(1 for t in dados if t["event"] == event)
            print(f"\n📌 Evento: {event} | Já coletados: {event_count}")

            if event_count >= MAX_TWEETS_PER_EVENT:
                print("✔ Limite já atingido, pulando evento.")
                continue

            dias = gerar_dias_aleatorios(start, end, DIAS_SORTEADOS)

            for dia in dias:
                if event_count >= MAX_TWEETS_PER_EVENT:
                    break

                query = montar_query(keyword, dia)
                url = NITTER_BASE + urllib.parse.quote(query)

                tentativas = 0
                while tentativas < 3:
                    try:
                        if driver is None:
                            driver = criar_driver()
                        driver.get(url)
                        break
                    except WebDriverException:
                        tentativas += 1
                        time.sleep(10 * tentativas)
                        try:
                            driver.quit()
                        except:
                            pass
                        driver = None

                if tentativas >= 3:
                    continue

                try:
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".timeline-item"))
                    )
                except:
                    continue

                tentativas_sem_novos = 0

                while tentativas_sem_novos < 3:
                    novos = 0
                    tweets = extrair_tweets(driver, event, query)

                    for t in tweets:
                        if t["tweet_id"] in seen_ids:
                            continue
                        seen_ids.add(t["tweet_id"])
                        dados.append(t)
                        event_count += 1
                        novos += 1

                        if event_count >= MAX_TWEETS_PER_EVENT:
                            break

                    print(f"  +{novos} | Evento {event}: {event_count}")

                    if novos == 0:
                        tentativas_sem_novos += 1
                    else:
                        tentativas_sem_novos = 0

                    if not clicar_load_more(driver):
                        break

                    time.sleep(SCROLL_PAUSE)

                salvar_checkpoint(dados)

    finally:
        try:
            if driver:
                driver.quit()
        except:
            pass

    print("\n🎉 COLETA FINALIZADA (EVENTOS PÓS GPT-4)")
    print(f"📊 Total geral: {len(dados)}")


if __name__ == "__main__":
    coletar()
