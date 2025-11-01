import firebase_admin
from firebase_admin import credentials, firestore, storage
import os

# Configuración de Firebase
FIREBASE_CONFIG = {
    "apiKey": "AIzaSyDJKOVES8P_BPkIdDJ0iNHU5fPGwGiSBUs",
    "authDomain": "neonatosclamptesis-fb6d7.firebaseapp.com",
    "projectId": "neonatosclamptesis-fb6d7",
    "storageBucket": "neonatosclamptesis-fb6d7.firebasestorage.app",
    "messagingSenderId": "1000104650019",
    "appId": "1:1000104650019:web:d6da8ebb257f981f045896"
}

# Inicializar Firebase Admin SDK
# NOTA: Firebase Admin SDK requiere credenciales de servicio (archivo JSON)
# Descargar desde: Firebase Console > Configuración del proyecto > Cuentas de servicio
# Guardar como 'firebase_credentials.json' en la raíz del proyecto o establecer FIREBASE_CREDENTIALS_PATH

db = None
bucket = None

try:
    # Si ya está inicializado, obtener la app existente
    app = firebase_admin.get_app()
    db = firestore.client()
    bucket = storage.bucket()
except ValueError:
    # Intentar inicializar
    cred_path = os.getenv('FIREBASE_CREDENTIALS_PATH', 'firebase_credentials.json')
    
    if os.path.exists(cred_path):
        try:
            cred = credentials.Certificate(cred_path)
            app = firebase_admin.initialize_app(cred, {
                'storageBucket': FIREBASE_CONFIG['storageBucket']
            })
            db = firestore.client()
            bucket = storage.bucket()
            print(f"Firebase inicializado correctamente con credenciales de {cred_path}")
        except Exception as e:
            print(f"Error inicializando Firebase con credenciales: {e}")
            print("Firebase no estará disponible. Algunos endpoints no funcionarán.")
    else:
        print(f"Advertencia: Archivo de credenciales no encontrado en {cred_path}")
        print("Firebase no estará disponible. Algunos endpoints no funcionarán.")
        print("Para usar Firebase:")
        print("1. Ve a Firebase Console > Configuración del proyecto > Cuentas de servicio")
        print("2. Genera una nueva clave privada (JSON)")
        print("3. Guarda el archivo como 'firebase_credentials.json' en la raíz del proyecto")

