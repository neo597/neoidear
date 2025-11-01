# Documentación API - Ear Segmentation AI

## Descripción General

Esta API permite procesar imágenes de orejas para detectar y segmentar oídos, además de gestionar fotos de neonatos en Firebase y realizar identificación automática de neonatos basada en comparación de imágenes.

## Endpoints Disponibles

### 1. GET `/`
Endpoint de bienvenida.

**Respuesta:**
```json
{
  "Hello": "World!",
  "description": "Ear Segmentation AI API"
}
```

---

### 2. POST `/process-image`
Procesa una imagen para detectar y segmentar oídos.

**Parámetros:**
- `file` (UploadFile): Archivo de imagen (JPEG, PNG, etc.)
- `return_visualization` (bool, opcional): Si es `True`, devuelve visualización además de los resultados

**Respuesta Exitosa:**
```json
{
  "has_ear": true,
  "ear_percentage": 15.32,
  "ear_area": 45320,
  "filename": "oreja.jpg",
  "file_size": 125432
}
```

Si `return_visualization=true`:
```json
{
  "has_ear": true,
  "ear_percentage": 15.32,
  "ear_area": 45320,
  "filename": "oreja.jpg",
  "file_size": 125432,
  "visualization": "base64_encoded_image..."
}
```

**Ejemplo de uso:**
```bash
curl -X POST "http://localhost:7860/process-image" \
  -F "file=@oreja.jpg" \
  -F "return_visualization=true"
```

---

### 3. POST `/process-batch`
Procesa múltiples imágenes en lote.

**Parámetros:**
- `files` (List[UploadFile]): Lista de archivos de imagen

**Respuesta Exitosa:**
```json
{
  "results": [
    {
      "filename": "oreja1.jpg",
      "has_ear": true,
      "ear_percentage": 15.32,
      "ear_area": 45320
    },
    {
      "filename": "oreja2.jpg",
      "has_ear": false,
      "ear_percentage": 0.0,
      "ear_area": null
    }
  ],
  "detection_rate": 50.0,
  "average_ear_area": 22660.0,
  "total_images": 2
}
```

**Ejemplo de uso:**
```bash
curl -X POST "http://localhost:7860/process-batch" \
  -F "files=@oreja1.jpg" \
  -F "files=@oreja2.jpg"
```

---

### 4. POST `/neonatos/{neonato_id}/fotos`
Guarda una foto de oreja (en base64) asociada a un neonato específico en Firebase.

**Parámetros en la URL:**
- `neonato_id` (string): ID del neonato en Firebase Firestore

**Body (JSON):**
```json
{
  "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQ...",
  "lado": "derecha"
}
```

**Campos del Body:**
- `foto_base64` (string): Imagen codificada en base64 (puede incluir prefijo `data:image/jpeg;base64,`)
- `lado` (string): Debe ser `"derecha"` o `"izquierda"`

**Respuesta Exitosa:**
```json
{
  "neonato_id": "D5RfI53JvzwSnYeuSTyL",
  "url_foto": "https://neonatosclamptesis-fb6d7.firebasestorage.app/neonatos/D5RfI53JvzwSnYeuSTyL/oreja_derecha_1760475315_4192440d.jpg",
  "lado": "derecha",
  "fecha": "2025-01-15T10:30:45.123456",
  "mensaje": "Foto guardada exitosamente"
}
```

**Errores posibles:**
- `400`: El lado debe ser 'derecha' o 'izquierda'
- `404`: Neonato con ID {neonato_id} no encontrado
- `500`: Error guardando foto o Firebase no disponible

**Ejemplo de uso:**
```bash
curl -X POST "http://localhost:7860/neonatos/D5RfI53JvzwSnYeuSTyL/fotos" \
  -H "Content-Type: application/json" \
  -d '{
    "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
    "lado": "derecha"
  }'
```

**Ejemplo en JavaScript (Frontend):**
```javascript
async function guardarFotoNeonato(neonatoId, fotoBase64, lado) {
  const response = await fetch(`/neonatos/${neonatoId}/fotos`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      foto_base64: fotoBase64,
      lado: lado
    })
  });
  
  const data = await response.json();
  return data;
}

// Convertir File a base64
function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = () => resolve(reader.result);
    reader.onerror = error => reject(error);
  });
}

// Uso
const fileInput = document.querySelector('input[type="file"]');
const file = fileInput.files[0];
const base64 = await fileToBase64(file);

await guardarFotoNeonato('D5RfI53JvzwSnYeuSTyL', base64, 'derecha');
```

---

### 5. POST `/identify-neonato`
Identifica a qué neonato pertenece una foto de oreja comparándola con las fotos existentes en Firebase.

**Body (JSON):**
```json
{
  "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQ..."
}
```

**Campos del Body:**
- `foto_base64` (string): Imagen de oreja codificada en base64

**Respuesta Exitosa (coincidencia encontrada):**
```json
{
  "neonato_id": "D5RfI53JvzwSnYeuSTyL",
  "confidence": 0.856,
  "mensaje": "Neonato identificado exitosamente",
  "matches": [
    {
      "neonato_id": "D5RfI53JvzwSnYeuSTyL",
      "nombre_neonato": "Adrian Baeza",
      "confidence": 0.856,
      "foto_matched": "https://neonatosclamptesis-fb6d7.firebasestorage.app/neonatos/D5RfI53JvzwSnYeuSTyL/oreja_derecha_1760475315_4192440d.jpg"
    },
    {
      "neonato_id": "OtroID123",
      "nombre_neonato": "Juan Pérez",
      "confidence": 0.623,
      "foto_matched": "https://..."
    }
  ]
}
```

**Respuesta (no se detectó oreja):**
```json
{
  "neonato_id": null,
  "confidence": 0.0,
  "mensaje": "No se detectó oreja en la imagen",
  "matches": []
}
```

**Respuesta (sin coincidencias suficientes):**
```json
{
  "neonato_id": null,
  "confidence": 0.0,
  "mensaje": "No se encontró coincidencia con suficiente confianza",
  "matches": [
    {
      "neonato_id": "OtroID123",
      "nombre_neonato": "Juan Pérez",
      "confidence": 0.45,
      "foto_matched": "https://..."
    }
  ]
}
```

**Notas:**
- El algoritmo compara la imagen de entrada con todas las fotos almacenadas en Firebase
- Retorna el top 5 de coincidencias ordenadas por confianza
- Se considera una identificación exitosa si el `confidence` es mayor a 0.6 (60%)
- El score de confianza se calcula basándose en:
  - Porcentaje de área de oreja (30%)
  - Área absoluta de oreja (30%)
  - Comparación de histogramas (40%)

**Ejemplo de uso:**
```bash
curl -X POST "http://localhost:7860/identify-neonato" \
  -H "Content-Type: application/json" \
  -d '{
    "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
  }'
```

**Ejemplo en JavaScript (Frontend):**
```javascript
async function identificarNeonato(fotoBase64) {
  const response = await fetch('/identify-neonato', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      foto_base64: fotoBase64
    })
  });
  
  const data = await response.json();
  return data;
}

// Uso
const fileInput = document.querySelector('input[type="file"]');
const file = fileInput.files[0];
const base64 = await fileToBase64(file);

const resultado = await identificarNeonato(base64);

if (resultado.neonato_id) {
  console.log(`Neonato identificado: ${resultado.neonato_id}`);
  console.log(`Confianza: ${(resultado.confidence * 100).toFixed(1)}%`);
} else {
  console.log('No se encontró coincidencia');
  console.log('Posibles coincidencias:', resultado.matches);
}
```

---

## Estructura de Datos en Firebase

### Colección: `neonatos`

**Estructura del documento:**
```json
{
  "estado": true,
  "fecha": "2025-10-09T02:52:53.677Z",
  "fecha_nacimiento": "2025-10-08",
  "fotos_oreja_derecha": [
    "https://neoidapp.infinityfreeapp.com/uploads/neonatos/D5RfI53JvzwSnYeuSTyL/oreja_derecha_1760475315_4192440d.jpg",
    "https://neoidapp.infinityfreeapp.com/uploads/neonatos/D5RfI53JvzwSnYeuSTyL/oreja_derecha_1760482137_2b30ce80.jpg"
  ],
  "fotos_oreja_izquierda": [
    "https://..."
  ],
  "hora_nacimiento": "21:52",
  "id_madre": "q7bqAWK0DM9T37qADUfp",
  "nombre_neonato": "Adrian Baeza",
  "observaciones": "23423",
  "pa": 234234,
  "pc": 234,
  "permeabilidad_rectal": "Si",
  "peso": 435,
  "pt": 324,
  "qr_id": "1A2B",
  "se_encuentra_en": "234",
  "servicio": "324",
  "sexo": "M",
  "talla": 432
}
```

**Campos relacionados con fotos:**
- `fotos_oreja_derecha` (array): URLs de fotos de la oreja derecha
- `fotos_oreja_izquierda` (array): URLs de fotos de la oreja izquierda

---

## Configuración de Firebase

La aplicación utiliza Firebase Admin SDK. Para configurarlo:

### Paso 1: Obtener credenciales de servicio

1. Ve a [Firebase Console](https://console.firebase.google.com/)
2. Selecciona tu proyecto: `neonatosclamptesis-fb6d7`
3. Ve a **Configuración del proyecto** (ícono de engranaje)
4. Ve a la pestaña **Cuentas de servicio**
5. Haz clic en **Generar nueva clave privada**
6. Se descargará un archivo JSON con las credenciales

### Paso 2: Guardar las credenciales

**Opción A: Archivo en la raíz del proyecto**
- Guarda el archivo JSON descargado como `firebase_credentials.json` en la raíz del proyecto
- El archivo `.gitignore` ya está configurado para no subir este archivo a git

**Opción B: Variable de entorno**
- Establece la variable de entorno `FIREBASE_CREDENTIALS_PATH` con la ruta completa al archivo JSON
- Ejemplo: `export FIREBASE_CREDENTIALS_PATH=/path/to/credentials.json`

### Paso 3: Verificar configuración

Al iniciar la aplicación, deberías ver en los logs:
```
Firebase inicializado correctamente con credenciales de firebase_credentials.json
```

Si no ves este mensaje, verifica:
- Que el archivo existe en la ruta correcta
- Que el archivo JSON es válido
- Que las credenciales tienen permisos para Firestore y Storage

**Archivo de configuración:** `firebase_config.py`

**Configuración del proyecto:**
```python
FIREBASE_CONFIG = {
    "apiKey": "AIzaSyDJKOVES8P_BPkIdDJ0iNHU5fPGwGiSBUs",
    "authDomain": "neonatosclamptesis-fb6d7.firebaseapp.com",
    "projectId": "neonatosclamptesis-fb6d7",
    "storageBucket": "neonatosclamptesis-fb6d7.firebasestorage.app",
    "messagingSenderId": "1000104650019",
    "appId": "1:1000104650019:web:d6da8ebb257f981f045896"
}
```

**Importante:** 
- Las credenciales de servicio (JSON) son diferentes a las credenciales de cliente web
- No compartas el archivo JSON de credenciales públicamente
- Asegúrate de que Firestore y Storage estén habilitados en tu proyecto Firebase

---

## Algoritmo de Identificación

El sistema de identificación utiliza un algoritmo de comparación de imágenes basado en:

1. **Extracción de características:**
   - Porcentaje de área de oreja en la imagen
   - Área absoluta de la oreja en píxeles
   - Histograma de la imagen (distribución de intensidades)

2. **Comparación:**
   - Comparación del porcentaje de área (peso: 30%)
   - Comparación del área absoluta (peso: 30%)
   - Correlación de histogramas (peso: 40%)

3. **Umbrales:**
   - **Umbral mínimo para considerar coincidencia:** 0.3 (30%)
   - **Umbral para identificación exitosa:** 0.6 (60%)

4. **Resultado:**
   - Retorna el top 5 de coincidencias ordenadas por confianza
   - Solo identifica si la mejor coincidencia supera el umbral de 60%

---

## Códigos de Estado HTTP

- `200`: Petición exitosa
- `400`: Error en los parámetros de la petición
- `404`: Recurso no encontrado (neonato no existe)
- `500`: Error interno del servidor

---

## Dependencias Principales

- `fastapi`: Framework web
- `earsegmentationai`: Procesamiento de imágenes de orejas
- `firebase-admin`: SDK de Firebase para Python
- `opencv-python-headless`: Procesamiento de imágenes y comparación
- `pillow`: Manipulación de imágenes
- `numpy`: Cálculos numéricos

---

## Ejemplos de Integración Completa

### Flujo completo: Guardar foto y luego identificar

```javascript
// 1. Guardar foto del neonato
async function guardarYIdentificar(neonatoId, nuevaFotoBase64, lado) {
  // Guardar la foto
  const resultadoGuardado = await guardarFotoNeonato(neonatoId, nuevaFotoBase64, lado);
  console.log('Foto guardada:', resultadoGuardado.url_foto);
  
  // Ahora usar esa misma foto para identificar (ejemplo de uso)
  const resultadoIdentificacion = await identificarNeonato(nuevaFotoBase64);
  
  if (resultadoIdentificacion.neonato_id === neonatoId) {
    console.log('Identificación correcta!');
  } else {
    console.log('La identificación no coincide con el neonato guardado');
  }
  
  return {
    guardado: resultadoGuardado,
    identificacion: resultadoIdentificacion
  };
}
```

### Flujo de identificación con múltiples intentos

```javascript
async function identificarConReintentos(fotoBase64, maxReintentos = 3) {
  for (let i = 0; i < maxReintentos; i++) {
    const resultado = await identificarNeonato(fotoBase64);
    
    if (resultado.neonato_id && resultado.confidence > 0.7) {
      return resultado; // Confianza alta, retornar
    }
    
    if (resultado.matches.length > 0 && resultado.matches[0].confidence > 0.5) {
      // Confianza media, podría ser correcto pero con baja certeza
      return resultado;
    }
    
    // Esperar un poco antes del siguiente intento
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  
  return { neonato_id: null, confidence: 0.0, mensaje: "No se pudo identificar después de múltiples intentos" };
}
```

---

## Notas de Rendimiento

- El procesamiento de imágenes puede tomar entre 1-5 segundos por imagen
- La identificación de neonatos puede tomar más tiempo dependiendo del número de neonatos y fotos almacenadas
- Se recomienda usar imágenes con resolución moderada (máximo 1920x1080) para optimizar el rendimiento
- Las fotos se almacenan en Firebase Storage con URLs públicas

---

## Troubleshooting

### Error: "Firebase no está disponible"
- Verificar que las credenciales de Firebase estén configuradas correctamente
- Asegurarse de que el proyecto Firebase tenga habilitado Firestore y Storage

### Error: "No se detectó oreja en la imagen"
- Verificar que la imagen contenga claramente una oreja
- Asegurarse de que la imagen esté bien iluminada y enfocada
- Intentar recortar la imagen para mostrar solo la oreja

### Error: "No se encontró coincidencia con suficiente confianza"
- Asegurarse de que el neonato tenga fotos previamente guardadas
- Verificar que las fotos existentes sean de buena calidad
- Intentar con una foto tomada en condiciones similares a las fotos guardadas

---

## Contacto y Soporte

Para más información o soporte, consultar la documentación del proyecto o contactar al equipo de desarrollo.

