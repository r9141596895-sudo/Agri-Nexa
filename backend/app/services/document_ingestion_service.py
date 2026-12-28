import os
import re
import csv
import json
import hashlib
import shutil
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.models import KnowledgeDocumentSource, KnowledgeChunk
from backend.app.services.embedding_service import embedding_service

logger = logging.getLogger("krishi_mitra.ingestion")


def compute_sha256(filepath: str) -> str:
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    cleaned = re.sub(r"[ \t]+", " ", raw)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


class DocumentIngestionService:
    """
    Agricultural Document Ingestion & Chunking Pipeline.
    Supports PDF, TXT, CSV, and JSON files with SHA-256 deduplication,
    semantic chunking, page number preservation, and multilingual vector embedding.
    """

    def __init__(self):
        self.storage_dir = os.path.abspath(settings.KNOWLEDGE_STORAGE_PATH)
        if not os.path.isdir(self.storage_dir):
            try:
                os.makedirs(self.storage_dir, exist_ok=True)
            except OSError:
                self.storage_dir = "/tmp/knowledge_storage"
                os.makedirs(self.storage_dir, exist_ok=True)

    def _extract_text_from_pdf(self, filepath: str) -> List[Dict[str, Any]]:
        pages_content = []
        try:
            import pypdf
            reader = pypdf.PdfReader(filepath)
            for idx, page in enumerate(reader.pages, start=1):
                raw_text = page.extract_text() or ""
                cleaned = clean_text(raw_text)
                if cleaned:
                    lines = [ln.strip() for ln in cleaned.split("\n") if ln.strip()]
                    first_line = lines[0] if lines else f"Page {idx}"
                    heading = first_line[:120] if len(first_line) < 120 else f"Section (Page {idx})"
                    pages_content.append({
                        "page": idx,
                        "heading": heading,
                        "text": cleaned,
                    })
        except Exception as e:
            logger.error("Error extracting text from PDF %s: %s", filepath, str(e))
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")

        if not pages_content:
            raise ValueError("PDF contained no extractable text. Please ensure it is not an empty or DRM-locked file.")
        return pages_content

    def _extract_text_from_txt(self, filepath: str) -> List[Dict[str, Any]]:
        encodings = ["utf-8", "utf-8-sig", "latin-1"]
        content = ""
        for enc in encodings:
            try:
                with open(filepath, "r", encoding=enc) as f:
                    content = f.read()
                break
            except UnicodeDecodeError:
                continue

        cleaned = clean_text(content)
        if not cleaned:
            raise ValueError("TXT file is empty.")

        sections = []
        raw_sections = re.split(r"\n(?=#{1,4}\s|[A-Z0-9\.\-]{3,}\n)", cleaned)
        for idx, sec in enumerate(raw_sections, start=1):
            sec_clean = sec.strip()
            if not sec_clean:
                continue
            first_line = sec_clean.split("\n")[0].replace("#", "").strip()
            heading = first_line[:120] if first_line else f"Section {idx}"
            sections.append({
                "page": 1,
                "heading": heading,
                "text": sec_clean,
            })
        return sections or [{"page": 1, "heading": "Document Content", "text": cleaned}]

    def _extract_text_from_csv(self, filepath: str) -> List[Dict[str, Any]]:
        rows_text = []
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                reader = csv.DictReader(f)
                for idx, row in enumerate(reader, start=1):
                    items = [f"{k}: {v}" for k, v in row.items() if v and str(v).strip()]
                    if items:
                        sentence = f"Record {idx}: " + "; ".join(items)
                        rows_text.append({
                            "page": 1,
                            "heading": f"Data Record {idx}",
                            "text": sentence,
                        })
        except Exception as e:
            raise ValueError(f"Invalid CSV structure: {str(e)}")

        if not rows_text:
            raise ValueError("CSV contains no valid data rows.")
        return rows_text

    def _extract_text_from_json(self, filepath: str) -> List[Dict[str, Any]]:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            raise ValueError(f"Invalid JSON file: {str(e)}")

        chunks = []
        if isinstance(data, list):
            for idx, item in enumerate(data, start=1):
                if isinstance(item, dict):
                    # Structured ICAR disease record formatting
                    if "disease_name" in item and "crop" in item:
                        crop_name = item.get("crop", "")
                        heading = f"{crop_name} - {item.get('disease_name', '')}"
                        desc_parts = [
                            f"Crop: {crop_name} ({item.get('crop_kn', '')} / {item.get('crop_hi', '')})",
                            f"Disease: {item.get('disease_name')} ({item.get('disease_name_kn', '')} / {item.get('disease_name_hi', '')})",
                            f"Causal Organism: {item.get('causal_organism', '')}",
                            f"Symptoms: {item.get('symptoms', '')}",
                        ]
                        if item.get("symptoms_kn"):
                            desc_parts.append(f"ಲಕ್ಷಣಗಳು: {item.get('symptoms_kn')}")
                        if item.get("prevention"):
                            desc_parts.append(f"Prevention: {item.get('prevention')}")
                        if item.get("cultural_and_biological_control"):
                            desc_parts.append(f"IPM & Bio-control: {item.get('cultural_and_biological_control')}")
                        if item.get("chemical_management"):
                            desc_parts.append(f"Recommended Management: {item.get('chemical_management')}")
                        desc = "\n".join(desc_parts)
                        chunks.append({
                            "page": 1,
                            "heading": heading,
                            "text": desc,
                            "crop": crop_name,
                            "source_institution": item.get("source_institution"),
                            "source_url": item.get("source_url"),
                            "last_verified_date": item.get("last_verified_date"),
                        })
                    else:
                        desc = "; ".join(f"{k}: {v}" for k, v in item.items() if v)
                        chunks.append({"page": 1, "heading": f"Item {idx}", "text": desc})
                else:
                    chunks.append({"page": 1, "heading": f"Item {idx}", "text": str(item)})
        elif isinstance(data, dict):
            for key, val in data.items():
                chunks.append({
                    "page": 1,
                    "heading": str(key),
                    "text": f"{key}: {val}" if not isinstance(val, (dict, list)) else f"{key}: {json.dumps(val, ensure_ascii=False)}",
                })
        else:
            chunks.append({"page": 1, "heading": "JSON Data", "text": str(data)})

        if not chunks:
            raise ValueError("JSON file contains no valid records.")
        return chunks

    def chunk_extracted_sections(
        self,
        sections: List[Dict[str, Any]],
        chunk_size: int = 900,
        chunk_overlap: int = 100,
    ) -> List[Dict[str, Any]]:
        chunks = []
        chunk_index = 0

        for sec in sections:
            text = sec["text"]
            page = sec.get("page", 1)
            heading = sec.get("heading", "")
            sec_crop = sec.get("crop")
            sec_org = sec.get("source_institution")
            sec_url = sec.get("source_url")
            sec_verified = sec.get("last_verified_date")

            if len(text) <= chunk_size:
                chunks.append({
                    "chunk_index": chunk_index,
                    "page_number": page,
                    "heading": heading,
                    "content": text,
                    "crop": sec_crop,
                    "source_institution": sec_org,
                    "source_url": sec_url,
                    "last_verified_date": sec_verified,
                })
                chunk_index += 1
                continue

            sentences = re.split(r"(?<=[.!?\n])\s+", text)
            current_chunk = ""

            for sentence in sentences:
                if len(current_chunk) + len(sentence) <= chunk_size:
                    current_chunk += (" " if current_chunk else "") + sentence
                else:
                    if current_chunk.strip():
                        chunks.append({
                            "chunk_index": chunk_index,
                            "page_number": page,
                            "heading": heading,
                            "content": current_chunk.strip(),
                            "crop": sec_crop,
                            "source_institution": sec_org,
                            "source_url": sec_url,
                            "last_verified_date": sec_verified,
                        })
                        chunk_index += 1
                        overlap_tail = current_chunk[-chunk_overlap:] if len(current_chunk) > chunk_overlap else ""
                        current_chunk = overlap_tail + (" " if overlap_tail else "") + sentence
                    else:
                        chunks.append({
                            "chunk_index": chunk_index,
                            "page_number": page,
                            "heading": heading,
                            "content": sentence[:chunk_size].strip(),
                            "crop": sec_crop,
                            "source_institution": sec_org,
                            "source_url": sec_url,
                            "last_verified_date": sec_verified,
                        })
                        chunk_index += 1
                        current_chunk = sentence[chunk_size - chunk_overlap:]

            if current_chunk.strip():
                chunks.append({
                    "chunk_index": chunk_index,
                    "page_number": page,
                    "heading": heading,
                    "content": current_chunk.strip(),
                    "crop": sec_crop,
                    "source_institution": sec_org,
                    "source_url": sec_url,
                    "last_verified_date": sec_verified,
                })
                chunk_index += 1

        return chunks

    def ingest_file(
        self,
        db: Session,
        source_path: str,
        title: Optional[str] = None,
        publishing_org: str = "ICAR / State Agricultural Universities",
        source_url: Optional[str] = None,
        publication_date: Optional[str] = None,
        last_verified_date: Optional[str] = None,
        region: str = "Karnataka",
        crop: Optional[str] = None,
        topic: str = "Package of Practices",
        language: str = "kn",
        license_info: str = "Government Public Domain / CC-BY",
        force_reindex: bool = False,
    ) -> Dict[str, Any]:
        if not os.path.exists(source_path):
            raise FileNotFoundError(f"Source file not found: {source_path}")

        filename = os.path.basename(source_path)
        safe_filename = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", filename)
        ext = safe_filename.split(".")[-1].lower() if "." in safe_filename else ""

        if ext not in ["pdf", "txt", "csv", "json"]:
            raise ValueError(f"Unsupported file format '{ext}'. Supported formats: PDF, TXT, CSV, JSON.")

        file_hash = compute_sha256(source_path)

        existing_doc = db.query(KnowledgeDocumentSource).filter(KnowledgeDocumentSource.file_hash == file_hash).first()
        if existing_doc and not force_reindex:
            return {
                "success": True,
                "document_id": existing_doc.id,
                "title": existing_doc.title,
                "total_chunks": existing_doc.total_chunks,
                "file_hash": file_hash,
                "message": f"Document '{existing_doc.title}' is already indexed in the knowledge base.",
                "duplicate": True,
            }

        destination_path = os.path.join(self.storage_dir, f"{file_hash[:12]}_{safe_filename}")
        if os.path.abspath(source_path) != os.path.abspath(destination_path):
            try:
                os.makedirs(self.storage_dir, exist_ok=True)
                shutil.copy2(source_path, destination_path)
            except OSError:
                tmp_storage = "/tmp/knowledge_storage"
                os.makedirs(tmp_storage, exist_ok=True)
                destination_path = os.path.join(tmp_storage, f"{file_hash[:12]}_{safe_filename}")
                if os.path.abspath(source_path) != os.path.abspath(destination_path):
                    shutil.copy2(source_path, destination_path)

        doc_title = title or safe_filename.replace(f".{ext}", "").replace("_", " ").title()
        # Preserve None when verification date is omitted (never misrepresent ingestion date as verification date)
        verified_date = last_verified_date
        verification_status = "VERIFIED" if verified_date else "NEEDS_REVIEW"

        if existing_doc and force_reindex:
            doc_record = existing_doc
            doc_record.last_verified_date = verified_date
            doc_record.verification_status = verification_status
            db.query(KnowledgeChunk).filter(KnowledgeChunk.source_id == doc_record.id).delete()
            db.commit()
        else:
            doc_record = KnowledgeDocumentSource(
                file_hash=file_hash,
                original_filename=filename,
                stored_filepath=destination_path,
                file_type=ext,
                title=doc_title,
                publishing_org=publishing_org,
                source_url=source_url,
                publication_date=publication_date,
                last_verified_date=verified_date,
                verification_status=verification_status,
                region=region,
                crop=crop,
                topic=topic,
                language=language,
                license_info=license_info,
                status="PROCESSING",
                total_chunks=0,
            )
            db.add(doc_record)
            db.commit()
            db.refresh(doc_record)

        try:
            if ext == "pdf":
                raw_sections = self._extract_text_from_pdf(destination_path)
            elif ext == "txt":
                raw_sections = self._extract_text_from_txt(destination_path)
            elif ext == "csv":
                raw_sections = self._extract_text_from_csv(destination_path)
            elif ext == "json":
                raw_sections = self._extract_text_from_json(destination_path)
            else:
                raise ValueError(f"Unknown extension {ext}")

            chunks = self.chunk_extracted_sections(raw_sections, chunk_size=900, chunk_overlap=100)
            if not chunks:
                raise ValueError("No valid text chunks could be produced from document.")

            chunk_texts = [c["content"] for c in chunks]
            embeddings = embedding_service.embed_batch(chunk_texts)

            chunk_records = []
            for item, emb in zip(chunks, embeddings):
                chunk_crop = item.get("crop") or crop
                chunk_org = item.get("source_institution") or publishing_org
                chunk_url = item.get("source_url") or source_url
                chunk_ver = item.get("last_verified_date") or verified_date
                meta = {
                    "document_title": doc_title,
                    "publishing_org": chunk_org,
                    "source_url": chunk_url,
                    "last_verified_date": chunk_ver,
                    "verification_status": "VERIFIED" if chunk_ver else verification_status,
                    "page_number": item.get("page_number", 1),
                    "crop": chunk_crop,
                    "topic": topic,
                    "region": region,
                    "language": language,
                }
                chunk_rec = KnowledgeChunk(
                    source_id=doc_record.id,
                    chunk_index=item["chunk_index"],
                    page_number=item.get("page_number", 1),
                    heading=item.get("heading"),
                    content=item["content"],
                    language=language,
                    embedding=emb,
                    metadata_json=meta,
                )
                chunk_records.append(chunk_rec)

            db.bulk_save_objects(chunk_records)
            doc_record.total_chunks = len(chunk_records)
            doc_record.status = "INDEXED"
            doc_record.error_message = None
            db.commit()

            return {
                "success": True,
                "document_id": doc_record.id,
                "title": doc_title,
                "total_chunks": len(chunk_records),
                "file_hash": file_hash,
                "message": f"Successfully ingested and indexed {len(chunk_records)} chunks.",
                "duplicate": False,
            }

        except Exception as err:
            logger.exception("Ingestion failed for %s: %s", filename, str(err))
            doc_record.status = "FAILED"
            doc_record.error_message = str(err)
            db.commit()
            return {
                "success": False,
                "document_id": doc_record.id,
                "title": doc_title,
                "total_chunks": 0,
                "file_hash": file_hash,
                "message": f"Ingestion failed: {str(err)}",
                "duplicate": False,
            }


document_ingestion_service = DocumentIngestionService()
