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




from tools.rag_memoryTools import query_local_memory, add_memory
from tools.rag_security import safe_execute_command

TOOL_MAP = {
    "query_local_memory": query_local_memory,
    "add_memory": add_memory,
    "execute_home_automation": safe_execute_command
}



TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "query_local_memory",
            "description": (
		        """Recherche dans la mémoire à long terme. À utiliser pour les questions
                sur le passé, les préférences, ou quand l'utilisateur demande 
                'tu te souviens ?' ou 'qu'ai-je dit sur ?'."""
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Le sujet spécifique à rechercher dans la mémoire."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_memory",
            "description": (
                "Sauvegarde un fait, une préférence ou une information dans la "
                "mémoire à long terme. À utiliser quand l'utilisateur dit "
                "'Rappelle-toi que...', 'N'oublie pas...', ou "
                "demande explicitement de mémoriser quelque chose."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "fact_to_remember": {
                        "type": "string",
                        "description": "Le fait ou l'information spécifique à sauvegarder."
                    }
                },
                "required": ["fact_to_remember"]
            }
        }
    },


    {
        "type": "function",
        "function": {
            "name": "execute_home_automation",
            "description": (
                "Exécute une commande sur un appareil domestique connecté "
                "(lumières, thermostat, serrure, etc.). Utilise cet outil pour "
                "les ordres directs visant à changer l'état de la maison."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "device_name": {
                        "type": "string",
                        "description": "L'appareil cible, ex: 'lumiere_salon' ou 'thermostat'"
                    },
                    "command": {
                        "type": "string",
                        "description": "L'action à effectuer, ex: 'on', 'off', 'set_temperature'"
                    },
                    "value": {
                        # Il est plus sûr de s'attendre à tout en string et de le 
                        # laisser pydantic (dans security_layer) le convertir.
                        "type": "string", 
                        "description": "(Optionnel) La valeur pour la commande, ex: '22' pour la température."
                    }
                },
                "required": ["device_name", "command"]
            }
        }
    }
]
