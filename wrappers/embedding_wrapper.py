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



import ctypes
from typing import Union, List
import numpy as np
import os
import sys

# --- 1. CONFIGURATION ---
# Le chemin vers la lib que VOUS avez compilée
LIB_PATH = "./embeddings/build/libbert.so" 
# Le chemin vers le modèle que VOUS avez transféré
MODEL_PATH = "./models/ggml-model-f16.bin" 
# Le nombre de threads pour le C++
N_THREADS = 4 # (Ajuste si nécessaire, 4 est bien pour un téléphone)

# --- 2. Vérifications ---
if not os.path.exists(LIB_PATH):
    raise FileNotFoundError(f"Bibliothèque C++ non trouvée: {LIB_PATH}. A-t-elle été compilée ?")
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"Modèle GGUF non trouvé: {MODEL_PATH}. L'as-tu transféré depuis le PC ?")

# --- 3. Le Code Officiel (tiré de ton sample_dylib.py) ---
# C'est la classe qui gère le C++ de manière stable
class BertModel:
    def __init__(self, fname):
        # Charge la bibliothèque C++
        self.lib = ctypes.cdll.LoadLibrary(LIB_PATH)

        # Signature : bert_ctx * bert_load_from_file(const char * fname);
        self.lib.bert_load_from_file.restype = ctypes.c_void_p
        self.lib.bert_load_from_file.argtypes = [ctypes.c_char_p]

        # Signature : int bert_n_embd(struct bert_ctx * ctx);
        self.lib.bert_n_embd.restype = ctypes.c_int32
        self.lib.bert_n_embd.argtypes = [ctypes.c_void_p]

        # Signature : void bert_free(struct bert_ctx * ctx);
        self.lib.bert_free.argtypes = [ctypes.c_void_p]

        # Signature : void bert_encode_batch(...)
        self.lib.bert_encode_batch.argtypes = [
            ctypes.c_void_p,    # struct bert_ctx * ctx,
            ctypes.c_int32,     # int32_t n_threads,
            ctypes.c_int32,     # int32_t n_batch_size
            ctypes.c_int32,     # int32_t n_inputs
            ctypes.POINTER(ctypes.c_char_p),           # const char ** texts
            ctypes.POINTER(ctypes.POINTER(ctypes.c_float)), # float ** embeddings
        ]
        
        print(f"Chargement du modèle d'embedding C++ local ({fname})...")
        self.ctx = self.lib.bert_load_from_file(fname.encode("utf-8"))
        if not self.ctx:
            raise RuntimeError("Échec du chargement du modèle C++ (le pointeur est null).")
            
        self.n_embd = self.lib.bert_n_embd(self.ctx)
        print(f"Modèle C++ local chargé (Dimension: {self.n_embd}).")


    def __del__(self):
        if hasattr(self, 'ctx') and self.ctx:
            self.lib.bert_free(self.ctx)

    def encode(self, sentences: Union[str, List[str]], batch_size: int = 16) -> np.ndarray:
        input_is_string = False
        if isinstance(sentences, str):
            sentences = [sentences]
            input_is_string = True

        n = len(sentences)

        # Préparer le buffer de sortie (c'est la partie complexe)
        embeddings = np.zeros((n, self.n_embd), dtype=np.float32)
        embeddings_pointers = (ctypes.POINTER(ctypes.c_float) * len(embeddings))(*[e.ctypes.data_as(ctypes.POINTER(ctypes.c_float)) for e in embeddings])

        # Préparer le buffer d'entrée
        texts = (ctypes.c_char_p * n)()
        for j, sentence in enumerate(sentences):
            texts[j] = sentence.encode("utf-8")

        # C'est l'appel C++ STABLE (celui qui ne plantera pas)
        self.lib.bert_encode_batch(
            self.ctx, N_THREADS, batch_size, len(sentences), texts, embeddings_pointers
        )
        
        if input_is_string:
            return embeddings[0] # Renvoie juste le premier (et seul) vecteur
        return embeddings

# --- 4. Création de l'Instance Globale (Singleton) ---
# Nous chargeons le modèle C++ une seule fois au démarrage de l'agent
try:
    _model_instance = BertModel(MODEL_PATH)
    DIMENSION = _model_instance.n_embd
except Exception as e:
    print("ERREUR FATALE LORS DU CHARGEMENT DU WRAPPER C++")
    print(e)
    exit(1)

# --- 5. Exportation de la Fonction Simple ---
# C'est la seule fonction que notre agent (rag_memoryTools) verra
def embed_text(text: str) -> np.ndarray:
    """
    Interface simple pour le moteur C++ complexe.
    """
    return _model_instance.encode(text)
