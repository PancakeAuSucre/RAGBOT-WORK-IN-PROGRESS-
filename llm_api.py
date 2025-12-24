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




import httpx
import json
from systemPrompt import SYSTEM_PROMPT, SYNTHESIS_SYSTEM_PROMPT
import os



from dotenv import load_dotenv
load_dotenv()




HEADERS = {
    "Authorization": f"Bearer {os.getenv('TOKEN')}",
    "Content-Type": "application/json"
}



def get_llm_decision(user_prompt: str, tool_definitions: list, context_mgr):
    """

        Appelle l'API centrale 

    """


    messages = context_mgr.promptCreator(user_prompt, SYSTEM_PROMPT)

    print('CONTEXT:', messages)
        # Préparer le payload de la requête
    payload = {
        "model": os.getenv("MODEL_USED"), 
        "messages": messages, 
        "tools": tool_definitions,
        "tool_choice": "auto"
    }


    
    try:

        with httpx.Client(timeout=30.0) as client:
            response = client.post(os.getenv('POLLINATIONS_URL'), json=payload, headers=HEADERS) 
            response.raise_for_status() # Lève une exception en cas d'erreur HTTP (4xx, 5xx) [cite: 336]
            return response.json()


    except httpx.HTTPStatusError as e:
        print(f"Erreur API LLM (HTTP): {e}")
        return None


    except Exception as e:
        print(f"Erreur de connexion: {e}")
        return None







def llm_summarize(last_summary: str, messages_to_summarize: list) -> str:
    """
        Call Pollinations API to generate summaries
    """
    
    
    conversation_text = ""
    for msg in messages_to_summarize:
        conversation_text += f"{msg['role']}: {msg.get('content', '')}\n"

    system_instruction = """Tu es un système de compression de mémoire. 
                Ton objectif est de maintenir un résumé fluide et dense de la conversation.
                Garde les faits importants (prénoms, préférences, sujets abordés, tâches en cours).
                Supprime les salutations, les remerciements et le 'bavardage' inutile.
                Sois concis."""



    #Create prompt that contains last summary and new conversations
    user_prompt = f"""
        --- RÉSUMÉ ACTUEL (PASSÉ) ---
        {last_summary if last_summary else "Aucun historique."}

        --- NOUVEAUX ÉCHANGES À INTÉGRER ---
        {conversation_text}

        --- TÂCHE ---
        Génère un NOUVEAU résumé unique (paragraphe) qui combine le passé et ces nouveaux échanges.
        """

    payload = {
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt}
        ],
        "model": "nova-micro", 
        "jsonMode": False
    }



    try:
        
        with httpx.Client(timeout=10.0) as client:

            response = client.post(os.getenv('POLLINATIONS_URL'), json=payload, headers=HEADERS)
            response.raise_for_status()
            
            
            try:
                data = response.json()
                if isinstance(data, str): 
                    return data

                if "choices" in data:
                    return data["choices"][0]["message"]["content"]



            except:
                return response.text


    #Error --> Sending old summary to avoid blockage
    except Exception as e:
        print(f"[Warn] Échec du résumé automatique : {e}")
        return last_summary

    return last_summary





def llm_from_tools(user_prompt: str, toolPrompt: str, context_mgr):
    """
        Call API from tool
    """

    messages = context_mgr.promptCreator(user_prompt, toolPrompt)


    payload = {
        "model": os.getenv("MODEL_USED"), 
        "messages": messages, 
    }
    
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(os.getenv('POLLINATIONS_URL'), json=payload, headers=HEADERS) 
            response.raise_for_status() 
            data = response.json()
            return data['choices'][0]['message']['content']




    except httpx.HTTPStatusError as e:
        print(f"Erreur API LLM (HTTP): {e}")
        return None

    except Exception as e:
        print(f"Erreur de connexion: {e}")
        return None








def get_llm_generation(generation_prompt: str):
    """
        Call API for pure synthesis without history
    """


    messages = [
        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
        {"role": "user", "content": generation_prompt} 
    ]
    
    payload = {
        "model": os.getenv("MODEL_USED"),
        "messages": messages
    }
    
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(os.getenv('POLLINATIONS_URL'), json=payload, headers=HEADERS)
            response.raise_for_status() 


            data = response.json()
            final_text = data["choices"][0]["message"]

            if final_text is None:
                return "Le LLM n'a pas pu générer de réponse."

            return final_text
            
    except httpx.HTTPStatusError as e:
        print(f"Erreur API LLM (Génération): {e.response.text}")
        return f"Erreur de génération : {e.response.text}"


    except Exception as e:
        print(f"Erreur de connexion (Génération): {e}")
        return f"Erreur de génération : {e}"
