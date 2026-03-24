"""
Traite capture.jpg directement et enregistre dans la base de données
"""
import cv2
import easyocr
import re
from database import init_db, enregistrer_acces
from config import LANGUES_OCR
from datetime import datetime

reader = easyocr.Reader(LANGUES_OCR, gpu=False)

def identifier_type_matricule(matricule):
    if not matricule:
        return "Inconnu"
    chiffres = re.findall(r"\d+", matricule)
    if not chiffres:
        return "Inconnu"
    if "نت" in matricule:
        return "Taxi"
    if chiffres[0] and chiffres[0][0] in ['7', '8', '9']:
        return "Transport"
    if "RS" in matricule.upper():
        return "Location"
    if "تونس" in matricule:
        return "Véhicule Particulier"
    return "Véhicule Particulier"

def extraire_depuis_image(image_path):
    img = cv2.imread(image_path)
    if img is None:
        print(f"❌ Image non trouvée : {image_path}")
        return None

    # OCR directement sur l'image originale (sans resize pour éviter le crash)
    r1 = reader.readtext(img, detail=0)
    print(f"🧾 OCR résultats: {r1}")

    texte = " ".join(r1)
    print(f"📝 Texte détecté: {texte}")

    chiffres = re.findall(r"\d+", texte)
    tous_chiffres = "".join(chiffres)
    a_nt = "نت" in texte
    a_tunis = "تونس" in texte

    print(f"🔢 Chiffres: {tous_chiffres} | نت: {a_nt} | تونس: {a_tunis}")

    # Format نت (Taxi)
    if a_nt and tous_chiffres:
        return f"{tous_chiffres} نت"

    # Format تونس (Particulier)
    if a_tunis and len(chiffres) >= 2:
        return f"{chiffres[0]} تونس {chiffres[1]}"

    # 6 chiffres sans arabe = Taxi (نت)
    if len(tous_chiffres) == 6 and not a_tunis:
        print("⚠️  6 chiffres → format Taxi (نت) supposé")
        return f"{tous_chiffres} نت"

    # 7 chiffres = تونس
    if len(tous_chiffres) == 7:
        return f"{tous_chiffres[:3]} تونس {tous_chiffres[3:]}"

    if tous_chiffres:
        return tous_chiffres

    return None

def main():
    init_db()

    print("=" * 60)
    print("🔍 TRAITEMENT DE capture.jpg")
    print("=" * 60)

    matricule = extraire_depuis_image("capture.jpg")

    if matricule:
        type_vehicule = identifier_type_matricule(matricule)
        date_heure = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        statut = "AUTORISÉ"

        print(f"\n✅ Matricule: {matricule}")
        print(f"🚗 Type: {type_vehicule}")
        print(f"📅 Date: {date_heure}")

        enregistrer_acces(matricule, date_heure, statut, type_vehicule)
        print(f"\n💾 Enregistré dans la base de données!")
        print("🌐 Rafraîchissez le dashboard pour voir le résultat!")
    else:
        print("\n❌ Aucun matricule détecté dans capture.jpg")

if __name__ == "__main__":
    main()
