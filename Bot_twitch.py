import json
import os
import requests

# --- CONFIGURAZIONE ---
TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

CANALI_TWITCH = ["ergege_", "stheinfre", "valeria_giacomini", "efferanza"]
FILE_STATO = "stato_live.json"
# ----------------------


def ottieni_token_twitch():
    url = "https://" + "id.twitch.tv" + "/oauth2/token"
    params = {
        "client_id": TWITCH_CLIENT_ID,
        "client_secret": TWITCH_CLIENT_SECRET,
        "grant_type": "client_credentials",
    }
    res = requests.post(url, params=params, timeout=10)
    res.raise_for_status()
    return res.json()["access_token"]


def carica_stato():
    if os.path.exists(FILE_STATO):
        with open(FILE_STATO, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def salva_stato(canali_online):
    with open(FILE_STATO, "w", encoding="utf-8") as f:
        json.dump(list(canali_online), f)


def invia_notifica_telegram(stream):
    nome = stream["user_name"]
    login = stream["user_login"]
    titolo = stream["title"]
    gioco = stream["game_name"] or "Nessuna categoria"
    link = "https://" + "www.twitch.tv/" + login

    messaggio = (
        f"🔴 <b>{nome}</b> è in live cazzarola\n\n"
        f" <b>Categoria:</b> {gioco}\n"
        f" <b>Titolo:</b> {titolo}\n\n"
        f" <a href='{link}'>Ecco il link dai</a>"
    )

    url = "https://" + "api.telegram.org/bot" + TELEGRAM_BOT_TOKEN + "/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": messaggio,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    res = requests.post(url, json=payload, timeout=10)
    res.raise_for_status()


def controlla_live(token):
    url = "https://" + "api.twitch.tv" + "/helix/streams"
    headers = {
        "Client-ID": TWITCH_CLIENT_ID,
        "Authorization": f"Bearer {token}",
    }
    params = [("user_login", canale) for canale in CANALI_TWITCH]
    res = requests.get(url, headers=headers, params=params, timeout=10)

    if res.status_code == 401:
        return None

    res.raise_for_status()
    return res.json().get("data", [])


def main():
    token = ottieni_token_twitch()
    gia_notificati = carica_stato()

    streams_attivi = controlla_live(token)
    if streams_attivi is None:
        token = ottieni_token_twitch()
        streams_attivi = controlla_live(token)

    online_adesso = set()
    for stream in streams_attivi:
        login = stream["user_login"].lower()
        online_adesso.add(login)

        if login not in gia_notificati:
            print(f"[LIVE] Invio notifica per {login}")
            invia_notifica_telegram(stream)

    if online_adesso != gia_notificati:
        print(f"Stato aggiornato: {online_adesso}")
        salva_stato(online_adesso)


if __name__ == "__main__":
    main()
