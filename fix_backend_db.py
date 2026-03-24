"""
Script pour initialiser la base de données backend
"""
import sys
sys.path.insert(0, 'backend')

from backend.database import init_database

print("🔧 Initialisation de la base de données backend...")
init_database()
print("✅ Base de données backend initialisée avec succès!")
