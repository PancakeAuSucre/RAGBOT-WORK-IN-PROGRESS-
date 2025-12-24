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


# security_layer.py
from pydantic import BaseModel, Field, ValidationError # On a juste enlevé Literal
from typing import Literal

# --- Stratégie 1: Définir une ALLOW-LIST stricte ---
# (Section 6.2 [cite: 395-397])
DeviceName = Literal["lumiere_salon", "thermostat", "serrure_entree"]
LightCommand = Literal["on", "off"]
ThermoCommand = Literal["set_temperature"]
LockCommand = Literal["lock", "unlock"] # 'unlock' est une action dangereuse

# --- Stratégie 2: Définir des modèles de validation Pydantic ---
# (Section 6.2 [cite: 398-407])

class ToolCall_Light(BaseModel):
    device_name: DeviceName
    command: LightCommand

class ToolCall_Thermo(BaseModel):
    device_name: DeviceName
    command: ThermoCommand
    # Validation de plage : N'accepte que les T° entre 15 et 30 
    value: float = Field(..., ge=15.0, le=30.0) 

class ToolCall_Lock(BaseModel):
    device_name: DeviceName
    command: LockCommand

# Dictionnaire de validation pour le dispatcher
VALIDATORS = {
    ("lumiere_salon", "on"): ToolCall_Light,
    ("lumiere_salon", "off"): ToolCall_Light,
    ("thermostat", "set_temperature"): ToolCall_Thermo,
    ("serrure_entree", "lock"): ToolCall_Lock,
    ("serrure_entree", "unlock"): ToolCall_Lock,
}

# Simule votre client API domotique (ex: client Home Assistant)
# from home_api_client import home_api

# --- Stratégie 3: Le Dispatcher Sécurisé (Allow-List d'Exécution) ---
# (Section 6.3 [cite: 420-455])

def safe_execute_command(device_name: str, command: str, value: any = None):
    """
    Valide et exécute en toute sécurité les commandes domotiques.
    C'est le cœur de la sécurité du RAG-Bot.
    """
    
    # 1. Vérifier si la *combinaison* est sur l'allow-list [cite: 425]
    validator_key = (device_name, command)
    if validator_key not in VALIDATORS:
        raise ValueError(f"Commande inconnue ou non autorisée: {device_name}, {command}")

    # 2. Valider le schéma et les valeurs (Pydantic) [cite: 429]
    validator = VALIDATORS[validator_key]
    try:
        args_dict = {"device_name": device_name, "command": command}
        if value is not None:
            args_dict["value"] = value
        
        # Valide le type, la plage (pour la T°) et les valeurs (Literal) [cite: 436]
        validated_call = validator.model_validate(args_dict)
    
    except ValidationError as e:
        # Le LLM a fourni des arguments invalides (ex: T°=99)
        raise ValueError(f"Arguments invalides fournis par le LLM: {str(e)}")

    # 3. Exécution (Mapping 1:1 codé en dur - PAS D'EVAL()) [cite: 439]
    
    # Simulez vos appels API ici
    match validator_key:
        case ("lumiere_salon", "on"):
            # home_api.light_on("lumiere_salon")
            return "Lumière du salon allumée."
        
        case ("lumiere_salon", "off"):
            # home_api.light_off("lumiere_salon")
            return "Lumière du salon éteinte."
        
        case ("thermostat", "set_temperature"):
            # La valeur a été validée (15-30)
            # home_api.set_temp(validated_call.value)
            return f"Thermostat réglé à {validated_call.value}°C."

        # 4. Gérer les actions dangereuses [cite: 447]
        case ("serrure_entree", "unlock"):
            # NE JAMAIS exécuter une action dangereuse sans confirmation humaine [cite: 449, 505]
            return "ACTION DANGEREUSE: Le déverrouillage de la porte nécessite une confirmation."
        
        case ("serrure_entree", "lock"):
            # home_api.lock_door()
            return "Porte d'entrée verrouillée."
        
        case _:
            # Cette branche ne devrait jamais être atteinte grâce à la vérif 1
            raise RuntimeError("Logique de sécurité dispatcher échouée.")
