

import os
import json
import logging
from io import BytesIO
from urllib.parse import unquote_plus

import boto3
from PIL import Image

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client("s3")

# Paramètres configurables via variables d'environnement
OUTPUT_BUCKET = os.environ.get("OUTPUT_BUCKET")
OUTPUT_PREFIX = os.environ.get("OUTPUT_PREFIX", "resized/")
RESIZE_WIDTH = int(os.environ.get("RESIZE_WIDTH", "1024"))
# Si True, on force la sortie en JPEG (pratique pour standardiser et réduire le poids)
FORCE_JPEG = os.environ.get("FORCE_JPEG", "true").lower() in ("1", "true", "yes")


def _resize_image(original_bytes: bytes) -> tuple[bytes, str]:
    """Resize (largeur fixe) en conservant le ratio.

    Retourne: (bytes_de_sortie, content_type)
    """
    with Image.open(BytesIO(original_bytes)) as img:
        img.load()  # charge les pixels en mémoire

        # Normalise les modes incompatibles avec JPEG
        if FORCE_JPEG and img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        w, h = img.size
        if w <= 0 or h <= 0:
            raise ValueError("Image invalide (dimensions <= 0)")

        # Si l'image est déjà plus petite que la cible, on la garde telle quelle
        if w <= RESIZE_WIDTH:
            resized = img
        else:
            new_h = int(h * (RESIZE_WIDTH / float(w)))
            resized = img.resize((RESIZE_WIDTH, new_h), Image.LANCZOS)

        out = BytesIO()

        if FORCE_JPEG:
            # Standard web: JPEG + optimisation
            resized.save(out, format="JPEG", quality=85, optimize=True)
            return out.getvalue(), "image/jpeg"

        # Sinon on conserve le format d'origine quand c'est possible
        fmt = (img.format or "PNG").upper()
        content_type = {
            "PNG": "image/png",
            "JPEG": "image/jpeg",
            "JPG": "image/jpeg",
            "WEBP": "image/webp",
        }.get(fmt, "application/octet-stream")

        # Paramètres raisonnables selon le format
        save_kwargs = {}
        if fmt in ("JPEG", "JPG"):
            save_kwargs = {"quality": 85, "optimize": True}
        elif fmt == "PNG":
            save_kwargs = {"optimize": True}

        resized.save(out, format=fmt, **save_kwargs)
        return out.getvalue(), content_type


def handler(event, context):
    """Handler Lambda déclenché par un event S3 (ObjectCreated).

    Logique:
    - lit l'objet uploadé dans le bucket d'entrée
    - resize via Pillow
    - écrit le résultat dans OUTPUT_BUCKET sous OUTPUT_PREFIX
    """
    logger.info("Event reçu: %s", json.dumps(event)[:2000])

    if not OUTPUT_BUCKET:
        raise RuntimeError("Variable d'environnement OUTPUT_BUCKET manquante")

    records = event.get("Records", [])
    if not records:
        return {"ok": False, "message": "Aucun record dans l'event"}

    results = []

    for rec in records:
        try:
            s3_info = rec.get("s3", {})
            bucket = s3_info.get("bucket", {}).get("name")
            key = s3_info.get("object", {}).get("key")
            if not bucket or not key:
                raise ValueError("Event S3 invalide: bucket/key manquant")

            key = unquote_plus(key)
            logger.info("Traitement: s3://%s/%s", bucket, key)

            obj = s3.get_object(Bucket=bucket, Key=key)
            body = obj["Body"].read()

            resized_bytes, content_type = _resize_image(body)

            # Génère une clé de sortie simple: resized/<filename>
            filename = key.split("/")[-1]
            if FORCE_JPEG:
                # Force l'extension si besoin
                base = filename.rsplit(".", 1)[0]
                out_name = f"{base}.jpg"
            else:
                out_name = filename

            out_key = f"{OUTPUT_PREFIX.rstrip('/')}/{out_name}"

            s3.put_object(
                Bucket=OUTPUT_BUCKET,
                Key=out_key,
                Body=resized_bytes,
                ContentType=content_type,
            )

            logger.info("OK -> s3://%s/%s (%s bytes)", OUTPUT_BUCKET, out_key, len(resized_bytes))
            results.append({"ok": True, "input": f"s3://{bucket}/{key}", "output": f"s3://{OUTPUT_BUCKET}/{out_key}"})

        except Exception as e:
            logger.exception("Erreur pendant le traitement")
            results.append({"ok": False, "error": str(e)})

    return {"results": results}