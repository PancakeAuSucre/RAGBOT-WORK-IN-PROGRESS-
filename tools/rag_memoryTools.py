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



import sqlite3
import numpy as np
import datetime
import os

from llm_api import llm_from_tools, get_llm_generation
from systemPrompt import SYNTHESIS_SYSTEM_PROMPT


from dotenv import load_dotenv

load_dotenv()


try:
    from wrappers.embedding_wrapper import embed_text, DIMENSION
except ImportError as e:
    print("ERREUR FATALE : 'embedding_wrapper.py' n'est pas trouvé ou a échoué.")
    print(f"Erreur: {e}")
    exit(1)






EXTENSION_PATH = "./database/vec0.so"

db = sqlite3.connect(os.getenv("DB_PATH"))



try:
    db.enable_load_extension(True)
    db.load_extension(EXTENSION_PATH)
except sqlite3.OperationalError as e:
    print(f"ERREUR FATALE : Impossible de charger {EXTENSION_PATH}.")
    print(e)
    exit(1)
db.enable_load_extension(False)



version = db.execute("SELECT vec_version()").fetchone()





def init_db():
    print(f"sqlite-vec version: {version[0]}")
   
    #Mémoire long terme spécialisée
    db.execute(f"""
        CREATE VIRTUAL TABLE IF NOT EXISTS memory USING vec0(
            text_content TEXT,
            embedding FLOAT[{DIMENSION}]
        );
    """)


    #Historique de la conversation
    db.execute("""
        CREATE TABLE IF NOT EXISTS history_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            message TEXT,
            timestamp TEXT
        )
    """)

    #Correspondance embedding historique de la conversation
    db.execute(f"""
        CREATE VIRTUAL TABLE IF NOT EXISTS history_vec USING vec0(
            msg_id INTEGER,
            embedding FLOAT[{DIMENSION}]
        );
    """)

    #Mémoire L1 des résumés
    db.execute(f"""
        CREATE VIRTUAL TABLE IF NOT EXISTS L1 USING vec0(
            text_content TEXT,
            timestamp TEXT,
            embedding FLOAT[{DIMENSION}]
        );
    """)

    db.commit()
    
    print(f"Base de données et table virtuelle prêtes (Dimension: {DIMENSION}).")
    print("Moteur d'embedding local (libbert.so) initialisé.")







def safe_embed(text):
    if len(text) > 600:
            print(f"[Agent Log] Attention: Souvenir trop long ({len(text)} chars). Troncature à 600.")
            text = text[:600] + "..."


    return embed_text(text).astype(np.float32) 





def _internal_add_memory(text_chunk: str):
    """
    Fonction interne sécurisée.
    """
    try:
        
        embedding = safe_embed(text_chunk)


        db.execute(
            "INSERT INTO memory (text_content, embedding) VALUES (?, ?)",
            (text_chunk, embedding.tobytes())
        )

        db.commit()

        print("[Agent Log] (Interne) Souvenir inséré.")


    except Exception as e:
        print(f"[Agent Log] (Interne) ÉCHEC de l'insertion: {e}")






def add_memory(context_mgr, fact_to_remember: str = ""):
    """
    OUTIL AGENT : Appelé par le LLM.
    Utilise la fonction interne et renvoie une réponse formatée.
    """
    _internal_add_memory(fact_to_remember) # Appelle la fonction interne
    answer = "Je retiens bien ça pour le futur!"

    

    # Renvoie le tuple attendu par agent.py
    return answer







def query_local_memory(context_mgr, query: str, k: int = 3):
    

    print(f"[Agent Log] (Outil) Lancement embedding C++ pour: '{query}'")

    query_embedding = safe_embed(query)


    results = db.execute(f"""
        SELECT text_content, distance
        FROM memory WHERE embedding MATCH ? ORDER BY distance LIMIT ?
    """, (query_embedding.tobytes(), k))
    


    souvenirs = [row[0] for row in results.fetchall()]
    


    if not souvenirs:
        print("[Agent Log] (Outil) Aucun souvenir trouvé.")
        return "Je n'ai trouvé aucun souvenir pertinent dans ma mémoire."


    print("[Agent Log] (Outil) Souvenirs trouvés. Construction du prompt de synthèse (v12).")
    




    generation_prompt = f"""Voici la question de l'utilisateur:
                        "{query}"

                            Et voici les souvenirs les plus pertinents trouvés dans ma base de données (par ordre de pertinence):
                            ---
                            {souvenirs}
                            ---
                            
                            Ce sont des souvenirs enregistrés brut dans une base de donnée donc prend en compte ce ne sont pas forcément tes souvenirs. Par exemple un souvenir boisson préférée café à plus de chance d'appartenir a l'utilisateur.

                            Ta tâche : Réponds à la question de l'utilisateur de manière naturelle, en te basant *uniquement* sur les souvenirs fournis.
                            Ta Réponse:
                        """


    
    final_response = llm_from_tools(generation_prompt, SYNTHESIS_SYSTEM_PROMPT, context_mgr)

    return final_response








def saveConversationHistory(message, role):



    try:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor = db.execute(
            "INSERT INTO history_logs (role, message, timestamp) VALUES (?, ?, ?)",
            (role, message, now)
        )

        new_id = cursor.lastrowid 
        db.commit()

        #If message pertinent --> embedding (doesn't embed "ok", "parfait" ...)
        if len(message) > 15:
            
            embedding = safe_embed(message)
            
            db.execute(
                "INSERT INTO history_vec (msg_id, embedding) VALUES (?, ?)",
                (new_id, embedding.tobytes())
            )
            print("[History] Message vectorisé et indexé avec Numpy.")
            db.commit()



    except Exception as e:
        print(f"[Erreur] saveHistory: {e}")







def saveSummary(summary):

    try:

        embedding = safe_embed(summary)
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")



        db.execute(
            "INSERT INTO L1 (text_content, timestamp, embedding) VALUES (?, ?, ?)",
            (summary, now, embedding.tobytes())
        )

        db.commit()
        print("[Mémoire] Résumé L1 sauvegardé (Table unique).")



    except Exception as e:
        print(f"[Erreur] saveSummary: {e}")






def getConversationRelevant(current_message):
    """
    Retrouve le CONTEXTE (Texte) à partir de la recherche vectorielle.
    """

    pastMessages = ""
    summary = ""

    try:

        query_embedding = safe_embed(current_message)

        results_msgs = db.execute("""
            SELECT logs.role, logs.message
            FROM history_vec vec
            JOIN history_logs logs ON vec.msg_id = logs.id
            WHERE vec.embedding MATCH ? AND k = 3
            ORDER BY vec.distance 
        """, (query_embedding.tobytes(),)).fetchall()


        if results_msgs:
            for row in results_msgs:

                pastMessages += f"({row[0]}): {row[1]}\n"


        results_summary = db.execute("""
            SELECT text_content, timestamp
            FROM L1
            WHERE embedding MATCH ? AND k = 1
            ORDER BY distance 
        """, (query_embedding.tobytes(),)).fetchall()


        if results_summary:
            row = results_summary[0]
            summary = f"{row[0]}, ({row[1]})"

        return summary, pastMessages



    except Exception as e:
        print(f"[Erreur] getHybridContext: {e}")
        return "", ""





init_db()
