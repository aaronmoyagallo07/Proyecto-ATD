from socket import *
import json
import time
import unicodedata
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def normalizar(texto):
    texto = texto.strip().lower()
    return ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )

def buscar_alojamiento(capital, fecha_entrada, fecha_salida):
    try:
        f_ent_api = datetime.strptime(fecha_entrada.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
        f_sal_api = datetime.strptime(fecha_salida.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError:
        return "✗ Formato de fecha incorrecto. Usa el formato DD/MM/AAAA (ej. 25/11/2026)."

    driver = webdriver.Chrome()
    driver.implicitly_wait(10)
    salida = [f"Buscando alojamiento en {capital} del {fecha_entrada} al {fecha_salida}...\n"]
    try:
        url = f'https://www.airbnb.es/s/{capital}/homes?checkin={f_ent_api}&checkout={f_sal_api}'
        driver.get(url)
        try:
            driver.find_element(By.CSS_SELECTOR, 'div[data-testid="main-cookies-banner-container"] button').click()
        except Exception:
            pass
        time.sleep(3)
        alojamientos = driver.find_elements(By.CSS_SELECTOR, 'div[data-testid="card-container"]')
        for alojamiento in alojamientos[:5]:
            titulo = alojamiento.find_element(By.CSS_SELECTOR, 'div[data-testid="listing-card-title"]').text
            subtitulo = alojamiento.find_element(By.CSS_SELECTOR, 'div[data-testid="listing-card-subtitle"]').text

            if ' en ' in titulo.lower():
                zona = titulo
                nombre = subtitulo
            else:
                zona = subtitulo
                nombre = titulo

            bloque_precio = alojamiento.find_element(By.CSS_SELECTOR, 'div[data-testid="price-availability-row"]').text
            lineas_precio = [linea for linea in bloque_precio.split('\n') if '€' in linea]
            precio = lineas_precio[0] if lineas_precio else bloque_precio.replace('\n', ' ')

            salida.append(f"Zona:   {zona}\nNombre: {nombre}\nPrecio: {precio}\n" + "-" * 40)
    finally:
        driver.quit()
    return "\n".join(salida)

def consultar_eventos(capital_input, fecha_inicio_input, fecha_fin_input):
    traduccion_capitales = {
        "Londres": "London", "París": "Paris", "Paris": "Paris",
        "Roma": "Rome", "Berlín": "Berlin", "Berlin": "Berlin",
        "Viena": "Vienna", "Varsovia": "Warsaw", "Atenas": "Athens",
        "Lisboa": "Lisbon", "Praga": "Prague", "Copenhague": "Copenhagen",
        "Bruselas": "Brussels", "Dublín": "Dublin", "Dublin": "Dublin",
        "Estocolmo": "Stockholm", "Ámsterdam": "Amsterdam", "Amsterdam": "Amsterdam",
        "Berna": "Bern", "Estambul": "Istanbul", "Ankara": "Ankara",
        "Bucarest": "Bucharest", "Sofía": "Sofia", "Sofia": "Sofia",
        "Belgrado": "Belgrade", "Zagreb": "Zagreb", "Liubliana": "Ljubljana",
        "Bratislava": "Bratislava", "Reikiavik": "Reykjavik",
        "Luxemburgo": "Luxembourg", "Mónaco": "Monaco", "Monaco": "Monaco",
        "Madrid": "Madrid", "Oslo": "Oslo", "Helsinki": "Helsinki",
        "Budapest": "Budapest", "Tallin": "Tallinn", "Riga": "Riga",
        "Vilna": "Vilnius"
    }

    capital = traduccion_capitales.get(capital_input.capitalize(), capital_input)

    try:
        fecha_inicio_dt = datetime.strptime(fecha_inicio_input.strip(), "%d/%m/%Y")
        fecha_fin_dt = datetime.strptime(fecha_fin_input.strip(), "%d/%m/%Y")
        fecha_inicio_api = fecha_inicio_dt.strftime("%Y-%m-%d")
        fecha_fin_api = fecha_fin_dt.strftime("%Y-%m-%d")
    except ValueError:
        return "✗ Formato de fecha incorrecto. Usa el formato DD/MM/AAAA."

    fecha_inicio = f'{fecha_inicio_api}T00:00:00Z'
    fecha_fin = f'{fecha_fin_api}T23:59:59Z'

    api_key = 'dDZuTLBZzWdOWeS08f2uByU2aGaabZT7'
    url = "https://app.ticketmaster.com/discovery/v2/events.json"

    parametros = {
        "city": capital,
        "startDateTime": fecha_inicio,
        "endDateTime": fecha_fin,
        "apikey": api_key,
        "size": 50
    }

    try:
        respuesta = requests.get(url, params=parametros)
        respuesta.raise_for_status()
        datos = respuesta.json()

        if "_embedded" in datos and "events" in datos["_embedded"]:
            eventos = datos["_embedded"]["events"]
            salida = [f"\n--- Eventos encontrados en {capital} ---"]
            eventos_vistos = set()

            for evento in eventos:
                nombre_evento = evento.get("name")
                if nombre_evento in eventos_vistos:
                    continue
                eventos_vistos.add(nombre_evento)

                fecha_evento_str = evento.get("dates", {}).get("start", {}).get("localDate")

                if fecha_evento_str:
                    fecha_evento = datetime.strptime(fecha_evento_str, "%Y-%m-%d")
                    if fecha_inicio_dt <= fecha_evento <= fecha_fin_dt:
                        salida.append(f" Evento: {nombre_evento} | Fecha: {fecha_evento_str}")

            if len(salida) == 1:
                return f"\nNo se han encontrado eventos en {capital} para el rango de fechas indicado."
            return "\n".join(salida)
        else:
            return f"\nNo se han encontrado eventos en {capital} para el rango de fechas indicado."

    except requests.exceptions.HTTPError as e:
        return f"Error HTTP en la solicitud: {e}"
    except Exception as e:
        return f"Ocurrió un error inesperado: {e}"

def obtener_transporte(ciudad):
    headers = {"User-Agent": "ProyectoATD/1.0 (contacto@upv.es)"}
    url_sec = f"https://es.wikivoyage.org/w/api.php?action=parse&page={ciudad.capitalize()}&prop=sections&format=json"
    resp = requests.get(url_sec, headers=headers)
    if resp.status_code != 200:
        return "Error al conectar con el servidor."
    datos = resp.json()
    if "error" in datos:
        return f"No se ha encontrado información para la ciudad: {ciudad}"
    index_transporte = next((s.get("index") for s in datos.get("parse", {}).get("sections", []) if "desplazarse" in s.get("line", "").lower()), None)
    if not index_transporte:
        return f"No se encontró sección de transporte para {ciudad}."
    url_cont = f"https://es.wikivoyage.org/w/api.php?action=parse&page={ciudad.capitalize()}&section={index_transporte}&prop=text&format=json"
    html = requests.get(url_cont, headers=headers).json().get("parse", {}).get("text", {}).get("*", "")
    soup = BeautifulSoup(html, "html.parser")
    salida = [f"Opciones de transporte en {ciudad.upper()}:"]
    for el in soup.find_all("li"):
        texto = el.get_text().strip()
        if not texto.startswith("1") and len(texto) > 20:
            salida.append(f"- {texto}")
            if len(salida) > 4:
                break
    return "\n".join(salida)

def buscar_monumentos(capital):
    capital_sin_tildes = normalizar(capital).replace(" ", "-")
    driver = webdriver.Chrome()
    driver.maximize_window()
    driver.implicitly_wait(10)
    monumentos = []
    try:
        driver.get("https://www.civitatis.com/es/")
        try:
            driver.find_element(By.ID, "didomi-notice-agree-button").click()
        except Exception:
            pass
        time.sleep(1)
        driver.get(f"https://www.civitatis.com/es/{capital_sin_tildes}/")
        time.sleep(2.5)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)
        enlaces = driver.find_elements(By.CSS_SELECTOR, f"a[href*='/es/{capital_sin_tildes}/']")
        excluir = ("excursión", "excursion", "desde ", "traslado", "siguiente", "bus turístico", "tarjeta", "qué ver", "actividades", "free tour", "opiniones", "otros destinos")
        prefijos = ("entrada al ", "entrada a la ", "entrada a los ", "entrada a las ", "entrada a ", "visita guiada por el ", "visita guiada por la ", "visita guiada al ", "visita guiada a la ")
        for enlace in enlaces:
            if enlace.text:
                nombre = enlace.text.strip().split("\n")[0].strip()
                nombre_min = nombre.lower()
                for p in prefijos:
                    if nombre_min.startswith(p):
                        nombre = nombre[len(p):].strip()
                        nombre = nombre[0].upper() + nombre[1:]
                        nombre_min = nombre.lower()
                if 4 < len(nombre) < 60 and not any(w in nombre_min for w in excluir) and not nombre[0].isdigit():
                    if nombre not in monumentos:
                        monumentos.append(nombre)
    finally:
        driver.quit()
    salida = [f"\nMONUMENTOS EN {capital.upper()}"] + [f"{i}. {m}" for i, m in enumerate(monumentos, 1)]
    return "\n".join(salida)

def consultar_meteorologia(capital, fecha_ini, fecha_fin):
    try:
        fecha_ini_api = datetime.strptime(fecha_ini, "%d/%m/%Y").strftime("%Y-%m-%d")
        fecha_fin_api = datetime.strptime(fecha_fin, "%d/%m/%Y").strftime("%Y-%m-%d")
        resp_geo = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": capital, "count": 1, "language": "es"})
        datos_geo = resp_geo.json()
        if "results" not in datos_geo:
            return f"No se encontraron coordenadas para '{capital}'."
        lat, lon = datos_geo["results"][0]["latitude"], datos_geo["results"][0]["longitude"]
        resp_meteo = requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": lat, "longitude": lon, "start_date": fecha_ini_api, "end_date": fecha_fin_api,
            "daily": "temperature_2m_max,temperature_2m_min", "timezone": "auto"
        })
        if resp_meteo.status_code == 400:
            return f"Error en fechas: {resp_meteo.json().get('reason', 'Fuera de rango (máx. 16 días vista)')}"
        datos = resp_meteo.json()
        salida = [f"\nPrevisión para {capital.capitalize()}:"]
        for i, f in enumerate(datos["daily"]["time"]):
            salida.append(f"- {f}: Max {datos['daily']['temperature_2m_max'][i]}ºC, Min {datos['daily']['temperature_2m_min'][i]}ºC")
        return "\n".join(salida)
    except Exception as e:
        return f"Error meteorológico: {e}"

def buscar_restaurantes(capital):
    capital_norm = normalizar(capital)
    driver = webdriver.Chrome()
    driver.maximize_window()
    driver.get("https://www.google.com/maps")
    wait = WebDriverWait(driver, 15)
    restaurantes_verificados = []

    try:
        # 1. Aceptar pantalla de consentimiento de Google si aparece
        try:
            btn_cookies = wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//form//button[contains(., 'Aceptar todo') or contains(., 'Accept all')] | //button[@aria-label='Aceptar todo']")
                )
            )
            driver.execute_script("arguments[0].click();", btn_cookies)
            time.sleep(1.5)
        except Exception:
            pass

        # 2. Buscar 'Restaurantes en <capital>' en Google Maps
        input_busqueda = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "input#searchboxinput, input[name='q']"))
        )
        driver.execute_script("arguments[0].click();", input_busqueda)
        input_busqueda.clear()
        input_busqueda.send_keys(f"Restaurantes en {capital}")
        time.sleep(1)
        input_busqueda.send_keys(Keys.ENTER)

        time.sleep(3)

        # 3. Hacer scroll y extraer nombre, estado (Abierto/Cerrado) y horario habitual
        panel_resultados = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='feed']"))
        )

        intentos_sin_cambios = 0

        while len(restaurantes_verificados) < 50:
            cantidad_previa = len(restaurantes_verificados)
            bloques = driver.find_elements(By.CSS_SELECTOR, "div[role='feed'] > div")

            for bloque in bloques:
                try:
                    texto_bloque = bloque.text
                    if not texto_bloque or "Patrocinado" in texto_bloque or "Sponsored" in texto_bloque:
                        continue

                    nombre = bloque.find_element(By.CSS_SELECTOR, "div.qBF1Pd").text.strip()
                    texto_norm = normalizar(texto_bloque)
                    enlace = bloque.find_element(By.CSS_SELECTOR, "a.hfpxzc").get_attribute("href") or ""
                    enlace_norm = normalizar(enlace)

                    if nombre and not any(r["nombre"] == nombre for r in restaurantes_verificados):
                        if capital_norm in texto_norm or capital_norm in enlace_norm or " · " in texto_bloque:
                            estado = "No disponible"
                            horario_habitual = "Horario no especificado"

                            for linea in texto_bloque.split("\n"):
                                linea_limpia = linea.strip()
                                linea_lower = linea_limpia.lower()

                                if "reservar" in linea_lower or "mesa" in linea_lower:
                                    continue

                                if any(palabra in linea_lower for palabra in ("abierto", "cerrado", "open", "closed", "abre a las", "cierra a las")):
                                    if "abierto" in linea_lower or "open" in linea_lower:
                                        estado = "Abierto"
                                    elif "cerrado" in linea_lower or "closed" in linea_lower or "abre a las" in linea_lower:
                                        estado = "Cerrado"

                                    if "⋅" in linea_limpia:
                                        partes = [p.strip() for p in linea_limpia.split("⋅") if p.strip()]
                                        horario_habitual = partes[1] if len(partes) > 1 else linea_limpia
                                    else:
                                        horario_habitual = linea_limpia
                                    break

                            restaurantes_verificados.append({
                                "nombre": nombre,
                                "estado": estado,
                                "horario": horario_habitual
                            })

                            if len(restaurantes_verificados) == 50:
                                break
                except Exception:
                    continue

            if len(restaurantes_verificados) >= 50:
                break

            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", panel_resultados)
            time.sleep(2.5)

            if len(restaurantes_verificados) == cantidad_previa:
                intentos_sin_cambios += 1
            else:
                intentos_sin_cambios = 0

            if "Has llegado al final de la lista" in driver.page_source or intentos_sin_cambios >= 6:
                break

    finally:
        driver.quit()

    salida = [
        f"\n=======================================================================",
        f"  RESTAURANTES EN {capital.upper()} ({len(restaurantes_verificados[:50])})",
        f"======================================================================="
    ]
    for i, r in enumerate(restaurantes_verificados[:50], 1):
        salida.append(f"{i:02d}. {r['nombre']} | Estado: {r['estado']} | Horario: {r['horario']}")

    return "\n".join(salida)

serverPort = 12000
serverSocket = socket(AF_INET, SOCK_DGRAM)
serverSocket.bind(('', serverPort))
print('El servidor UDP está listo para recibir peticiones en el puerto', serverPort)

while True:
    message, clientAddress = serverSocket.recvfrom(2048)
    print(f'Petición recibida desde {clientAddress}')
    try:
        peticion = json.loads(message.decode('utf-8'))
        opcion = peticion.get('opcion')
        capital = peticion.get('capital')
        f_ini = peticion.get('fecha_ini', '')
        f_fin = peticion.get('fecha_fin', '')

        if opcion == '0':
            resultado = 'Servidor UDP apagado correctamente.'
            serverSocket.sendto(resultado.encode('utf-8'), clientAddress)
            print('Orden de apagado recibida. Cerrando el servidor...')
            break
        elif opcion == '1':
            resultado = buscar_alojamiento(capital, f_ini, f_fin)
        elif opcion == '2':
            resultado = consultar_eventos(capital, f_ini, f_fin)
        elif opcion == '3':
            resultado = obtener_transporte(capital)
        elif opcion == '4':
            resultado = buscar_monumentos(capital)
        elif opcion == '5':
            resultado = consultar_meteorologia(capital, f_ini, f_fin)
        elif opcion == '6':
            resultado = buscar_restaurantes(capital)
        else:
            resultado = 'Opción no válida.'
    except Exception as e:
        resultado = f'Error en el servidor: {e}'

    serverSocket.sendto(resultado.encode('utf-8')[:60000], clientAddress)

serverSocket.close()




#& 'C:\Users\aaron\anaconda3\python.exe' "c:/Users/aaron/Desktop/2 GCD/ATD/servidor.py"