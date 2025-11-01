from fastapi import FastAPI, File, UploadFile, HTTPException, Body
from fastapi.responses import JSONResponse
from earsegmentationai import ImageProcessor
from pydantic import BaseModel
from typing import Optional, List
import io
import tempfile
import os
import base64
import hashlib
from datetime import datetime
from PIL import Image
import cv2
import numpy as np
import requests

# Firebase imports
try:
    from firebase_config import db, bucket, FIREBASE_CONFIG
    FIREBASE_AVAILABLE = True
except Exception as e:
    print(f"Warning: Firebase no disponible: {e}")
    FIREBASE_AVAILABLE = False
    db = None
    bucket = None

app = FastAPI(title="Ear Segmentation AI API", version="1.0.0")

# Initialize processor (use cpu for Docker environments)
processor = ImageProcessor(device="cpu")

@app.get("/")
def greet_json():
    return {"Hello": "World!", "description": "Ear Segmentation AI API"}

@app.post("/process-image")
async def process_image(
    file: UploadFile = File(...),
    return_visualization: bool = False
):
    """
    Procesa una imagen para detectar y segmentar oídos.
    
    Parameters:
    - file: Archivo de imagen (JPEG, PNG, etc.)
    - return_visualization: Si es True, devuelve visualización además de los resultados
    
    Returns:
    - has_ear: Boolean indicando si se detectó un oído
    - ear_percentage: Porcentaje del área de la imagen que ocupa el oído
    - ear_area: Área del oído en píxeles
    """
    try:
        # Leer el archivo subido
        contents = await file.read()
        
        # Guardar temporalmente en disco para procesar
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
            tmp_file.write(contents)
            tmp_path = tmp_file.name
        
        try:
            # Procesar la imagen
            result = processor.process(
                tmp_path,
                return_visualization=return_visualization
            )
            
            # Preparar respuesta
            response = {
                "has_ear": result.has_ear,
                "ear_percentage": round(result.ear_percentage, 2),
                "ear_area": result.ear_area if hasattr(result, 'ear_area') else None,
                "filename": file.filename,
                "file_size": len(contents)
            }
            
            # Agregar visualización si se solicitó
            if return_visualization and hasattr(result, 'visualization'):
                # Convertir visualización a base64 si está disponible
                vis_img = result.visualization
                vis_bytes = io.BytesIO()
                if isinstance(vis_img, Image.Image):
                    vis_img.save(vis_bytes, format='PNG')
                    import base64
                    response["visualization"] = base64.b64encode(vis_bytes.getvalue()).decode('utf-8')
            
            return JSONResponse(content=response)
            
        finally:
            # Limpiar archivo temporal
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error procesando imagen: {str(e)}")

@app.post("/process-batch")
async def process_batch(files: list[UploadFile] = File(...)):
    """
    Procesa múltiples imágenes en lote.
    
    Parameters:
    - files: Lista de archivos de imagen
    
    Returns:
    - results: Lista de resultados para cada imagen
    - detection_rate: Porcentaje de imágenes con oídos detectados
    - average_ear_area: Área promedio de oídos en píxeles
    """
    try:
        results = []
        image_paths = []
        
        # Guardar temporalmente las imágenes
        with tempfile.TemporaryDirectory() as tmpdir:
            for file in files:
                contents = await file.read()
                temp_path = os.path.join(tmpdir, file.filename)
                with open(temp_path, 'wb') as f:
                    f.write(contents)
                image_paths.append(temp_path)
            
            # Procesar en lote
            batch_results = processor.process(image_paths)
            
            # Procesar resultados individuales
            for i, file in enumerate(files):
                result = batch_results[i] if isinstance(batch_results, list) else batch_results
                results.append({
                    "filename": file.filename,
                    "has_ear": result.has_ear,
                    "ear_percentage": round(result.ear_percentage, 2),
                    "ear_area": result.ear_area if hasattr(result, 'ear_area') else None
                })
        
        # Calcular estadísticas
        detected_count = sum(1 for r in results if r["has_ear"])
        detection_rate = (detected_count / len(results) * 100) if results else 0
        avg_ear_area = sum(r["ear_area"] or 0 for r in results) / len(results) if results else 0
        
        return JSONResponse(content={
            "results": results,
            "detection_rate": round(detection_rate, 1),
            "average_ear_area": round(avg_ear_area, 0),
            "total_images": len(results)
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error procesando lote: {str(e)}")


# Modelos Pydantic para las peticiones
class FotoBase64Request(BaseModel):
    foto_base64: str
    lado: str  # "derecha" o "izquierda"

class IdentificarFotoRequest(BaseModel):
    foto_base64: str


def decode_base64_image(base64_string: str) -> Image.Image:
    """Decodifica una imagen en base64 a PIL Image"""
    try:
        # Remover el prefijo si existe (data:image/jpeg;base64,)
        if ',' in base64_string:
            base64_string = base64_string.split(',')[1]
        
        image_data = base64.b64decode(base64_string)
        image = Image.open(io.BytesIO(image_data))
        return image
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error decodificando imagen base64: {str(e)}")


def upload_image_to_firebase_storage(image_bytes: bytes, filename: str) -> str:
    """Sube una imagen a Firebase Storage y retorna la URL pública"""
    if not FIREBASE_AVAILABLE or not bucket:
        raise HTTPException(status_code=500, detail="Firebase Storage no está disponible")
    
    try:
        blob = bucket.blob(filename)
        blob.upload_from_string(image_bytes, content_type='image/jpeg')
        blob.make_public()
        return blob.public_url
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error subiendo imagen a Firebase: {str(e)}")


def extract_image_features(image_path: str) -> dict:
    """Extrae características de una imagen para comparación"""
    try:
        result = processor.process(image_path)
        # Leer imagen y calcular características adicionales
        img = cv2.imread(image_path)
        if img is None:
            return None
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Calcular histograma como característica adicional
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist_normalized = hist.flatten() / hist.sum()
        
        features = {
            "ear_percentage": result.ear_percentage,
            "ear_area": result.ear_area if hasattr(result, 'ear_area') else 0,
            "has_ear": result.has_ear,
            "histogram": hist_normalized.tolist()
        }
        return features
    except Exception as e:
        print(f"Error extrayendo características: {e}")
        return None


def compare_images(image1_features: dict, image2_features: dict) -> float:
    """Compara dos imágenes y retorna un score de similitud (0-1)"""
    if not image1_features or not image2_features:
        return 0.0
    
    # Comparar porcentaje de oreja (similaridad basada en diferencia porcentual)
    ear_pct_diff = abs(image1_features["ear_percentage"] - image2_features["ear_percentage"])
    ear_pct_similarity = max(0, 1 - (ear_pct_diff / 100))  # Normalizar a 0-1
    
    # Comparar área de oreja
    if image1_features["ear_area"] and image2_features["ear_area"]:
        area_diff = abs(image1_features["ear_area"] - image2_features["ear_area"])
        max_area = max(image1_features["ear_area"], image2_features["ear_area"])
        area_similarity = max(0, 1 - (area_diff / max_area)) if max_area > 0 else 0
    else:
        area_similarity = 0.5
    
    # Comparar histogramas usando correlación
    try:
        hist1 = np.array(image1_features["histogram"])
        hist2 = np.array(image2_features["histogram"])
        hist_corr = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
        hist_corr = max(0, hist_corr)  # Asegurar que sea positivo
    except:
        hist_corr = 0.5
    
    # Score combinado (pesos: 30% porcentaje, 30% área, 40% histograma)
    similarity_score = (ear_pct_similarity * 0.3 + area_similarity * 0.3 + hist_corr * 0.4)
    
    return similarity_score


@app.post("/neonatos/{neonato_id}/fotos")
async def guardar_foto_neonato(
    neonato_id: str,
    request: FotoBase64Request = Body(...)
):
    """
    Guarda una foto de oreja (en base64) asociada a un neonato específico.
    
    Parameters:
    - neonato_id: ID del neonato en Firebase
    - foto_base64: Imagen codificada en base64
    - lado: "derecha" o "izquierda"
    
    Returns:
    - neonato_id: ID del neonato
    - url_foto: URL pública de la foto guardada
    - lado: Lado de la oreja
    - fecha: Fecha de subida
    """
    if not FIREBASE_AVAILABLE or not db:
        raise HTTPException(status_code=500, detail="Firebase no está disponible")
    
    try:
        # Decodificar imagen
        image = decode_base64_image(request.foto_base64)
        
        # Validar lado
        if request.lado not in ["derecha", "izquierda"]:
            raise HTTPException(status_code=400, detail="El lado debe ser 'derecha' o 'izquierda'")
        
        # Verificar que el neonato existe
        neonato_ref = db.collection('neonatos').document(neonato_id)
        neonato_doc = neonato_ref.get()
        
        if not neonato_doc.exists:
            raise HTTPException(status_code=404, detail=f"Neonato con ID {neonato_id} no encontrado")
        
        # Guardar imagen temporalmente para procesar
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
            image.save(tmp_file.name, 'JPEG')
            tmp_path = tmp_file.name
        
        try:
            # Generar nombre único para el archivo
            timestamp = int(datetime.now().timestamp())
            file_hash = hashlib.md5(request.foto_base64.encode()).hexdigest()[:8]
            filename = f"neonatos/{neonato_id}/oreja_{request.lado}_{timestamp}_{file_hash}.jpg"
            
            # Leer bytes de la imagen
            with open(tmp_path, 'rb') as f:
                image_bytes = f.read()
            
            # Subir a Firebase Storage
            url_foto = upload_image_to_firebase_storage(image_bytes, filename)
            
            # Actualizar documento del neonato en Firestore
            neonato_data = neonato_doc.to_dict()
            campo_fotos = f"fotos_oreja_{request.lado}"
            
            if campo_fotos not in neonato_data:
                neonato_data[campo_fotos] = []
            
            neonato_data[campo_fotos].append(url_foto)
            neonato_ref.update({campo_fotos: neonato_data[campo_fotos]})
            
            return JSONResponse(content={
                "neonato_id": neonato_id,
                "url_foto": url_foto,
                "lado": request.lado,
                "fecha": datetime.now().isoformat(),
                "mensaje": "Foto guardada exitosamente"
            })
            
        finally:
            # Limpiar archivo temporal
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error guardando foto: {str(e)}")


@app.post("/identify-neonato")
async def identificar_neonato(request: IdentificarFotoRequest = Body(...)):
    """
    Identifica a qué neonato pertenece una foto de oreja comparándola con las fotos existentes.
    
    Parameters:
    - foto_base64: Imagen de oreja codificada en base64
    
    Returns:
    - neonato_id: ID del neonato identificado (o null si no se encontró coincidencia)
    - confidence: Score de confianza (0-1)
    - matches: Lista de posibles coincidencias ordenadas por confianza
    """
    if not FIREBASE_AVAILABLE or not db:
        raise HTTPException(status_code=500, detail="Firebase no está disponible")
    
    try:
        # Decodificar imagen de entrada
        image = decode_base64_image(request.foto_base64)
        
        # Guardar imagen temporal para procesar
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_file:
            image.save(tmp_file.name, 'JPEG')
            tmp_path = tmp_file.name
        
        try:
            # Extraer características de la imagen de entrada
            input_features = extract_image_features(tmp_path)
            
            if not input_features or not input_features["has_ear"]:
                return JSONResponse(content={
                    "neonato_id": None,
                    "confidence": 0.0,
                    "mensaje": "No se detectó oreja en la imagen",
                    "matches": []
                })
            
            # Obtener todos los neonatos de Firestore
            neonatos_ref = db.collection('neonatos')
            neonatos = neonatos_ref.stream()
            
            matches = []
            
            # Procesar cada neonato
            for neonato_doc in neonatos:
                neonato_id = neonato_doc.id
                neonato_data = neonato_doc.to_dict()
                
                # Obtener todas las fotos de orejas del neonato
                fotos_derecha = neonato_data.get("fotos_oreja_derecha", [])
                fotos_izquierda = neonato_data.get("fotos_oreja_izquierda", [])
                todas_las_fotos = fotos_derecha + fotos_izquierda
                
                if not todas_las_fotos:
                    continue
                
                # Comparar con cada foto del neonato
                max_similarity = 0.0
                best_match_url = None
                
                for foto_url in todas_las_fotos:
                    try:
                        # Descargar imagen desde URL
                        response = requests.get(foto_url, timeout=5)
                        if response.status_code == 200:
                            # Guardar temporalmente
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp_foto:
                                tmp_foto.write(response.content)
                                tmp_foto_path = tmp_foto.name
                            
                            try:
                                # Extraer características de la foto del neonato
                                foto_features = extract_image_features(tmp_foto_path)
                                
                                if foto_features:
                                    # Comparar imágenes
                                    similarity = compare_images(input_features, foto_features)
                                    
                                    if similarity > max_similarity:
                                        max_similarity = similarity
                                        best_match_url = foto_url
                            finally:
                                if os.path.exists(tmp_foto_path):
                                    os.unlink(tmp_foto_path)
                    except Exception as e:
                        print(f"Error procesando foto {foto_url}: {e}")
                        continue
                
                # Si hay una similitud mínima, agregar a matches
                if max_similarity > 0.3:  # Umbral mínimo de 30%
                    matches.append({
                        "neonato_id": neonato_id,
                        "nombre_neonato": neonato_data.get("nombre_neonato", "Sin nombre"),
                        "confidence": round(max_similarity, 3),
                        "foto_matched": best_match_url
                    })
            
            # Ordenar matches por confianza (mayor a menor)
            matches.sort(key=lambda x: x["confidence"], reverse=True)
            
            # Determinar resultado
            neonato_identified = None
            confidence = 0.0
            
            if matches and matches[0]["confidence"] > 0.6:  # Umbral de confianza del 60%
                neonato_identified = matches[0]["neonato_id"]
                confidence = matches[0]["confidence"]
            
            return JSONResponse(content={
                "neonato_id": neonato_identified,
                "confidence": confidence,
                "mensaje": "Neonato identificado exitosamente" if neonato_identified else "No se encontró coincidencia con suficiente confianza",
                "matches": matches[:5]  # Top 5 coincidencias
            })
            
        finally:
            # Limpiar archivo temporal
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error identificando neonato: {str(e)}")
