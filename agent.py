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




import json
import httpx
import os
import subprocess
import time

from wrappers.tts_wrapper import speak 

from tools.rag_memoryTools import add_memory, query_local_memory, db, _internal_add_memory
from tools.rag_security import safe_execute_command 

from llm_api import get_llm_decision, SYSTEM_PROMPT 
from tools.memoryManaging import ContextManager
from tools.toolsDefinitions import TOOL_DEFINITIONS, TOOL_MAP



print("RAG-Bot (Micro-Orchestrateur v2) est prêt.")
print("Système: Pollinations.ai (Cloud) | Mémoire: sqlite-vec (Local)")
print("Dépendances : httpx, pydantic. (Pas de numpy/pandas)")

def run_agent_turn(user_prompt: str, context_mgr):


    #premier appel et qui oriente vers un outil/conversation générale
    llm_response = get_llm_decision(
        user_prompt=user_prompt,
        tool_definitions=TOOL_DEFINITIONS,  
        context_mgr=context_mgr
    )

    if not llm_response:
        return "Erreur: Impossible de contacter l'API du LLM."




    #Récupère le message de l'IA
    try:
        message = llm_response["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as e:
        print(f"Erreur: Réponse LLM inattendue: {llm_response}")
        return f"Erreur de parsing de la réponse LLM: {e}"
        



    #Si on appelle un outil
    if message.get("tool_calls"):
        
                
        tool_call = message["tool_calls"][0]
        tool_name = tool_call["function"]["name"]
        
        try:
            tool_args_str = tool_call["function"]["arguments"]
            tool_args = json.loads(tool_args_str)

        except json.JSONDecodeError:
            print(f"Erreur: Le LLM a renvoyé des arguments JSON mal formés: {tool_args_str}")
            return f"Erreur: Le LLM a renvoyé des arguments JSON mal formés: {tool_args_str}"


        if tool_name not in TOOL_MAP:
            print(f"Erreur: Le LLM a demandé un outil inconnu: {tool_name}")
            return f"Erreur: Le LLM a demandé un outil inconnu: {tool_name}"



        print(f"[Agent Log] Exécution de l'outil local: {tool_name}({tool_args_str})")
        





        #Appel de l'outil et réponse de l'outil
        selected_tool_func = TOOL_MAP[tool_name]
        try:
            final_response_text = selected_tool_func(context_mgr, **tool_args)


        except Exception as e:
            print(f"[Agent Log] ÉCHEC VALIDATION/EXÉCUTION: {e}")
            final_response_text = f"Erreur lors de l'exécution de l'outil: {str(e)}"



        print(f"[Agent Log] Résultat de l'outil: {final_response_text}")




    #Si on est dans une conversation générale (pas un outil)
    else:
        print("[Agent Log] Conversation générale. Pas d'outil requis.")
        final_response_text = message.get("content", "J'ai bien reçu votre message mais je n'ai pas de réponse à formuler.")
        


    context_mgr.update_context(user_prompt, final_response_text)



    #speak(final_response_text)
    print(f"\n[RAG-Bot] -> {final_response_text}")
    return final_response_text













# --- Boucle Principale de Test ---
if __name__ == "__main__":

    try:
        while True:
            prompt = input("Entrez votre requête: ")
            if prompt.lower() in ["exit", "quit"]:
                break
            run_agent_turn(prompt)
    except KeyboardInterrupt:
        print("\nArrêt du RAG-Bot.")
    except Exception as e:
        print(f"\nERREUR INATTENDUE NON GÉRÉE: {e}")
    finally:


        db.close() 
        print("Connexion SQLite fermée.")
