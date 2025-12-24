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




from flask import Flask, render_template, request, jsonify
import sys
import os

from agent import run_agent_turn

from wrappers.tts_wrapper import speak 

from tools.rag_memoryTools import add_memory, query_local_memory, db, _internal_add_memory
from tools.rag_security import safe_execute_command 

from llm_api import get_llm_decision

from tools.memoryManaging import ContextManager



app = Flask(__name__)

context_mgr = ContextManager()




@app.route('/')
def home():
    return render_template('index.html')




@app.route('/history', methods=['GET'])
def get_history():
    try:
        global context_mgr
        
        history = context_mgr.getHistory()
        return jsonify(history)

    except Exception as e:
        print(f"Erreur lecture historique: {e}")
        return jsonify([])





@app.route('/reset', methods=['POST'])
def reset_history():
    """Vide la mémoire du serveur"""
    global context_mgr
    context_mgr.resetHistory()
    print("[Flask] Historique effacé.")
    return jsonify({"status": "ok"})





# --- ROUTE 2 : API DU CHAT ---
@app.route('/chat', methods=['POST'])
def chat():
    global context_mgr
    conversation_history = context_mgr.getHistory()
    user_input = request.json.get('message')
    
    if not user_input:
        return jsonify({"response": "Pas de message reçu."})

    print(f"\n[Flask] Reçu : {user_input}")

    # --- TA LOGIQUE RAG (Copier-Coller adapté) ---
    try:
        
        response_text = run_agent_turn(user_input, context_mgr)
        return jsonify({"response": response_text})

    except Exception as e:
        print(f"ERREUR FLASK : {e}")
        return jsonify({"response": f"Erreur interne : {str(e)}"}), 500

if __name__ == '__main__':
    # CRITIQUE : threaded=False empêche le Segfault avec les libs C++
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=False, use_reloader=False)
