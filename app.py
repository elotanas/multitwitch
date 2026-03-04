from flask import Flask, render_template
import json
import threading
import time
import os
import urllib.parse

from check_chaine_live import obtenir_tournois_live, test_is_live_liste, obtenir_classement_via_url

app = Flask(__name__)
FICHIER_MEMOIRE = "memoire.json"

# ========================================================
# TÂCHES DE FOND (THREADS)
# ========================================================

def tache_rapide_stats():
    """Mise à jour des scores et classements toutes les 60 secondes."""
    time.sleep(5)
    while True:
        print("\n[⏱️ SCAN STATS] Mise à jour des classements en cours...")
        try:
            if os.path.exists(FICHIER_MEMOIRE):
                with open(FICHIER_MEMOIRE, 'r', encoding='utf-8') as f:
                    donnees = json.load(f)
                
                joueurs_en_live = donnees.get("live_pseudo", [])
                tournois_live = donnees.get("tournois_live", []) 
                
                # 1. On nettoie les liens des tournois en direct pour la comparaison
                urls_tournois_actifs = []
                for t in tournois_live:
                    lien = t.get("lien", "")
                    if lien:
                        lien_base = lien.split('?')[0].split('#')[0]
                        urls_tournois_actifs.append(lien_base)

                pseudos_fn = [j[0] for j in joueurs_en_live if len(j) >= 2]
                
                if pseudos_fn:
                    stats_globales = donnees.get("stats_joueurs", {})
                    
                    # 👑 L'OPTIMISATION EST ICI 👑
                    if len(urls_tournois_actifs) > 0:
                        print(f"  -> 🏆 {len(urls_tournois_actifs)} tournoi(s) en cours. Lancement de Selenium...")
                        for pseudo_brut in pseudos_fn:
                            print(f"  -> Analyse de {urllib.parse.unquote(pseudo_brut)}...")
                            resultat_selenium = obtenir_classement_via_url(pseudo_brut)
                            
                            lien_joueur = resultat_selenium.get("lien_tournoi", "")
                            en_cup_live = False
                            
                            if lien_joueur:
                                lien_joueur_base = lien_joueur.split('?')[0].split('#')[0]
                                if lien_joueur_base in urls_tournois_actifs:
                                    en_cup_live = True
                            
                            stats_globales[pseudo_brut] = {
                                "classement": resultat_selenium.get("classement", "N/A"),
                                "points": "N/A",
                                "equipe": [],
                                "en_cup": en_cup_live 
                            }
                    else:
                        print("  -> 💤 Aucun tournoi en cours. Selenium est désactivé pour économiser la machine.")
                        # On met à jour les stats pour dire que personne n'est en cup
                        for pseudo_brut in pseudos_fn:
                            stats_globales[pseudo_brut] = {
                                "classement": "N/A",
                                "points": "N/A",
                                "equipe": [],
                                "en_cup": False
                            }
                        
                    donnees["stats_joueurs"] = stats_globales
                    
                    with open(FICHIER_MEMOIRE, 'w', encoding='utf-8') as f:
                        json.dump(donnees, f, indent=4, ensure_ascii=False)
                        
                    print("[✅ SCAN STATS] Classements actualisés avec succès.")
                else:
                    print("[💤 SCAN STATS] Aucun joueur en live, rien à faire.")
                    
        except Exception as e:
            print(f"[❌ SCAN STATS] Erreur : {e}")
        
        time.sleep(60)

def tache_lente_systeme():
    """Mise à jour des tournois et des lives Twitch toutes les 10 minutes."""
    time.sleep(2)
    while True:
        print("\n[⏳ 10 MIN] Scan complet : Tournois + Lives Twitch...")
        try:
            obtenir_tournois_live()
            test_is_live_liste()
            print("[✅ 10 MIN] Système mis à jour.")
        except Exception as e:
            print(f"[❌ 10 MIN] Erreur : {e}")
            
        time.sleep(600)

# ========================================================
# ROUTE PRINCIPALE (AFFICHAGE)
# ========================================================

@app.route('/')
def accueil():
    donnees = {}
    if os.path.exists(FICHIER_MEMOIRE):
        with open(FICHIER_MEMOIRE, 'r', encoding='utf-8') as f:
            try:
                donnees = json.load(f)
            except:
                pass

    tournois_bruts = donnees.get("tournois_live", [])
    tournois_propres = []
    vus_t = set()
    for t in tournois_bruts:
        if t['lien'] not in vus_t:
            tournois_propres.append(t)
            vus_t.add(t['lien'])

    joueurs_bruts = donnees.get("live_pseudo", [])
    stats_joueurs = donnees.get("stats_joueurs", {})
    joueurs_propres = []
    vus_j = set()

    for j in joueurs_bruts:
        if len(j) >= 2:
            pseudo_twitch = j[1]
            if pseudo_twitch not in vus_j:
                pseudo_fn_brut = j[0]
                nom_propre = urllib.parse.unquote(pseudo_fn_brut)
                
                # On ajoute "en_cup": False par défaut au cas où
                s = stats_joueurs.get(pseudo_fn_brut, {
                    "classement": "N/A", "points": "0", "equipe": [], "en_cup": False
                })
                
                joueurs_propres.append({
                    "fn": nom_propre,
                    "twitch": pseudo_twitch,
                    "stats": s
                })
                vus_j.add(pseudo_twitch)

    return render_template('index.html', 
                           liste_tournois=tournois_propres, 
                           liste_joueurs=joueurs_propres)

# ========================================================
# API POUR LE RADAR FRONT-END
# ========================================================
@app.route('/api/check_live')
def api_check_live():
    """Renvoie la liste actuelle des pseudos Twitch en live pour que la page web puisse comparer."""
    pseudos_twitch = []
    if os.path.exists(FICHIER_MEMOIRE):
        with open(FICHIER_MEMOIRE, 'r', encoding='utf-8') as f:
            try:
                donnees = json.load(f)
                joueurs_en_live = donnees.get("live_pseudo", [])
                # On ne garde que la partie Twitch (index 1)
                pseudos_twitch = [j[1] for j in joueurs_en_live if len(j) >= 2]
            except:
                pass
    
    return {"lives": pseudos_twitch}

# ========================================================
# LANCEMENT
# ========================================================

if __name__ == '__main__':
    threading.Thread(target=tache_lente_systeme, daemon=True).start()
    threading.Thread(target=tache_rapide_stats, daemon=True).start()
    
    print("🚀 Lancement du serveur Web...")
    app.run(debug=True, port=5000, use_reloader=False)