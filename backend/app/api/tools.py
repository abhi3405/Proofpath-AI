"""Merge & Compress tools. FREE (part of ProofPath Studio): no credit checks anywhere in this file."""
import io
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import Response
from ..core.config import settings
from ..documents.compress import compress_pdf, compress_docx, merge_docx
from ..models import User
from .deps import current_user
from .studio import read_pdf, MIME

router = APIRouter()
DOCX = MIME["docx"]

def read_docx(f: UploadFile) -> bytes:
    data = f.file.read(settings.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024: raise HTTPException(413, f"{f.filename}: larger than {settings.MAX_UPLOAD_MB} MB")
    if data[:2] != b"PK" or not (f.filename or "").lower().endswith(".docx"): raise HTTPException(415, f"{f.filename}: not a valid .docx file")
    return data

@router.post("/pdf/compress")
def pdf_compress(file: UploadFile = File(...), level: str = Form("medium"), u: User = Depends(current_user)):
    read_pdf(file); file.file.seek(0)                      # validates (type, size, not encrypted, page cap)
    data = file.file.read()
    try: out = compress_pdf(data, level)
    except Exception: raise HTTPException(422, "This PDF could not be compressed. It may be damaged.")
    return Response(out, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="compressed.pdf"'})

@router.post("/docs/merge")
def docs_merge(files: list[UploadFile] = File(...), u: User = Depends(current_user)):
    if not 2 <= len(files) <= 20: raise HTTPException(422, "Choose between 2 and 20 DOCX files")
    blobs = [read_docx(f) for f in files]
    try: out, note = merge_docx(blobs)
    except Exception: raise HTTPException(422, "These documents could not be merged. One may be damaged.")
    return Response(out, media_type=DOCX, headers={"Content-Disposition": 'attachment; filename="merged.docx"'})

@router.post("/docs/compress")
def docs_compress(file: UploadFile = File(...), level: str = Form("medium"), u: User = Depends(current_user)):
    data = read_docx(file)
    try: out = compress_docx(data, level)
    except Exception: raise HTTPException(422, "This document could not be compressed.")
    return Response(out, media_type=DOCX, headers={"Content-Disposition": 'attachment; filename="compressed.docx"'})
