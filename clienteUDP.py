from socket import *
import json
import unicodedata

CAPITALES_EUROPEAS = {
    "madrid", "paris", "roma", "berlin", "lisboa", "londres", "london",
    "amsterdam", "bruselas", "viena", "wien", "atenas", "dublin",
    "estocolmo", "copenhague", "oslo", "helsinki", "praga", "varsovia",
    "budapest", "bucarest", "sofia", "zagreb", "belgrado", "bratislava",
    "liubliana", "berna", "luxemburgo", "monaco", "andorra la vella",
    "reikiavik", "tallin", "riga", "vilna", "la valeta", "nicosia",
    "tirana", "skopie", "podgorica", "sarajevo", "chisinau", "kiev",
    "kyiv", "minsk", "san marino", "vaduz", "ciudad del vaticano", "vaticano"
}

def normalizar(texto):
    texto = texto.strip().lower()
    return ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')

serverName = 'localhost'
serverPort = 12000

while True:
    capital = input("Introduce el nombre de una capital europea (ej. París, Roma, Madrid, Berlín): ").strip()
    if normalizar(capital) in CAPITALES_EUROPEAS:
        break
    print(f"✗ '{capital}' no es una capital europea. Inténtalo de nuevo.\n")

while True:
    print(f"\n¿Qué quieres consultar sobre {capital.capitalize()}?")
    print("1. Alojamiento")
    print("2. Eventos")
    print("3. Transporte")
    print("4. Monumentos y lugares de interés")
    print("5. Meteorología")
    print("6. Restaurantes")
    print("7. Cambiar de capital europea")
    print("0. Salir")

    opcion = input("Elige una opción: ").strip()

    if opcion == "0":
        clientSocket = socket(AF_INET, SOCK_DGRAM)
        clientSocket.settimeout(5.0)
        try:
            mensaje = json.dumps({"opcion": "0"})
            clientSocket.sendto(mensaje.encode('utf-8'), (serverName, serverPort))
            respuesta, _ = clientSocket.recvfrom(2048)
            print(respuesta.decode('utf-8'))
        except Exception:
            pass
        finally:
            clientSocket.close()
        break

    if opcion == "7":
        while True:
            nueva_capital = input("\nIntroduce el nombre de la nueva capital europea (ej. París, Roma, Madrid, Berlín): ").strip()
            if normalizar(nueva_capital) in CAPITALES_EUROPEAS:
                capital = nueva_capital
                print(f"✓ Capital cambiada a {capital.capitalize()}.")
                break
            print(f"✗ '{nueva_capital}' no es una capital europea. Inténtalo de nuevo.")
        continue

    if opcion not in {"1", "2", "3", "4", "5", "6"}:
        print("Opción no válida.")
        continue

    peticion = {"opcion": opcion, "capital": capital}

    if opcion in {"1", "2", "5"}:
        peticion["fecha_ini"] = input("Introduce la fecha de inicio/entrada (DD/MM/AAAA): ").strip()
        peticion["fecha_fin"] = input("Introduce la fecha de fin/salida (DD/MM/AAAA): ").strip()

    clientSocket = socket(AF_INET, SOCK_DGRAM)
    clientSocket.settimeout(120.0)

    try:
        mensaje = json.dumps(peticion)
        clientSocket.sendto(mensaje.encode('utf-8'), (serverName, serverPort))

        print("Esperando respuesta del servidor...")
        modifiedMessage, serverAddress = clientSocket.recvfrom(65535)
        print(modifiedMessage.decode('utf-8'))
    except timeout:
        print("Tiempo de espera agotado: el servidor tardó más de 120s en responder.")
    except ConnectionResetError:
        print("Error: No hay ningún servidor UDP encendido en el puerto 12000. Arranca primero el servidor.")
    finally:
        clientSocket.close()




#& 'C:\Users\aaron\anaconda3\python.exe' "c:/Users/aaron/Desktop/2 GCD/ATD/clienteUDP.py"