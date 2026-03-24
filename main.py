from ocr import extraire_matricule_camera
from database import enregistrer_acces, init_db
from datetime import datetime


def main():
    # Initialiser la base de données
    init_db()
    
    print("🚦 Système de Gestion d'Accès Véhicules")
    print("=" * 50)
    
    # Extraire le matricule directement depuis la caméra
    matricule, type_vehicule = extraire_matricule_camera()
    
    if matricule:
        print(f"\n✅ Matricule détecté : {matricule}")
        print(f"🚗 Type de véhicule : {type_vehicule}")
        
        # Enregistrer dans la base de données
        date_heure = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        statut = "AUTORISÉ"
        
        enregistrer_acces(matricule, date_heure, statut, type_vehicule)
        print(f"💾 Accès enregistré dans la base de données")
        print(f"📅 Date/Heure : {date_heure}")
        print(f"✓ Statut : {statut}")
    else:
        print("\n❌ Aucun matricule détecté")
    

if __name__ == "__main__":
    main()
