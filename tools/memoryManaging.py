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



from tools.rag_memoryTools import getConversationRelevant
from systemPrompt import SYSTEM_PROMPT
from tools.misc import get_server_location, get_current_time



class ContextManager:
    def __init__(self):
        self.conversation_history = [] 
        self.summary = ""
        self.max_history_keep = 10



    def update_context(self, user_text, assistant_text):
        """
            Ajoute un tour de conversation et gère la maintenance
        """

        self.conversation_history.append({"role": "user", "content": user_text})
        self.conversation_history.append({"role": "assistant", "content": assistant_text})
       
        if len(self.conversation_history) > (self.max_history_keep * 2):
            self._trigger_summarization()


    def getHistory(self):
        return self.conversation_history

    def resetHistory(self):
        self.conversation_history = []

    def _trigger_summarization(self):
        """
        Logique interne pour compresser les vieux messages.
        """

        msgs_to_archive = self.conversation_history[:-self.max_history_keep]
        
        from llm_api import llm_summarize


        new_summary = llm_summarize(self.summary, msgs_to_archive)


        self.conversation_history = self.conversation_history[-self.max_history_keep:]
        
        if not self.summary:
            self.summary = "Une conversation a eu lieu avant ce point."


    
    
    def promptCreator(self, user_prompt, systemPrompt):
        
        history = self.conversation_history.copy()
        finalMessages = []

        system_prompt_final = get_server_location()

        system_prompt_final += get_current_time()
        system_prompt_final += systemPrompt



        try:
            relevantSummary, relevantMessages = getConversationRelevant(user_prompt)
            

            if relevantMessages:
                system_prompt_final += f"\n\n[SOUVENIRS DE CONVERSATIONS PASSES PERTINTENTES]:\n {relevantMessages}[FIN SOUVENIRS DE CONVERSATIONS]"

            
            if relevantSummary:
                system_prompt_final += f"\n\n[SOUVENIRS PERTINENTS RETROUVÉS]:\n{relevantSummary} \n[FIN SOUVENIRS PERTINENTS]"
            

            



        except Exception as e:
            print(f"[Erreur] Erreur lors de la récupération des souvenirs: {e}")


        finalMessages.append({'role': 'system', 'content': system_prompt_final})
        finalMessages.extend(history)
        finalMessages.append({'role': 'user', 'content': user_prompt})
        
        

        return finalMessages

