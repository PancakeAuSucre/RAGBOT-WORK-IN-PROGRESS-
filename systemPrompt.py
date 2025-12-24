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


import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")


def _load_prompt(filename):
    """Fonction utilitaire privée pour lire un fichier texte"""
    path = os.path.join(PROMPTS_DIR, filename)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()


    except FileNotFoundError:
        print(f"⚠️ ERREUR CRITIQUE : Le prompt '{filename}' est introuvable !")
        return ""




SYSTEM_PROMPT = _load_prompt("SYSTEM_PROMPT.md")
SYNTHESIS_SYSTEM_PROMPT = _load_prompt("SYNTHESIS_SYSTEM_PROMPT.md")

