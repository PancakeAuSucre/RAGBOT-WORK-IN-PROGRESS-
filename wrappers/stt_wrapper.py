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



import pyaudio
import wave
import subprocess
import os
import json

# --- Configuration des Chemins Français (Inchangé) ---
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_BASE_DIR = os.path.join(PROJECT_DIR, "models/stt")

HMM_PATH = os.path.join(MODEL_BASE_DIR, "cmusphinx-fr-ptm-5.2")
LM_PATH = os.path.join(MODEL_BASE_DIR, "fr-small.lm.bin")
DICT_PATH = os.path.join(MODEL_BASE_DIR, "fr.dict")
# --- CORRECTION ---
PS_BIN = "pocketsphinx" # Le nom correct du binaire
# ------------------

# --- Configuration d'Enregistrement (Inchangé) ---
CHUNK = 1024 
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000 
RECORD_SECONDS = 5
WAVE_OUTPUT_FILENAME = "mic_input.wav"


def transcribe_audio_to_text():
    
    # --- 1. Enregistrement Local (PyAudio Corrigé) ---
    if os.path.exists(WAVE_OUTPUT_FILENAME):
        os.remove(WAVE_OUTPUT_FILENAME)

    p = pyaudio.PyAudio()

    # Le bug 'exception_on_overflow' est résolu en supprimant l'argument
    stream = p.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK)

    print("🎙️ Enregistrement en cours... (Parle maintenant pendant 5s)")

    frames = []
    for i in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
        data = stream.read(CHUNK) 
        frames.append(data)

    print("Arrêt de l'enregistrement. ✅")

    stream.stop_stream()
    stream.close()
    p.terminate()

    # Écrit le fichier WAV
    wf = wave.open(WAVE_OUTPUT_FILENAME, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(p.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b''.join(frames))
    wf.close()
    
    # --- 2. Transcription Locale (via subprocess - CORRIGÉE) ---
    print("🧠 Transcription en cours (Modèle Français)...")
    
    ps_command = [
        PS_BIN,
        "single", # On utilise le mode 'single' pour l'analyse de fichier
        WAVE_OUTPUT_FILENAME,
        "-samprate", str(RATE),
        "-hmm", HMM_PATH,
        "-lm", LM_PATH,
        "-dict", DICT_PATH,
    ]
    
    transcribed_text = "Échec de la transcription."
    
    try:
        result = subprocess.run(ps_command, capture_output=True, text=True, check=True)
        
        # PocketSphinx imprime les résultats sur stderr; on cherche le résultat final
        raw_output_line = ""
        for line in result.stdout.splitlines():
             # La ligne qui contient la sortie JSON/Hypothèse
             if line.strip().startswith('{'):
                 raw_output_line = line.strip()
                 break
        
        if raw_output_line:
            # Tente de parser la ligne JSON pour obtenir la clé 't' (texte)
            try:
                data = json.loads(raw_output_line)
                # Le texte est souvent dans 't' du premier mot
                raw_text = data.get('w', [{}])[0].get('t', '')
            except json.JSONDecodeError:
                # Si ce n'est pas du JSON, on utilise la sortie brute (qui est le texte final)
                # Cette méthode est plus fiable pour Pocketsphinx compilé
                raw_text = result.stdout.splitlines()[-1].strip().split('(')[0].strip()
        else:
             return "Je n'ai pas pu reconnaître de mot."

        # --- NETTOYAGE FINAL ---
        cleaned_text = raw_text.replace('<s>', '').replace('</s>', '').replace('<sil>', '').strip()
        
        if cleaned_text:
            final_text = cleaned_text[0].upper() + cleaned_text[1:]
            if not final_text.endswith(('.', '?', '!')):
                final_text += "."
            return final_text
        else:
            return "Je n'ai pas pu reconnaître de mot."

        
    except FileNotFoundError:
        return "Erreur STT: 'pocketsphinx' n'est pas trouvé. Est-il dans votre PATH ?"
    except subprocess.CalledProcessError as e:
        return f"Erreur de transcription: {e.stderr}"
    finally:
        # Nettoyage
        if os.path.exists(WAVE_OUTPUT_FILENAME):
            os.remove(WAVE_OUTPUT_FILENAME)


if __name__ == '__main__':
    # Lance la transcription et affiche le résultat
    try:
        text = transcribe_audio_to_text()
        print("\n--- Résultat Final ---")
        print(f"🎤 VOUS AVEZ DIT : {text}")
        print("----------------------")
    except Exception as e:
        print(f"\nUne erreur fatale s'est produite (Vérifiez les dépendances PyAudio/PortAudio) : {e}")
