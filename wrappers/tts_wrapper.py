# Copyright (C) 2025 PancakeAuSucre
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.



import requests
import subprocess
import os

# --- CONFIGURATION ---
RPI_API_URL = "http://192.168.0.100:6060/synthesize"
OUTPUT_FILE = "current_speech.wav"
PLAYER_BIN = "paplay"  # Tu peux aussi utiliser "aplay"

def generate_audio(text: str) -> bool:
    """
    Envoie le texte au RPi et sauvegarde le WAV reçu sur le disque.
    Retourne True si succès, False sinon.
    """
    try:
        print(f"[TTS] Génération distante : '{text[:30]}...'")
        
        # On fait la requête POST
        response = requests.post(RPI_API_URL, params={"text": text}, timeout=10)
        
        if response.status_code == 200:
            # On écrit le fichier binaire sur le disque
            with open(OUTPUT_FILE, "wb") as f:
                f.write(response.content)
            return True
        else:
            print(f"[Erreur] RPi a répondu : {response.status_code} - {response.text}")
            return False

    except requests.exceptions.ConnectionError:
        print(f"[Erreur] Impossible de connecter au RPi sur {RPI_API_URL}")
        return False
    except Exception as e:
        print(f"[Erreur] Exception lors de la génération : {e}")
        return False

def play_audio():
    """
    Joue le fichier audio présent sur le disque avec paplay.
    """
    if not os.path.exists(OUTPUT_FILE):
        print("[Erreur] Aucun fichier audio à lire.")
        return

    try:
        # Lancement de la commande (bloquante le temps de la lecture)
        # On utilise paplay direct sur le fichier
        cmd = [PLAYER_BIN, OUTPUT_FILE]
        
        # subprocess.run attend la fin du processus (donc la fin du son)
        subprocess.run(cmd, check=True)

    except FileNotFoundError:
        print(f"[Erreur] Le lecteur '{PLAYER_BIN}' n'est pas installé.")
    except subprocess.CalledProcessError as e:
        print(f"[Erreur] Erreur lors de la lecture audio (Code {e.returncode}).")
'''
def speak(text_to_speak: str):
    """
    Fonction principale à appeler depuis Lavender.
    """
    # 1. On génère
    success = generate_audio(text_to_speak)
    
    # 2. Si c'est bon, on joue
    if success:
        play_audio()
        
        # Optionnel : Supprimer le fichier après lecture pour rester propre
        # os.remove(OUTPUT_FILE)
'''

import re


def clean_text_for_tts(text: str) -> str:
    """
    Nettoie le texte pour le TTS :
    - Remplace les puces de liste (- ) par des points (.) pour marquer une pause.
    - Conserve les traits d'union dans les mots (Qu'est-ce, peut-être).
    - Supprime le formatage Markdown (*, #).
    """
    
    # 1. Remplacer les tirets de liste (- ) par des points.
    # Regex : (^|\n) = Début de texte ou nouvelle ligne
    #         \s* = Espaces optionnels avant le tiret
    #         -      = Le tiret
    #         \s+    = UN ESPACE OU PLUS OBLIGATOIRE (C'est ça qui sauve "Qu'est-ce")
    text = re.sub(r'(^|\n)\s*-\s+', '. ', text)
    
    # 2. Supprimer les titres Markdown (## Titre) -> On met un point pour la pause
    text = re.sub(r'(^|\n)\s*#+\s+', '. ', text)

    # 3. Supprimer les astérisques de gras/italique (**mot**)
    text = text.replace('*', '')
    
    # 4. Aplatir les sauts de ligne (tout mettre sur une ligne pour le stream)
    text = text.replace('\n', ' ')
    
    # 5. Nettoyage final : 
    # - On évite les doubles points (..) si la phrase finissait déjà par un point
    text = re.sub(r'\.\.+', '.', text)
    # - On supprime les espaces multiples
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def speak(text_to_speak: str):
    """
    Lit l'audio en streaming direct depuis le RPi.
    Latence minimale.
    """

    text_to_speak = clean_text_for_tts(text_to_speak)
    print(f"[TTS] Streaming : '{text_to_speak[:30]}...'")

    try:
        # 1. Nettoyage préventif : On tue les anciens processus audio s'ils sont bloqués
        # Cela règle souvent le problème "ça ne marche juste pas" (device busy)
        subprocess.run(["pkill", "paplay"], stderr=subprocess.DEVNULL)

        # 2. Requete avec stream=True (CRUCIAL)
        # timeout=10 évite de bloquer indéfiniment si le RPi est planté
        with requests.post(RPI_API_URL, params={"text": text_to_speak}, stream=True, timeout=10) as response:
            
            if response.status_code != 200:
                print(f"[Erreur TTS] RPi status: {response.status_code}")
                return

            # 3. On ouvre le player en mode "écoute sur stdin"
            # On utilise 'aplay' ici car il est souvent plus robuste pour le piping que paplay
            # Si aplay ne marche pas chez toi, remets "paplay"
            player_process = subprocess.Popen(
                ["paplay"], 
                stdin=subprocess.PIPE,
                stderr=subprocess.DEVNULL # On cache les logs techniques du player
            )

            # 4. Boucle de lecture/écriture
            for chunk in response.iter_content(chunk_size=1024):
                if chunk:
                    try:
                        player_process.stdin.write(chunk)
                        player_process.stdin.flush()
                    except BrokenPipeError:
                        # Arrive si on coupe le son manuellement ou si paplay crash
                        break

            # 5. Fermeture propre
            if player_process.stdin:
                player_process.stdin.close()
            player_process.wait()

    except requests.exceptions.Timeout:
        print("[Erreur TTS] Le RPi est trop lent ou inaccessible (Timeout).")
    except Exception as e:
        print(f"[Erreur TTS] {e}")


# --- TEST ---
if __name__ == "__main__":
    speak("Test de séparation des commandes. Génération, puis lecture.")