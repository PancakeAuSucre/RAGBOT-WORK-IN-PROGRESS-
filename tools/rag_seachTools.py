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



import numpy as np
import httpx
import json
from llm_api import llm_from_tools, get_llm_generation, SYNTHESIS_SYSTEM_PROMPT, POLLINATIONS_URL, HEADERS



def searcher(context_mgr, searchSubject: str):



    generation_prompt = f"""L'utilisateur aimerai que tu fasse une recherche sur ce sujet {searchSubject}. 
                            Renvoie un résultat intelligible et condensé de l'information. 
                            Fait un cours résumé sans perdre l'information.
                        """

    messages = [
        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
        {"role": "user", "content": generation_prompt} # Le prompt contient TOUT
    ]
    
    payload = {
        "model": "gemini-search", # On garde le bon modèle
        "messages": messages
    }
    
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(POLLINATIONS_URL, json=payload, headers=HEADERS)
            response.raise_for_status() 
            print("REQUETE API (Génération) STATUS: ", response.status_code)
            
            data = response.json()
            final_text = data["choices"][0]["message"]
            if final_text is None:
                return "Le LLM n'a pas pu générer de réponse."
            final_text = get_llm_generation(generation_prompt)

        







    except httpx.HTTPStatusError as e:
        print(f"Erreur API LLM (Génération): {e.response.text}")
        return f"Erreur de génération : {e.response.text}"
    except Exception as e:
        print(f"Erreur de connexion (Génération): {e}")
        return f"Erreur de génération : {e}"





def search_web(context_mgr, query: str):
    """
    Outil intelligent : Appelle l'agent 'gemini-search' pour obtenir des infos web.
    """
    print(f"[Agent Log] (Outil Web) Appel de gemini-search pour: '{query}'")
    
    # On n'envoie PAS un prompt. On envoie la requête brute.
    # gemini-search est un agent, pas un générateur.
    messages = [
        {"role": "user", "content": query}
    ]
    
    payload = {
        "model": "gemini-search", # On utilise l'agent de recherche
        "messages": messages
        # Pas de 'tools'
    }
    
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(POLLINATIONS_URL, json=payload, headers=HEADERS)
            response.raise_for_status() 
            print("REQUETE API (Outil Web) STATUS: ", response.status_code)
            
            data = response.json()
            # On extrait la réponse textuelle
            final_text = data["choices"][0]["message"]
            
            
            if final_text is None:
                return "L'agent de recherche n'a rien trouvé."

                

            return final_text # On renvoie SEULEMENT la string
            
    except httpx.HTTPStatusError as e:
        print(f"Erreur API LLM (Outil Web): {e.response.text}")
        return f"Erreur lors de la recherche : {e.response.text}"
    except Exception as e:
        print(f"Erreur de connexion (Outil Web): {e}")
        return f"Erreur de connexion : {e}"    