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
from datetime import datetime


def get_server_location():
    """
    Récupère la localisation physique du serveur via son IP publique.
    """
    try:

        response = requests.get("http://ip-api.com/json/", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        if data['status'] == 'fail':
            return "Localisation introuvable."

        city = data.get('city', 'Inconnue')
        region = data.get('regionName', '')
        country = data.get('country', '')
        
        return f"[Localisation: {city}, {region}, {country}]"

    except Exception as e:
        print(f"[Erreur] Localisation: {e}")
        return "Erreur lors de la récupération de la localisation."


def get_current_time():
    """
    Retourne la date et l'heure actuelles formatées en français.
    Ex: "Mardi 24 Décembre 2025, 14:30"
    """
    now = datetime.now()
    
    jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    mois = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", 
            "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
    
    jour_str = jours[now.weekday()]
    mois_str = mois[now.month - 1]
    
    return f"[Nous somme le: {jour_str} {now.day} {mois_str} {now.year}, {now.strftime('%H:%M')}]"