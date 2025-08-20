import requests
import re
import gspread
from bs4 import BeautifulSoup
from google.oauth2.service_account import Credentials

import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = "AIzaSyCHGYgUjIKd651iXYyu8gy1T630Vn3LyA0"
LOCATION = "-33.4489,-70.6693"  # Santiago
RADIUS = 5000  # metros
TIPO = "bar"  # Cambiar a 'bar', 'hospital', 'doctor' para clínicas

# Obtener negocios cercanos
def obtener_negocios():
    url = f"https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    params = {
        "location": LOCATION,
        "radius": RADIUS,
        "type": TIPO,
        "key": API_KEY
    }
    res = requests.get(url, params=params)
    return res.json().get("results", [])

# Obtener detalles (teléfono, web, etc.)
def obtener_detalles(place_id):
    url = f"https://maps.googleapis.com/maps/api/place/details/json"
    params = {
        "place_id": place_id,
        "fields": "name,formatted_phone_number,website,formatted_address",
        "key": API_KEY
    }
    res = requests.get(url, params=params)
    return res.json().get("result", {})

# Extraer correos desde la web del negocio
def extraer_emails(website_url):
    try:
        if not website_url:
            return []
        res = requests.get(website_url, timeout=8)
        res.raise_for_status()

        soup = BeautifulSoup(res.text, "html.parser")
        texto = soup.get_text()

        # Regex para buscar emails
        emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", texto)
        return list(set(emails))  # eliminar duplicados
    except:
        return []

# Guardar en Google Sheets
def guardar_sheet(data):
    import os
    from google.oauth2.service_account import Credentials
    import gspread

    # Cargar ruta desde variable de entorno
    cred_path = os.getenv("GOOGLE_CREDENTIALS_PATH")

    if not cred_path or not os.path.exists(cred_path):
        raise FileNotFoundError(f"Archivo de credenciales no encontrado: {cred_path}")

    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]

    # Crear objeto de credenciales
    creds = Credentials.from_service_account_file(cred_path, scopes=scope)

    # Autorizar cliente de Google Sheets
    client = gspread.authorize(creds)
    sheet = client.open("email").sheet1

    # Guardar cada fila en la hoja
    for item in data:
        correos = ", ".join(item.get("email", [])) if item.get("email") else ""

        fila = [
            "Sí" if correos else "No",
            correos,
            item.get("website", ""),
            item.get("name", ""),
            item.get("phone", ""),
            item.get("address", "")
        ]

        sheet.append_row(fila)

def main():
    negocios = obtener_negocios()
    lista_final = []

    for negocio in negocios:
        detalles = obtener_detalles(negocio["place_id"])
        website = detalles.get("website")

        # Buscar emails en la web del negocio
        emails = extraer_emails(website)

        lista_final.append({
            "name": detalles.get("name"),
            "phone": detalles.get("formatted_phone_number"),
            "website": website,
            "address": detalles.get("formatted_address"),
            "email": emails
        })

    guardar_sheet(lista_final)
    print("✅ Datos guardados en Google Sheets")

if __name__ == "__main__":
    main()
