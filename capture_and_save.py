"""
Script complet pour capturer et enregistrer les matricules
Compatible avec votre code original
"""
import cv2
import easyocr
import re
from config import LANGUES_OCR, CAMERA_INDEX
from database import init_db, enregistrer_acces
from datetime import datetime

reader = easyocr.Reader(LANGUES_OCR, gpu=False)

def identifier_type_matricule(matricule):
    """Identifie le type de matricule tunisien"""
    if not matricule:
        return "Inconnu"
    
    chiffres = re.findall(r"\d+", matricule)
    if not chiffres:
        return "Inconnu"
    
    premier_groupe = chiffres[0] if len(chiffres) > 0 else ""
    
    # Taxi: نت (NT)
    if "نت" in matricule or "NT" in matricule.upper():
        return "Taxi"
    
    # Transport: séries commençant par 7, 8, 9
    if premier_groupe and len(premier_groupe) >= 1 and premier_groupe[0] in ['7', '8', '9']:
        return "Transport"
    
    # Véhicule de location: séries RS
    if "RS" in matricule.upper():
        return "Location"
    
    # Véhicule gouvernemental
    if re.search(r"\b[1-9]\s*RS\b", matricule.upper()):
        return "Gouvernemental"
    
    # Véhicule particulier: format XXX تونس YYYY
    if "تونس" in matricule or "TU" in matricule.upper():
        return "Véhicule Particulier"
    
    return "Véhicule Particulier"

def traiter_image(image):
    """Traite l'image et extrait le texte"""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 11, 17, 17)
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
    
    resultats = reader.readtext(thresh, detail=0)
    texte = "".join(resultats)
    
    return formatter_matricule_tunisienne(texte)

def formatter_matricule_tunisienne(texte):
    """Formate le matricule tunisien"""
    if not texte:
        return None
    
    texte_original = texte
    texte = texte.replace(" ", "").replace("-", "").replace("ـ", "").upper()
    
    # Format 1 : 236 تونس 2203
    match1 = re.search(r"(\d{1,3})[Tت]?ونس(\d{1,4})", texte)
    if match1:
        return f"{match1.group(1)} تونس {match1.group(2)}"
    
    # Format 2 : 123456 نت (flexible - accepte 4 à 7 chiffres)
    match2 = re.search(r"(\d{4,7})نت", texte)
    if match2:
        return f"{match2.group(1)} نت"
    
    # Format 2 bis : نت suivi de chiffres
    match2b = re.search(r"نت(\d{4,7})", texte)
    if match2b:
        return f"{match2b.group(1)} نت"
    
    # Format 3 : 12_345678
    match3 = re.search(r"(\d{2})_(\d{6})", texte)
    if match3:
        return f"{match3.group(1)}_{match3.group(2)}"
    
    # Si on trouve "نت" dans le texte original, extraire tous les chiffres
    if "نت" in texte_original or "NT" in texte_original.upper():
        chiffres = re.findall(r"\d+", texte_original)
        if chiffres:
            tous_chiffres = "".join(chiffres)
            if len(tous_chiffres) >= 4:
                return f"{tous_chiffres} نت"
    
    # Si on trouve "تونس" dans le texte original, extraire tous les chiffres
    if "تونس" in texte_original or "TUNIS" in texte_original.upper():
        chiffres = re.findall(r"\d+", texte_original)
        if len(chiffres) >= 2:
            return f"{chiffres[0]} تونس {chiffres[1]}"
        elif len(chiffres) == 1 and len(chiffres[0]) >= 5:
            # Séparer les chiffres
            num = chiffres[0]
            if len(num) == 7:
                return f"{num[:3]} تونس {num[3:]}"
    
    # 7 chiffres collés
    if re.match(r"^\d{7}$", texte):
        return f"{texte[:3]} تونس {texte[3:]}"
    
    # Dernier recours : si on a des chiffres, les retourner
    chiffres = re.findall(r"\d+", texte_original)
    if chiffres:
        tous_chiffres = " ".join(chiffres)
        return tous_chiffres
    
    return None

def afficher_ocr(image):
    """Affiche les résultats OCR sur l'image"""
    try:
        results = reader.readtext(image)
        for (bbox, text, prob) in results:
            (top_left, top_right, bottom_right, bottom_left) = bbox
            top_left = tuple(map(int, top_left))
            bottom_right = tuple(map(int, bottom_right))
            
            cv2.rectangle(image, top_left, bottom_right, (0,255,0), 2)
            cv2.putText(image, text, top_left, cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
        
        cv2.imshow("OCR Detection", image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    except Exception as e:
        print("⚠️ Erreur affichage OCR :", e)

def main():
    """Fonction principale"""
    # Initialiser la base de données
    init_db()
    
    cap = cv2.VideoCapture(CAMERA_INDEX)
    
    if not cap.isOpened():
        print("❌ Impossible d'ouvrir la caméra")
        return
    
    print("=" * 60)
    print("🚦 SYSTÈME DE GESTION D'ACCÈS VÉHICULES")
    print("=" * 60)
    print("📷 Caméra activée")
    print("👉 Appuyez sur 'S' pour capturer la plaque")
    print("👉 Appuyez sur 'Q' pour quitter")
    print("=" * 60)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Impossible de lire la caméra")
            break
        
        cv2.imshow("Camera - Detection Matricule", frame)
        
        key = cv2.waitKey(1)
        
        if key == ord('s') or key == ord('S'):
            cv2.imwrite("capture.jpg", frame)
            print("\n💾 Image capturée : capture.jpg")
            
            cap.release()
            cv2.destroyAllWindows()
            
            # Afficher OCR
            afficher_ocr(frame)
            
            # Traiter l'image
            matricule = traiter_image(frame)
            
            if matricule:
                type_vehicule = identifier_type_matricule(matricule)
                
                print("\n" + "=" * 60)
                print("✅ RÉSULTATS:")
                print("=" * 60)
                print(f"📋 Matricule détecté : {matricule}")
                print(f"🚗 Type de véhicule : {type_vehicule}")
                
                # Enregistrer dans la base de données
                date_heure = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                statut = "AUTORISÉ"
                
                enregistrer_acces(matricule, date_heure, statut, type_vehicule)
                
                print(f"💾 Accès enregistré dans la base de données")
                print(f"📅 Date/Heure : {date_heure}")
                print(f"✓ Statut : {statut}")
                print("=" * 60)
                print("\n🌐 Vérifiez le dashboard pour voir le résultat!")
            else:
                print("\n❌ Aucun matricule détecté")
            
            return
        
        if key == ord('q') or key == ord('Q'):
            print("\n🛑 Arrêt du programme")
            break
    
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
