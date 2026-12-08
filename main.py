
# ============================================================
#                    NIGHT-WARE
#                 OSINT MULTITOOL
#                    VERSION 6.0
# ============================================================

import os
import sys
import re
import json
import socket
import hashlib
import ipaddress
import platform
import urllib.parse
import urllib.request
from pathlib import Path
from datetime import datetime

# ---------------- CONFIGURATION ----------------

NAME = "NIGHT-WARE"
VERSION = "6.0"

BASE = Path(__file__).resolve().parent
DATA = BASE / "NIGHTWARE_DATA"
NOTES = DATA / "notes"
HISTORY = DATA / "history.json"

DATA.mkdir(exist_ok=True)
NOTES.mkdir(exist_ok=True)

RESET = "\033[0m"
YELLOW = "\033[93m"
ORANGE = "\033[38;5;208m"
GREEN = "\033[92m"
CYAN = "\033[96m"
BLUE = "\033[94m"
RED = "\033[91m"
WHITE = "\033[97m"
GREY = "\033[90m"

# ---------------- AFFICHAGE ----------------

def clear():
    os.system("cls" if os.name == "nt" else "clear")


def line():
    print(YELLOW + "═" * 65 + RESET)


def title(text):
    line()
    print(YELLOW + "  " + text + RESET)
    line()


def pause():
    input(GREY + "\nAppuie sur ENTRÉE pour continuer..." + RESET)


def banner():
    clear()

    print(ORANGE + r"""
 _   _ ___ ____ _   _ _____   _    _   _    _    ____  _____
| \ | |_ _/ ___| | | |_   _| / \  | \ | |  / \  |  _ \| ____|
|  \| || | |  _| |_| | | |  / _ \ |  \| | / _ \ | |_) |  _|
| |\  || | |_| |  _  | | | / ___ \| |\  |/ ___ \|  _ <| |___
|_| \_|___\____|_| |_| |_|/_/   \_\_| \_/_/   \_\_| \_\_____|
""" + RESET)

    print(CYAN + "             PUBLIC OSINT MULTITOOL" + RESET)
    print(GREY + "                 VERSION " + VERSION + RESET)
    print(GREEN + "\n             [ SYSTEM CONNECTED ]" + RESET)
    line()


# ---------------- HISTORIQUE ----------------

def history_add(command):
    records = []

    if HISTORY.exists():
        try:
            records = json.loads(
                HISTORY.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            records = []

    records.append({
        "date": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "command": command
    })

    HISTORY.write_text(
        json.dumps(records[-300:], indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def history_show():
    title("HISTORIQUE")

    if not HISTORY.exists():
        print(GREY + "Aucun historique." + RESET)
        return

    try:
        records = json.loads(
            HISTORY.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError):
        print(RED + "Historique illisible." + RESET)
        return

    for item in records[-30:]:
        print(
            GREEN + item.get("date", "") + RESET,
            WHITE + item.get("command", "") + RESET
        )


# ---------------- VALIDATION ----------------

def valid_domain(domain):
    if not domain or len(domain) > 253:
        return False

    pattern = (
        r"^(?=.{1,253}$)"
        r"[a-zA-Z0-9-]+"
        r"(\.[a-zA-Z0-9-]+)*"
        r"\.[a-zA-Z]{2,}$"
    )

    return re.fullmatch(pattern, domain) is not None


def get_public_ip(value):
    address = ipaddress.ip_address(value)

    if not address.is_global:
        raise ValueError("Adresse non publique.")

    return address


# ============================================================
#                    MODULE 01 : IP
# ============================================================

def ip_menu():
    while True:
        clear()
        banner()
        title("IP INTELLIGENCE")

        print(" [1] Informations IP publique")
        print(" [2] Reverse DNS")
        print(" [3] Vérifier une adresse IP")
        print(" [0] Retour")

        choice = input(YELLOW + "\nNIGHT-WARE/IP $ " + RESET)

        if choice == "0":
            return

        if choice not in ("1", "2", "3"):
            print(RED + "Choix invalide." + RESET)
            pause()
            continue

        value = input("Adresse IP : ").strip()

        try:
            address = get_public_ip(value)

            print(GREEN + "\nIP valide et publique." + RESET)
            print("Adresse :", address)
            print("Version :", address.version)

            if choice == "2":
                try:
                    hostname = socket.gethostbyaddr(str(address))[0]
                    print("Reverse DNS :", hostname)
                except (socket.herror, OSError):
                    print("Reverse DNS indisponible.")

            print(
                GREY
                + "\nUne IP publique ne permet pas d'identifier"
                + "\nune personne ni son adresse personnelle."
                + RESET
            )

        except ValueError as error:
            print(RED + str(error) + RESET)

        pause()


# ============================================================
#                  MODULE 02 : DOMAIN
# ============================================================

def domain_menu():
    while True:
        clear()
        banner()
        title("DOMAIN INTELLIGENCE")

        print(" [1] Résolution DNS")
        print(" [2] Informations du domaine")
        print(" [3] RDAP public")
        print(" [0] Retour")

        choice = input(YELLOW + "\nNIGHT-WARE/DOMAIN $ " + RESET)

        if choice == "0":
            return

        domain = input("Domaine : ").strip().lower()

        if not valid_domain(domain):
            print(RED + "Domaine invalide." + RESET)
            pause()
            continue

        if choice in ("1", "2"):
            try:
                results = socket.getaddrinfo(domain, None)

                addresses = sorted({
                    result[4][0] for result in results
                })

                print(GREEN + "\nRÉSOLUTION DNS" + RESET)

                for address in addresses:
                    print(" -", address)

                print("Nom canonique :", socket.getfqdn(domain))

            except socket.gaierror:
                print(RED + "Résolution impossible." + RESET)

        elif choice == "3":
            try:
                url = "https://rdap.org/domain/" + domain

                request = urllib.request.Request(
                    url,
                    headers={"User-Agent": "NIGHT-WARE/6.0"}
                )

                with urllib.request.urlopen(
                    request,
                    timeout=12
                ) as response:
                    data = json.loads(
                        response.read().decode("utf-8")
                    )

                print(GREEN + "\nRDAP PUBLIC" + RESET)
                print("Domaine :", data.get("ldhName", domain))
                print("Handle :", data.get("handle", "inconnu"))

                print("\nSTATUTS :")
                for status in data.get("status", []):
                    print(" -", status)

                print("\nNAMESERVERS :")
                for server in data.get("nameservers", []):
                    print(" -", server.get("ldhName", "inconnu"))

            except Exception as error:
                print(RED + "RDAP indisponible :" + str(error) + RESET)

        else:
            print(RED + "Choix invalide." + RESET)

        pause()


# ============================================================
#                 MODULE 03 : DISCORD
# ============================================================

def discord_menu():
    while True:
        clear()
        banner()
        title("DISCORD PUBLIC TOOLS")

        print(" [1] Ouvrir le site officiel")
        print(" [2] Vérifier un lien d'invitation")
        print(" [3] Informations de sécurité")
        print(" [0] Retour")

        choice = input(YELLOW + "\nNIGHT-WARE/DISCORD $ " + RESET)

        if choice == "0":
            return

        if choice == "1":
            import webbrowser
            webbrowser.open("https://discord.com")
            print(GREEN + "Site officiel ouvert." + RESET)

        elif choice == "2":
            link = input("Lien public : ").strip()

            parsed = urllib.parse.urlparse(link)

            if parsed.scheme not in ("https", "http"):
                print(RED + "Lien invalide." + RESET)
            elif parsed.hostname not in (
                "discord.gg",
                "discord.com",
                "www.discord.com"
            ):
                print(RED + "Ce n'est pas un domaine Discord reconnu." + RESET)
            else:
                print(GREEN + "Domaine Discord reconnu." + RESET)
                print("Lien :", link)
                print("Vérifie toujours la destination avant de l'ouvrir.")

        elif choice == "3":
            print(GREEN + "CONSEILS DE SÉCURITÉ" + RESET)
            print("- Ne partage jamais ton mot de passe.")
            print("- Active l'authentification à deux facteurs.")
            print("- Vérifie les liens avant de les ouvrir.")
            print("- Ne partage jamais un token de compte.")

        else:
            print(RED + "Choix invalide." + RESET)

        pause()


# ============================================================
#                 MODULE 04 : SNAPCHAT
# ============================================================

def snapchat_menu():
    while True:
        clear()
        banner()
        title("SNAPCHAT PUBLIC TOOLS")

        print(" [1] Ouvrir le site officiel")
        print(" [2] Centre d'assistance")
        print(" [3] Conseils de sécurité")
        print(" [0] Retour")

        choice = input(YELLOW + "\nNIGHT-WARE/SNAP $ " + RESET)

        if choice == "0":
            return

        elif choice == "1":
            import webbrowser
            webbrowser.open("https://www.snapchat.com")
            print(GREEN + "Site officiel ouvert." + RESET)

        elif choice == "2":
            import webbrowser
            webbrowser.open("https://help.snapchat.com")
            print(GREEN + "Centre d'assistance ouvert." + RESET)

        elif choice == "3":
            print(GREEN + "SÉCURITÉ SNAPCHAT" + RESET)
            print("- Vérifie les paramètres de confidentialité.")
            print("- N'accepte pas les liens suspects.")
            print("- Protège tes identifiants.")
            print("- Ne partage pas de codes de connexion.")

        else:
            print(RED + "Choix invalide." + RESET)

        pause()


# ============================================================
#                  MODULE 05 : HASH
# ============================================================

def hash_menu():
    clear()
    banner()
    title("HASH TOOLS")

    text = input("Texte à analyser : ")

    encoded = text.encode("utf-8")

    print("\nSHA-256 :")
    print(hashlib.sha256(encoded).hexdigest())

    print("\nSHA-512 :")
    print(hashlib.sha512(encoded).hexdigest())

    pause()


# ============================================================
#                  MODULE 06 : SYSTEM
# ============================================================

def system_menu():
    clear()
    banner()
    title("SYSTEM INFORMATION")

    print("Système :", platform.system())
    print("Version :", platform.version())
    print("Architecture :", platform.machine())
    print("Python :", platform.python_version())
    print("Machine :", platform.node())
    print("Date :", datetime.now().strftime("%d/%m/%Y"))
    print("Heure :", datetime.now().strftime("%H:%M:%S"))

    pause()


# ============================================================
#                   MODULE 07 : NOTES
# ============================================================

def notes_menu():
    while True:
        clear()
        banner()
        title("LOCAL NOTES")

        print(" [1] Ajouter une note")
        print(" [2] Lister les notes")
        print(" [3] Lire une note")
        print(" [4] Supprimer une note")
        print(" [0] Retour")

        choice = input(YELLOW + "\nNIGHT-WARE/NOTES $ " + RESET)

        if choice == "0":
            return

        if choice == "1":
            name = input("Nom : ").strip()

            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", name):
                print(RED + "Nom invalide." + RESET)
                pause()
                continue

            content = input("Texte : ")

            path = NOTES / (name + ".txt")

            with path.open("a", encoding="utf-8") as file:
                file.write(content + "\n")

            print(GREEN + "Note enregistrée." + RESET)

        elif choice == "2":
            print(GREEN + "NOTES DISPONIBLES" + RESET)

            for item in sorted(NOTES.glob("*.txt")):
                print(" -", item.stem)

        elif choice == "3":
            name = input("Nom : ").strip()

            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", name):
                print(RED + "Nom invalide." + RESET)
                pause()
                continue

            path = NOTES / (name + ".txt")

            if path.exists():
                print(path.read_text(encoding="utf-8"))
            else:
                print(RED + "Note introuvable." + RESET)

        elif choice == "4":
            name = input("Nom : ").strip()

            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", name):
                print(RED + "Nom invalide." + RESET)
                pause()
                continue

            path = NOTES / (name + ".txt")

            if path.exists():
                path.unlink()
                print(GREEN + "Note supprimée." + RESET)
            else:
                print(RED + "Note introuvable." + RESET)

        else:
            print(RED + "Choix invalide." + RESET)

        pause()


# ============================================================
#                    MENU PRINCIPAL
# ==============================================================

def main():
    while True:
        banner()
        title("MAIN MENU")

        print(" [01] IP INTELLIGENCE")
        print(" [02] DOMAIN INTELLIGENCE")
        print(" [03] DISCORD TOOLS")
        print(" [04] SNAPCHAT TOOLS")
        print(" [05] HASH TOOLS")
        print(" [06] SYSTEM INFORMATION")
        print(" [07] LOCAL NOTES")
        print(" [08] COMMAND HISTORY")
        print(" [00] EXIT")

        choice = input(
            GREEN + "\nNIGHT-WARE $ " + RESET
        ).strip()

        history_add("menu " + choice)

        if choice == "01":
            ip_menu()

        elif choice == "02":
            domain_menu()

        elif choice == "03":
            discord_menu()

        elif choice == "04":
            snapchat_menu()

        elif choice == "05":
            hash_menu()

        elif choice == "06":
            system_menu()

        elif choice == "07":
            notes_menu()

        elif choice == "08":
            clear()
            banner()
            history_show()
            pause()

        elif choice == "00":
            clear()
            print(GREEN + "NIGHT-WARE TERMINATED." + RESET)
            break

        else:
            print(RED + "Choix invalide." + RESET)
            pause()


# ============================================================
#                       START
# ==============================================================

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nNIGHT-WARE arrêté.")
