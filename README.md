# neoidear - Ear Segmentation AI API

---
title: Pyhtoneardetection
emoji: 🏆
colorFrom: pink
colorTo: red
sdk: docker
pinned: false
---

API de detección y segmentación de orejas usando inteligencia artificial, con integración a Firebase para gestión de neonatos.

## Características

- ✅ Detección y segmentación de orejas en imágenes
- ✅ Procesamiento por lotes de múltiples imágenes
- ✅ Integración con Firebase Firestore y Storage
- ✅ Asociación automática de fotos con neonatos
- ✅ Identificación de neonatos mediante comparación de imágenes
- ✅ API RESTful con FastAPI
- ✅ Documentación completa incluida

## Endpoints Principales

- `POST /process-image` - Procesa una imagen de oreja
- `POST /process-batch` - Procesa múltiples imágenes en lote
- `POST /neonatos/{id}/fotos` - Guarda una foto asociada a un neonato
- `POST /identify-neonato` - Identifica a qué neonato pertenece una foto

## Documentación Completa

Ver [DOCUMENTACION.md](./DOCUMENTACION.md) para documentación detallada de la API.

## Configuración

1. Instalar dependencias: `pip install -r requirements.txt`
2. Configurar Firebase (ver DOCUMENTACION.md)
3. Ejecutar: `uvicorn app:app --host 0.0.0.0 --port 7860`

## Uso en Hugging Face Spaces

Esta aplicación está configurada para ejecutarse en Hugging Face Spaces usando Docker.

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference
