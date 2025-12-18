import time
import psutil
import requests
import os
import random
from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

# =========================================================
# 1️⃣ CHARGEMENT DES VARIABLES D'ENVIRONNEMENT (.env)
# =========================================================
load_dotenv()

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
CITY = os.getenv("CITY")
COUNTRY = os.getenv("COUNTRY")

# =========================================================
# 2️⃣ CONFIGURATION INFLUXDB
# =========================================================
url = "http://localhost:8086"
token = "my-token"
org = "my-org"
bucket = "metrics"

client = InfluxDBClient(url=url, token=token, org=org)
write_api = client.write_api(write_options=SYNCHRONOUS)

# =========================================================
# 3️⃣ FONCTION : MÉTÉO RÉELLE (OpenWeather API)
# =========================================================
def get_weather():
    """
    Récupère la météo réelle depuis OpenWeatherMap.
    Retour :
        - temperature (°C)
        - humidity (%)
        - pressure (hPa)
        - wind_speed (m/s)
    """
    try:
        url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?q={CITY},{COUNTRY}&units=metric&appid={OPENWEATHER_API_KEY}"
        )
        response = requests.get(url, timeout=5)
        response.raise_for_status()

        data = response.json()
        temperature = data["main"]["temp"]
        humidity = data["main"]["humidity"]
        pressure = data["main"]["pressure"]
        wind_speed = data["wind"]["speed"]

        return temperature, humidity, pressure, wind_speed

    except Exception as e:
        print("Erreur récupération météo :", e)
        return None, None, None, None

# =========================================================
# 4️⃣ FONCTION : PRIX DU BITCOIN (Crypto-monnaie)
# =========================================================
def get_bitcoin_price():
    """
    Récupère le prix actuel du Bitcoin (BTC) en USD via CoinGecko API
    """
    try:
        response = requests.get(
            "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd",
            timeout=5
        )
        response.raise_for_status()
        data = response.json()
        return data["bitcoin"]["usd"]
    except Exception as e:
        print("Erreur récupération BTC :", e)
        return None

# =========================================================
# 5️⃣ BOUCLE PRINCIPALE (COLLECTE CONTINUE)
# =========================================================
while True:

    # -----------------------------
    # 🔹 MÉTRIQUES SYSTÈME
    # -----------------------------
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    battery = psutil.sensors_battery()
    battery_level = battery.percent if battery else None

    # -----------------------------
    # 🔹 MÉTRIQUES MÉTÉO
    # -----------------------------
    temp, hum, pres, wind = get_weather()

    # -----------------------------
    # 🔹 MÉTRIQUE CRYPTO : BITCOIN
    # -----------------------------
    btc_price = get_bitcoin_price()

    # -----------------------------
    # 🔹 MÉTRIQUE ERREUR SIMULÉE
    # -----------------------------
    system_error_rate = random.uniform(0, 10)

    # -----------------------------
    # 🔹 POINTS À ENVOYER À INFLUXDB
    # -----------------------------
    points = [
        Point("system_cpu").field("value", cpu),
        Point("system_ram").field("value", ram),
        Point("system_error_rate").field("value", system_error_rate),
    ]

    # Ajouter les mesures météo si disponibles
    if temp is not None:
        points.append(Point("weather_temp").field("value", temp))
    if hum is not None:
        points.append(Point("weather_humidity").field("value", hum))
    if pres is not None:
        points.append(Point("weather_pressure").field("value", pres))
    if wind is not None:
        points.append(Point("weather_wind").field("value", wind))
    if battery_level is not None:
        points.append(Point("battery_level").field("value", battery_level))
    
    # Ajouter la métrique Bitcoin si disponible
    if btc_price is not None:
        points.append(Point("bitcoin_price").field("value", btc_price))

    # -----------------------------
    # 🔹 ÉCRITURE DANS INFLUXDB
    # -----------------------------
    write_api.write(bucket=bucket, record=points)

    # -----------------------------
    # 🔹 AFFICHAGE CONSOLE (DEBUG)
    # -----------------------------
    debug_msg = (
        f"CPU: {cpu}% | RAM: {ram}% | Erreur: {system_error_rate:.2f}%"
    )
    if battery_level is not None:
        debug_msg += f" | Batterie: {battery_level}%"
    if temp is not None:
        debug_msg += f" | Temp: {temp}°C"
    if hum is not None:
        debug_msg += f" | Humidité: {hum}%"
    if pres is not None:
        debug_msg += f" | Pression: {pres} hPa"
    if wind is not None:
        debug_msg += f" | Vent: {wind} m/s"
    if btc_price is not None:
        debug_msg += f" | Bitcoin: ${btc_price}"

    print(debug_msg)

    # -----------------------------
    # 🔹 INTERVALLE DE COLLECTE
    # -----------------------------
    time.sleep(5)  # mettre à jour toutes les 10 secondes
