import cv2
import easyocr
import re
from config import LANGUES_OCR, CAMERA_INDEX
from database import init_db, enregistrer_acces
from datetime import datetime

reader = easyocr.Reader(LANGUES_OCR, gpu=False)

def extraire_matricule(image):
    resultats_finaux = []

    # Version 1: image originale
    r1 = reader.readtext(image, detail=0)
    resultats_finaux += r1

    # Version 2: agrandie x2
    img2 = cv2.resize(image, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    r2 = reader.readtext(img2, detail=0)
    resultats_finaux += r2

    # Version 3: niveaux de gris + contraste
    gray = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    r3 = reader.readtext(gray, detail=0)
    resultats_finaux += r3

    # Version 4: seuillage adaptatif
    blur = cv2.GaussianBlur(gray, (5,5), 0)
    thresh = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 11, 2)
    r4 = reader.readtext(thresh, detail=0)
    resultats_finaux += r4

    texte = " ".join(resultats_finaux)
    print(f"🧾 OCR complet: {resultats_finaux}")

    chiffres = re.findall(r"\d+", texte)
    tous_chiffres = "".join(chiffres)
    a_nt    = "نت" in texte
    a_tunis = "تونس" in texte

    print(f"🔢 Chiffres: {tous_chiffres} | نت: {a_nt} | تونس: {a_tunis}")

    if a_nt and tous_chiffres:
        return f"{tous_chiffres} نت"
    if a_tunis and len(chiffres) >= 2:
        return f"{chiffres[0]} تونس {chiffres[1]}"
    if a_tunis and len(tous_chiffres) >= 5:
        return f"{tous_chiffres[:3]} تونس {tous_chiffres[3:]}"

    # Si l'arabe n'est pas détecté mais on a exactement 6 chiffres → Taxi نت
    chiffres_propres = re.findall(r"\d{4,7}", texte)
    if chiffres_propres:
        meilleur = max(chiffres_propres, key=len)
        if len(meilleur) == 6:
            print(f"⚠️  Arabe non détecté - 6 chiffres trouvés → Taxi supposé")
            return f"{meilleur} نت"
        if len(meilleur) == 7:
            print(f"⚠️  Arabe non détecté - 7 chiffres trouvés → Particulier supposé")
            return f"{meilleur[:3]} تونس {meilleur[3:]}"

    print("❌ Ni نت ni تونس détecté")
    return None

def main():
    init_db()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("❌ Impossible d'ouvrir la caméra")
        return

    print("=" * 50)
    print("🚦 GESTION D'ACCÈS VÉHICULES")
    print("=" * 50)
    print("📷 Appuyez sur 'S' pour capturer | 'Q' pour quitter")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        cv2.imshow("Camera - Detection Matricule", frame)
        key = cv2.waitKey(1)

        if key == ord('s') or key == ord('S'):
            cv2.imwrite("capture.jpg", frame)
            cap.release()
            cv2.destroyAllWindows()

            matricule = extraire_matricule(frame)

            if matricule:
                date_heure = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                statut = "AUTORISÉ"
                enregistrer_acces(matricule, date_heure, statut)
                print(f"\n✅ Matricule : {matricule}")
                print(f"📅 Date      : {date_heure}")
                print(f"✓  Statut    : {statut}")
                print("💾 Enregistré! Rafraîchissez le dashboard.")
            else:
                print("\n❌ Aucun matricule détecté")
            return

        if key == ord('q') or key == ord('Q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
