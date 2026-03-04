import undetected_chromedriver as uc
import requests
from curl_cffi import requests
from bs4 import BeautifulSoup
import json
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import urllib.parse
import time
from datetime import datetime
import zoneinfo

# ===================================================================

def extraire_pseudos_twitch(url):
    # Initialisation avec la version 145 de Chrome
    options = uc.ChromeOptions()
    driver = uc.Chrome(options=options, version_main=145)
    
    # On utilise une liste classique pour stocker nos paires [Pseudo_FN, Pseudo_Twitch]
    pseudos_paires = []
    
    # On garde quand même un set pour se souvenir des Twitch déjà vus et éviter les doublons
    twitch_deja_vus = set()
    
    try:
        print("1. Chargement de la page des Power Rankings...")
        driver.get(url)
        
        # On attend 10 secondes pour que Cloudflare passe et que le tableau s'affiche
        time.sleep(10) 
        
        print("2. Défilement de la page pour charger tout le tableau...")
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3) 
        
        print("3. Extraction des pseudos...")
        balises_a = driver.find_elements(By.TAG_NAME, "a")
        
        # Variable mémoire pour retenir le dernier profil Fortnite vu
        dernier_pseudo_fn = "Inconnu"
        
        for balise in balises_a:
            href = balise.get_attribute("href")
            
            if not href:
                continue
                
            # 1er cas : On tombe sur un lien de profil Fortnite Tracker
            if "/profile/" in href:
                try:
                    # On découpe l'URL pour isoler la partie après "/profile/"
                    # Exemple : .../profile/kbm/trexer/events?region=EU -> "kbm/trexer/events?region=EU"
                    partie_profil = href.split("/profile/")[1]
                    segments = partie_profil.split("/")
                    
                    # Le format est "plateforme/pseudo/...", le pseudo est donc en 2ème position (index 1)
                    if len(segments) >= 2:
                        # Le .split("?")[0] permet d'enlever les éventuels paramètres de l'URL collés au pseudo
                        dernier_pseudo_fn = segments[1].split("?")[0]
                except Exception:
                    pass
            
            # 2ème cas : On tombe sur un lien Twitch
            elif "twitch.tv/" in href.lower():
                pseudo_twitch = href.lower().split("twitch.tv/")[-1].strip("/")
                
                # Si le pseudo Twitch est valide et n'a pas encore été ajouté
                if pseudo_twitch and pseudo_twitch not in twitch_deja_vus:
                    # On crée la paire [Fortnite, Twitch] et on l'ajoute au tableau
                    pseudos_paires.append([dernier_pseudo_fn, pseudo_twitch])
                    twitch_deja_vus.add(pseudo_twitch)
                    
                    # On réinitialise la mémoire pour ne pas associer le prochain Twitch au même joueur par erreur
                    dernier_pseudo_fn = "Inconnu"
                
    except Exception as e:
        print(f"Une erreur s'est produite : {e}")
        
    finally:
        print("Fin de l'extraction. Le navigateur va se fermer tout seul proprement.")
        
    return pseudos_paires

url_oce = "https://fortnitetracker.com/events/powerrankings?platform=pc&region=OCE&time=current"
url_asia = "https://fortnitetracker.com/events/powerrankings?platform=pc&region=ASIA&time=current"
url_eu_1 = "https://fortnitetracker.com/events/powerrankings?platform=pc&region=EU&time=current"
url_eu_2 = "https://fortnitetracker.com/events/powerrankings?platform=pc&region=EU&time=current&page=2"
url_eu_3 = "https://fortnitetracker.com/events/powerrankings?platform=pc&region=EU&time=current&page=3"
url_fr = "https://fortnitetracker.com/events/powerrankings?platform=pc&region=EU&country=FR&time=current"
url_me = "https://fortnitetracker.com/events/powerrankings?platform=pc&region=ME&time=current"

def liste_pseudos_twitch():
    # On récupère la liste des pseudos
    """
    tableau_pseudos_oce = extraire_pseudos_twitch(url_oce)
    tableau_pseudos_asia = extraire_pseudos_twitch(url_asia)
    tableau_pseudos_eu_1 = extraire_pseudos_twitch(url_eu_1)
    tableau_pseudos_eu_2 = extraire_pseudos_twitch(url_eu_2)
    tableau_pseudos_eu_3 = extraire_pseudos_twitch(url_eu_3)
    tableau_pseudos_fr = extraire_pseudos_twitch(url_fr)
    """
    tableau_pseudos_me = extraire_pseudos_twitch(url_me)

    # On les sauvegarde dans memoire.json pour les réutiliser plus tard
    try:
        with open("memoire.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}

    """
    data.update({
        "pseudo_oce": tableau_pseudos_oce,
        "pseudo_asia": tableau_pseudos_asia,
        "pseudo_eu_1": tableau_pseudos_eu_1,
        "pseudo_eu_2": tableau_pseudos_eu_2,
        "pseudo_eu_3": tableau_pseudos_eu_3,
        "pseudo_fr": tableau_pseudos_fr,
        "pseudo_me": tableau_pseudos_me,
    })
    """

    data.update({"pseudo_me": tableau_pseudos_me,})

    with open("memoire.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    print("\n" + "="*40)
    # print(f"BILAN : {len(tableau_pseudos_oce) + len(tableau_pseudos_asia) + len(tableau_pseudos_eu_1) + len(tableau_pseudos_eu_2) + len(tableau_pseudos_eu_3) + len(tableau_pseudos_fr)} pseudos Twitch trouvés ! 🎉")
    print("="*40)

# liste_pseudos_twitch()

# ===================================================================

CLIENT_ID = 'tm6so8ulhex9rkmaget7frlr90fgbc'
CLIENT_SECRET = 'hbxhcn74mpjysollw9y8sc6yvdtwgl'

def obtenir_token_twitch():
    """Demande un token d'accès temporaire à Twitch."""
    url_token = 'https://id.twitch.tv/oauth2/token'
    parametres = {
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'grant_type': 'client_credentials'
    }
    
    reponse = requests.post(url_token, params=parametres)
    reponse.raise_for_status() # Vérifie qu'il n'y a pas d'erreur
    return reponse.json()['access_token']

def is_live_liste(liste_pseudos):
    """Vérifie le statut d'une liste entière en lots de 100 (Ultra-rapide)."""
    if not liste_pseudos:
        return []
        
    try:
        token_actuel = obtenir_token_twitch()
    except Exception as e:
        print(f"Erreur fatale lors de la création du token : {e}")
        return []
        
    joueurs_en_live = []
    url_api = 'https://api.twitch.tv/helix/streams'
    headers = {
        'Client-ID': CLIENT_ID,
        'Authorization': f'Bearer {token_actuel}'
    }

    # On découpe la liste en paquets de 100 (la limite de Twitch)
    for i in range(0, len(liste_pseudos), 100):
        lot_pseudos = liste_pseudos[i:i+100]
        
        # On nettoie les pseudos du lot
        lot_pseudos = [p.strip() for p in lot_pseudos]
        
        # Le secret : on envoie tous les pseudos en même temps dans les paramètres !
        # La requête ressemblera à ?user_login=Joueur1&user_login=Joueur2...
        parametres = {'user_login': lot_pseudos}
        
        try:
            reponse = requests.get(url_api, headers=headers, params=parametres)
            reponse.raise_for_status()
            donnees = reponse.json().get('data', [])
            
            # Twitch ne renvoie des données QUE pour ceux qui sont en live !
            for stream in donnees:
                pseudo = stream['user_name'] # Twitch renvoie le pseudo avec la bonne casse
                jeu = stream.get('game_name', '').lower()
                titre = stream.get('title', '')
                viewers = stream.get('viewer_count', 0)
                
                if jeu == 'fortnite':
                    print(f"🔴 {pseudo} est EN LIVE ! ({viewers} viewers)")
                    joueurs_en_live.append(pseudo.lower()) # On stocke en minuscules pour faciliter la correspondance plus tard
                else:
                    print(f"🟡 {pseudo} est en live mais sur : {stream.get('game_name', 'Jeu Inconnu')}")
                    
        except Exception as e:
            print(f"⚠️ Erreur lors de la vérification du lot : {e}")
            
    # On compare la liste d'origine avec ceux trouvés en live pour afficher les hors ligne
    en_live_min = [j for j in joueurs_en_live]
    for p in liste_pseudos:
        if p.strip().lower() not in en_live_min:
             print(f"⚪ {p} est hors ligne.")
            
    return joueurs_en_live

def test_is_live_liste():
    try:
        with open('memoire.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        print("Erreur : Le fichier 'memoire.json' est introuvable ou mal formaté.")
        return

    # 1. IDENTIFIER LES RÉGIONS DES TOURNOIS ACTIFS
    tournois_live = data.get('tournois_live', [])
    regions_actives = set()
    
    for tournoi in tournois_live:
        nom_tournoi = tournoi.get('nom', '').upper()
        if "_EU" in nom_tournoi: regions_actives.add("EU_1") ; regions_actives.add("EU_2") ; regions_actives.add("EU_3") ; regions_actives.add("FR")
        if "_NAE" in nom_tournoi or "_NAC" in nom_tournoi or "_NAW" in nom_tournoi or "_NA" in nom_tournoi: regions_actives.add("NA")
        if "_ME" in nom_tournoi: regions_actives.add("ME")
        if "_ASIA" in nom_tournoi: regions_actives.add("ASIA")
        if "_OCE" in nom_tournoi: regions_actives.add("OCE")
        if "_BR" in nom_tournoi: regions_actives.add("BR")

    # 2. LOGIQUE DE SECOURS (HORLOGE MONDIALE) SI AUCUN TOURNOI
    if not regions_actives:
        heure_paris = datetime.now(zoneinfo.ZoneInfo("Europe/Paris")).hour
        
        # On utilise des 'if' indépendants pour que plusieurs conditions puissent être vraies en même temps !
        
        # Océanie : de 05h à 12h
        if 5 <= heure_paris < 12:
            regions_actives.add("OCE")
            
        # Asie : de 10h à 15h (Chevauchement avec OCE de 10h à 12h)
        if 10 <= heure_paris < 15:
            regions_actives.add("ASIA")
            
        # Moyen-Orient : de 13h à 17h (Chevauchement avec ASIA de 13h à 15h)
        if 13 <= heure_paris < 17:
            regions_actives.add("ME")
            
        # Europe : de 15h à 23h (Chevauchement avec ME de 15h à 17h)
        if 15 <= heure_paris < 23:
            regions_actives.add("EU_1") ; regions_actives.add("EU_2") ; regions_actives.add("EU_3") ; regions_actives.add("FR")
            
        # Brésil : de 21h à 02h du matin (Chevauche l'Europe le soir et NA la nuit)
        # Attention : quand on passe minuit, on utilise "or" (soit tard le soir, soit tôt le matin)
        if heure_paris >= 21 or heure_paris < 2:
            regions_actives.add("BR")
            
        # Amérique du Nord : de 00h à 07h (Chevauchement avec OCE à 05h-07h)
        if 0 <= heure_paris < 7:
            regions_actives.add("NA")
            
        print(f"🌙 Aucun tournoi en cours. Il est {heure_paris}h à Paris, on cible les régions : {', '.join(regions_actives)}")
    else:
        print(f"🌍 Régions de tournois actuellement actives : {', '.join(regions_actives)}")

    # 3. FILTRER LES JOUEURS SELON LES RÉGIONS ACTIVES
    toutes_les_paires = []
    
    for cle, valeur in data.items():
        if cle.startswith('pseudo_') and isinstance(valeur, list):
            region_liste = cle.replace('pseudo_', '').upper()
            
            # On ne prend que la ou les régions déterminées par les tournois (ou par l'heure)
            if region_liste in regions_actives:
                toutes_les_paires.extend(valeur)
            else:
                pass # On ignore silencieusement les autres régions

    if not toutes_les_paires:
        print("Aucun joueur à vérifier dans les régions ciblées.")
        data['live_pseudo'] = []
        with open("memoire.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        return []

    # 4. EXTRACTION ET VÉRIFICATION TWITCH
    pseudos_twitch_api = [paire[1] for paire in toutes_les_paires if len(paire) >= 2]
    print(f"📡 Lancement du scan Twitch pour {len(pseudos_twitch_api)} joueurs filtrés...")
    
    # Appel à ta fonction optimisée
    les_lives_actuels_twitch = is_live_liste(pseudos_twitch_api)
    
    # 5. RECRÉER LES PAIRES POUR LES LIVES
    joueurs_live_complets = []
    for twitch_live in les_lives_actuels_twitch:
        for paire in toutes_les_paires:
            # On compare en minuscules pour éviter les bugs de casse
            if paire[1].lower() == twitch_live.lower():
                joueurs_live_complets.append(paire)
                

    # Affichage du bilan
    print("\n" + "="*40)
    print(f"RÉSUMÉ : {len(joueurs_live_complets)} joueur(s) en live actuellement !")
    print("="*40)

    # Mise à jour et sauvegarde
    data['live_pseudo'] = joueurs_live_complets
    with open("memoire.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return joueurs_live_complets

# test_is_live_liste()

# ===================================================================

def netoyer_listes(pseudo):
    pass

# ===================================================================

def obtenir_tournois_live():
 

    url = "https://fortnitetracker.com/events"
    tournois_trouves = []
    
    try:
        print("Recherche des tournois en cours (Live)...")
        reponse = requests.get(url, impersonate="chrome")
        
        if reponse.status_code == 200:
            soup = BeautifulSoup(reponse.text, 'html.parser')
            balises_a = soup.find_all('a')
            liens_deja_vus = set()
            
            for balise in balises_a:
                href = balise.get('href')
                texte_brut = balise.text.strip()
                
                # On vérifie si c'est un lien d'événement
                if href and "/events/" in href and texte_brut:
                    
                    # On découpe le texte ligne par ligne pour enlever les espaces vides
                    lignes = [ligne.strip() for ligne in texte_brut.split('\n') if ligne.strip()]
                    
                    # FILTRE MAGIQUE : on cherche si le mot "Live" est présent
                    if any(mot.lower() == "live" for mot in lignes):
                        
                        lien_complet = href if href.startswith("http") else f"https://fortnitetracker.com{href}"
                        
                        if lien_complet not in liens_deja_vus:
                            liens_deja_vus.add(lien_complet)
                            
                            # On recolle le texte proprement (ex: "Asia - Live")
                            nom_propre = " - ".join(lignes)
                            
                            # (Optionnel) On peut aussi extraire le nom du tournoi depuis l'URL
                            # Exemple: extraire "LanternFestCup" de "...S39_LanternFestCup_ASIA"
                            nom_tournoi_url = lien_complet.split('/')[-1]
                            
                            tournois_trouves.append({
                                "region_statut": nom_propre,
                                "id_tournoi": nom_tournoi_url,
                                "lien": lien_complet
                            })
                            
                try:
                    with open('memoire.json', 'r', encoding='utf-8') as f:
                        data = json.load(f)
                except (FileNotFoundError, json.JSONDecodeError):
                    print("Erreur : Le fichier 'memoire.json' est introuvable ou mal formaté.")
                    return
            # 2. On ajoute ou met à jour la clé pour les tournois
            data["tournois_live"] = tournois_trouves
            
            # 3. On sauvegarde le tout dans le fichier
            with open('memoire.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
                
            print(f"\n✅ Les {len(tournois_trouves)} tournois ont été sauvegardés dans memoire.json !")
            # =================================================

            return tournois_trouves
        else:
            print(f"Erreur du serveur : Code {reponse.status_code}")
            return []
            
    except Exception as e:
        print(f"Une erreur s'est produite : {e}")
        return []

# obtenir_tournois_live()

# ===================================================================

def obtenir_classement_via_url(pseudo):
    """
    Ouvre le profil avec Selenium, trouve le premier lien de tournoi,
    et extrait le classement caché à la fin de l'URL (ex: #158).
    """
    # 1. Nettoyage et formatage du pseudo pour l'URL
    pseudo_propre = urllib.parse.unquote(pseudo).strip()
    pseudo_url = urllib.parse.quote(pseudo_propre)
    
    url_profil = f"https://fortnitetracker.com/profile/all/{pseudo_url}/events"
    
    resultat = {
        "pseudo": pseudo_propre,
        "lien_tournoi": None,
        "classement": "N/A"
    }

    # 2. Configuration de Selenium (Mode visible pour passer Cloudflare)
    options = Options()
    options.add_argument("--start-maximized")
    # Petites astuces pour masquer le fait que c'est un robot
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("--disable-blink-features=AutomationControlled")

    print(f"🤖 Démarrage de Selenium pour {pseudo_propre}...")
    driver = webdriver.Chrome(options=options)

    try:
        driver.get(url_profil)
        
        # 3. On attend 20 secondes maximum que les liens apparaissent sur la page
        # Cela laisse le temps à Cloudflare de se valider si la case apparaît
        wait = WebDriverWait(driver, 20)
        
        # On attend qu'au moins un lien <a> soit présent dans la page
        liens = wait.until(EC.presence_of_all_elements_located((By.TAG_NAME, "a")))
        
        # On initialise notre compteur de liens de tournois
        compteur_liens = 0
        
        # 4. On cherche le 3ÈME BON lien parmi tous ceux de la page
        for lien in liens:
            href = lien.get_attribute("href")
            
            if href and href.startswith("https://fortnitetracker.com/events/"):
                # On ignore les liens génériques de la page d'accueil des events
                if href in ["https://fortnitetracker.com/events", "https://fortnitetracker.com/events/"]:
                    continue
                
                # On a trouvé un vrai lien de tournoi, on l'ajoute au compteur !
                compteur_liens += 1
                print(f"🔍 Lien de tournoi trouvé : {href} (compteur = {compteur_liens})")
                
                # Est-ce que c'est le 3ème ?
                if compteur_liens == 7:
                    resultat["lien_tournoi"] = href
                    
                    # 5. L'EXTRACTION MAGIQUE
                    if "#" in href:
                        numero = href.split("#")[-1] 
                        resultat["classement"] = f"#{numero}"
                    
                    # On a trouvé notre 3ème lien, on arrête de fouiller la page
                    break

    except Exception as e:
        print(f"⚠️ Temps écoulé ou erreur : Le profil n'a pas chargé correctement.")
        
    finally:
        # On ferme le navigateur proprement
        driver.quit()

    return resultat

# obtenir_classement_via_url("hvk%20woxk3kk")
