# import json
# import os
# import time
# import urllib.parse
# from datetime import date, timedelta

# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.chrome.options import Options
# from webdriver_manager.chrome import ChromeDriverManager


# # ==============================
# # CONFIGURAÇÃO TCC2
# # ==============================

# EVENTS = {
#     "chatgpt": date(2022, 11, 30),
#     "gemini": date(2023, 12, 6),
#     "copilot": date(2023, 9, 26),
#     "deepseek": date(2024, 11, 23)
# }

# DIAS_ANALISE = 30
# MAX_TWEETS_POR_DIA = 150
# OUTPUT_FILE = "tcc2_tweets_30dias.json"

# NITTER_INSTANCES = [
#     "https://nitter.net",
#     "https://nitter.poast.org",
#     "https://nitter.cz"
# ]


# # ==============================
# # UTIL
# # ==============================

# def carregar():
#     if not os.path.exists(OUTPUT_FILE):
#         return [], set()

#     with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
#         dados = json.load(f)

#     ids = {t["tweet_id"] for t in dados}
#     return dados, ids


# def salvar(dados):
#     with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
#         json.dump(dados, f, ensure_ascii=False, indent=2)


# def criar_driver():
#     options = Options()
#     options.add_argument("--start-maximized")
#     options.add_argument("--disable-blink-features=AutomationControlled")

#     driver = webdriver.Chrome(
#         service=Service(ChromeDriverManager().install()),
#         options=options
#     )

#     return driver


# def extrair_tweets(driver):
#     resultados = []

#     itens = driver.find_elements(By.CSS_SELECTOR, ".timeline-item")

#     for item in itens:
#         try:
#             content = item.find_element(By.CSS_SELECTOR, ".tweet-content").text.strip()
#             date_el = item.find_element(By.CSS_SELECTOR, ".tweet-date a")

#             href = date_el.get_attribute("href")
#             date_str = date_el.get_attribute("title")

#             if not date_str or "/status/" not in href:
#                 continue

#             tweet_id = href.split("/status/")[-1].split("?")[0].split("#")[0]

#             resultados.append({
#                 "tweet_id": tweet_id,
#                 "date": date_str,
#                 "content": content
#             })

#         except:
#             continue

#     return resultados


# def load_more(driver):
#     try:
#         btn = driver.find_element(By.CSS_SELECTOR, ".show-more a")
#         btn.click()
#         time.sleep(2)
#         return True
#     except:
#         return False


# # ==============================
# # COLETA
# # ==============================

# def coletar():

#     dados, seen_ids = carregar()
#     driver = criar_driver()

#     try:
#         for evento, launch_date in EVENTS.items():

#             print(f"\n===== EVENTO: {evento} =====")

#             for dia_rel in range(DIAS_ANALISE):

#                 dia = launch_date + timedelta(days=dia_rel)
#                 prox_dia = dia + timedelta(days=1)

#                 print(f"\nDia {dia} (rel {dia_rel})")

#                 query = f"{evento} since:{dia} until:{prox_dia} lang:pt"

#                 for inst in NITTER_INSTANCES:

#                     try:
#                         print("Instância:", inst)

#                         url = f"{inst}/search?f=tweets&q=" + urllib.parse.quote(query)
#                         driver.get(url)
#                         time.sleep(3)

#                         total_dia = 0

#                         while total_dia < MAX_TWEETS_POR_DIA:

#                             tweets = extrair_tweets(driver)

#                             if not tweets:
#                                 break

#                             novos = 0

#                             for t in tweets:

#                                 if t["tweet_id"] in seen_ids:
#                                     continue

#                                 dados.append({
#                                     "event": evento,
#                                     "dia_relativo": dia_rel,
#                                     "tweet_id": t["tweet_id"],
#                                     "date": t["date"],
#                                     "content": t["content"]
#                                 })

#                                 seen_ids.add(t["tweet_id"])
#                                 novos += 1
#                                 total_dia += 1

#                                 if total_dia >= MAX_TWEETS_POR_DIA:
#                                     break

#                             print(f"+{novos} (dia: {total_dia})")

#                             if novos == 0:
#                                 break

#                             if not load_more(driver):
#                                 break

#                         salvar(dados)
#                         break

#                     except:
#                         print("Erro na instância, trocando...")
#                         continue

#     finally:
#         driver.quit()

#     print("\nColeta finalizada.")
#     print("Total:", len(dados))


# if __name__ == "__main__":
#     coletar()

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
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager


# ==============================
# CONFIGURAÇÃO TCC2
# ==============================

EVENTS = {
    # ajuste os nomes/queries como você quiser
    "chatgpt": {
        "launch_date": date(2022, 11, 30),
        "query": '("ChatGPT" OR "GPT-4" OR "OpenAI")'
    },
    "gemini": {
        "launch_date": date(2023, 12, 6),
        "query": '("Gemini" OR "Google Gemini")'
    },
    "copilot": {
        "launch_date": date(2023, 9, 26),
        "query": '("Copilot" OR "Microsoft Copilot")'
    },
    "deepseek": {
        "launch_date": date(2024, 11, 23),
        "query": '("DeepSeek" OR "DeepSeek AI")'
    },
}

DIAS_ANALISE = 30
MAX_TWEETS_POR_DIA = 150
OUTPUT_FILE = "tcc2_tweets.json"

NITTER_INSTANCES = [
    "https://nitter.net",
    "https://nitter.poast.org",
    "https://nitter.cz",
    # se quiser adicionar mais:
    # "https://nitter.privacydev.net",
]

# Robustez
PAGE_WAIT_SECONDS = (2.5, 4.0)          # tempo após abrir página
CLICK_WAIT_SECONDS = (1.0, 2.0)         # tempo após load more
MAX_LOAD_MORE_CLICKS = 30               # quantos "load more" no máximo por instância/dia
NO_NEW_ROUNDS_TO_STOP = 3               # para após X rodadas sem novos
RETRIES_PER_INSTANCE = 3                # tenta abrir a mesma instância X vezes
BACKOFF_BASE_SECONDS = 2                # backoff incremental nas falhas


# ==============================
# UTIL
# ==============================

def carregar():
    if not os.path.exists(OUTPUT_FILE):
        return [], set()

    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        dados = json.load(f)

    ids = {t["tweet_id"] for t in dados if "tweet_id" in t}
    return dados, ids


def salvar(dados):
    tmp = OUTPUT_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUTPUT_FILE)


def criar_driver():
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    return driver


def build_day_query(base_query: str, day: date) -> str:
    day_str = day.isoformat()
    next_day = (day + timedelta(days=1)).isoformat()
    # manter lang:pt para já vir PT (se quiser mais volume, remova e filtre depois)
    return f'{base_query} since:{day_str} until:{next_day} lang:pt'


def make_url(instance: str, query: str) -> str:
    return f"{instance}/search?f=tweets&q=" + urllib.parse.quote(query)


def extrair_tweets(driver):
    """Extrai tweets da página atual do Nitter.
       Retorna lista de dicts com tweet_id/content/date_raw (se existir)."""
    resultados = []

    itens = driver.find_elements(By.CSS_SELECTOR, ".timeline-item")
    for item in itens:
        try:
            content_el = item.find_element(By.CSS_SELECTOR, ".tweet-content")
            date_el = item.find_element(By.CSS_SELECTOR, ".tweet-date a")

            content = content_el.text.strip()
            href = date_el.get_attribute("href") or ""
            date_raw = date_el.get_attribute("title") or date_el.text or ""

            if "/status/" not in href or not content:
                continue

            tweet_id = href.split("/status/")[-1].split("?")[0].split("#")[0]

            resultados.append({
                "tweet_id": tweet_id,
                "content": content,
                "date_raw": date_raw
            })
        except Exception:
            continue

    return resultados


def click_load_more(driver) -> bool:
    try:
        btn = driver.find_element(By.CSS_SELECTOR, ".show-more a")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(random.uniform(0.2, 0.6))
        btn.click()
        return True
    except Exception:
        return False


def open_with_retries(driver, url: str) -> bool:
    """Tenta abrir url com retries + backoff. Retorna True se carregou algo útil."""
    for attempt in range(1, RETRIES_PER_INSTANCE + 1):
        try:
            driver.get(url)
            time.sleep(random.uniform(*PAGE_WAIT_SECONDS))

            # Se a página tem timeline items, beleza
            if driver.find_elements(By.CSS_SELECTOR, ".timeline-item"):
                return True

            # Se não tem itens, pode ser realmente 0 resultados (não é erro)
            # Também pode ser bloqueio/erro. Vamos checar rapidamente por mensagens comuns.
            page_text = driver.find_element(By.TAG_NAME, "body").text.lower()
            if "no items found" in page_text:
                return True  # carregou corretamente, só não tem resultados

            # Se não tem itens e não tem "no items found", suspeita de falha → retry
            raise WebDriverException("Página sem itens e sem mensagem de vazio (suspeita de falha).")

        except Exception:
            backoff = BACKOFF_BASE_SECONDS * attempt + random.uniform(0.5, 1.5)
            time.sleep(backoff)

    return False


# ==============================
# COLETA
# ==============================

def coletar():
    dados, seen_ids = carregar()
    driver = criar_driver()

    try:
        for event, cfg in EVENTS.items():
            launch_date = cfg["launch_date"]
            base_query = cfg["query"]

            print(f"\n===== EVENTO: {event} =====")

            for rel in range(DIAS_ANALISE):
                day = launch_date + timedelta(days=rel)
                query = build_day_query(base_query, day)

                # Se já tem muitos tweets desse dia/evento, pula
                ja = [t for t in dados if t.get("event") == event and t.get("dia_relativo") == rel]
                if len(ja) >= MAX_TWEETS_POR_DIA:
                    print(f"Dia {day} (rel {rel}) já completo ({len(ja)}). Pulando.")
                    continue

                print(f"\nDia {day} (rel {rel})")

                collected_today = len(ja)
                instances = NITTER_INSTANCES[:]
                random.shuffle(instances)  # muda ordem por dia para reduzir bloqueio

                day_success = False

                for inst in instances:
                    if collected_today >= MAX_TWEETS_POR_DIA:
                        break

                    url = make_url(inst, query)
                    print(f"Instância: {inst}")

                    ok = open_with_retries(driver, url)
                    if not ok:
                        print("Falhou abrir após retries. Trocando instância...")
                        continue

                    # Agora faz load more + extração
                    no_new_rounds = 0
                    clicks = 0

                    while collected_today < MAX_TWEETS_POR_DIA and clicks < MAX_LOAD_MORE_CLICKS:
                        tweets = extrair_tweets(driver)

                        novos = 0
                        for t in tweets:
                            tid = t["tweet_id"]
                            if tid in seen_ids:
                                continue

                            dados.append({
                                "event": event,
                                "dia_relativo": rel,
                                "date": day.isoformat(),
                                "tweet_id": tid,
                                "date_raw": t.get("date_raw", ""),
                                "content": t.get("content", "")
                            })
                            seen_ids.add(tid)
                            novos += 1
                            collected_today += 1

                            if collected_today >= MAX_TWEETS_POR_DIA:
                                break

                        print(f"  +{novos} (dia: {collected_today})")
                        salvar(dados)  # checkpoint constante

                        if novos == 0:
                            no_new_rounds += 1
                        else:
                            no_new_rounds = 0

                        if no_new_rounds >= NO_NEW_ROUNDS_TO_STOP:
                            break

                        if not click_load_more(driver):
                            break

                        clicks += 1
                        time.sleep(random.uniform(*CLICK_WAIT_SECONDS))

                    # Se coletou algo nesta instância, considera sucesso do dia (mesmo que não bateu 150)
                    if collected_today > len(ja):
                        day_success = True

                    # Se já coletou bastante, não precisa testar as outras instâncias
                    if collected_today >= MAX_TWEETS_POR_DIA:
                        break

                if not day_success:
                    print("⚠️ Nenhuma instância conseguiu coletar neste dia. Seguindo para o próximo dia...")
                    salvar(dados)

    finally:
        driver.quit()

    print("\nColeta finalizada.")
    print("Total:", len(dados))


if __name__ == "__main__":
    coletar()