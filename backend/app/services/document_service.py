import os
import re
import csv
import json
import shutil
import logging
import subprocess
from typing import Dict, Any, List
from pypdf import PdfReader
from PIL import Image
from backend.app.services.groq_service import groq_service
from backend.app.services.ml_service import ml_service

logger = logging.getLogger("krishi_mitra.document")

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".csv", ".json", ".png", ".jpg", ".jpeg"}


class DocumentOCRService:
    """
    Real Document Extraction, Validation, Soil Parameter Parsing, and ML Crop Recommendation.
    Never fabricates fake Soil Health Card results on arbitrary images.
    """

    def validate_extension(self, filename: str) -> str:
        _, ext = os.path.splitext((filename or "").lower())
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format '{ext or 'unknown'}'. "
                f"Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
            )
        return ext

    def extract_document(
        self,
        file_path: str,
        document_category: str = "Soil Health Card",
    ) -> Dict[str, Any]:
        ext = self.validate_extension(file_path)
        extracted_text = ""
        ocr_status = "SUCCESS"

        if ext == ".pdf":
            try:
                reader = PdfReader(file_path)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        extracted_text += text + "\n"
            except Exception as e:
                logger.error("Error reading PDF %s: %s", file_path, str(e))
                raise ValueError(f"Corrupted or unreadable PDF file: {str(e)}")
            if not extracted_text.strip():
                ocr_status = "NO_EXTRACTABLE_TEXT"

        elif ext == ".txt":
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                extracted_text = f.read()
            if not extracted_text.strip():
                raise ValueError("Uploaded text file is empty.")

        elif ext == ".csv":
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                reader = csv.DictReader(f)
                rows = ["; ".join(f"{k}: {v}" for k, v in r.items() if v) for r in reader]
            if not rows:
                raise ValueError("Uploaded CSV file contains no valid data rows.")
            extracted_text = "\n".join(rows[:50])

        elif ext == ".json":
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    payload = json.load(f)
                extracted_text = json.dumps(payload, indent=2, ensure_ascii=False)
            except Exception as e:
                raise ValueError(f"Invalid JSON file: {str(e)}")

        elif ext in {".png", ".jpg", ".jpeg"}:
            # Verify genuine image integrity first
            try:
                with Image.open(file_path) as img:
                    img.verify()
                with Image.open(file_path) as img2:
                    width, height = img2.size
                    fmt = img2.format
            except Exception as e:
                raise ValueError(f"Invalid or corrupted image file: {str(e)}")

            # Attempt real OCR via system tesseract if available (never fabricate fake text!)
            tesseract_bin = shutil.which("tesseract")
            if tesseract_bin:
                try:
                    proc = subprocess.run(
                        [tesseract_bin, file_path, "stdout", "--psm", "6"],
                        capture_output=True,
                        text=True,
                        timeout=20,
                    )
                    if proc.returncode == 0 and proc.stdout.strip():
                        extracted_text = proc.stdout.strip()
                    else:
                        ocr_status = "IMAGE_OCR_EMPTY"
                        extracted_text = (
                            f"Validated {fmt} image ({width}x{height}px), but OCR extracted no readable text."
                        )
                except Exception as ocr_err:
                    logger.warning("Tesseract execution failed: %s", str(ocr_err))
                    ocr_status = "OCR_FAILED"
                    extracted_text = f"Validated {fmt} image ({width}x{height}px); OCR execution failed."
            else:
                ocr_status = "OCR_ENGINE_UNAVAILABLE"
                extracted_text = (
                    f"Validated {fmt} image ({width}x{height}px). "
                    "Local Tesseract OCR binary is not installed on this system, so text cannot be read from raster images. "
                    "Please upload a text-based PDF, TXT, CSV, or JSON Soil Health Card for automated nutrient parsing and ML crop prediction."
                )

        structured_data = self._parse_soil_card_fields(extracted_text)

        # If real soil nutrient values were extracted, run the trained ML Crop Recommender
        if any(k in structured_data for k in ("nitrogen_kg_ha", "phosphorus_kg_ha", "potassium_kg_ha", "soil_ph")):
            try:
                ml_pred = ml_service.predict_crop(
                    nitrogen=float(structured_data.get("nitrogen_kg_ha", 60.0)),
                    phosphorus=float(structured_data.get("phosphorus_kg_ha", 40.0)),
                    potassium=float(structured_data.get("potassium_kg_ha", 40.0)),
                    temperature=26.5,
                    humidity=68.0,
                    ph=float(structured_data.get("soil_ph", 6.8)),
                    rainfall=110.0,
                    top_k=3,
                    language="en",
                )
                structured_data["ml_recommended_crop"] = ml_pred["recommended_crop"]
                structured_data["ml_confidence_pct"] = ml_pred["confidence_pct"]
                structured_data["ml_top_3_crops"] = ", ".join(
                    f"{c['crop']} ({c['confidence_pct']}%)" for c in ml_pred["top_candidates"]
                )
            except Exception as ml_err:
                logger.warning("ML prediction from extracted soil card failed: %s", str(ml_err))

        return {
            "extracted_text": extracted_text.strip(),
            "structured_data": structured_data,
            "ocr_status": ocr_status,
        }

    def _parse_soil_card_fields(self, text: str) -> Dict[str, Any]:
        """Regex-based deterministic field extractor for Soil Health Cards."""
        data: Dict[str, Any] = {}
        if not text:
            return data

        ph_match = re.search(r"\bpH\b[^\d\n]{0,30}(\d+\.?\d*)", text, re.IGNORECASE)
        if ph_match:
            val = float(ph_match.group(1))
            if 0.0 <= val <= 14.0:
                data["soil_ph"] = val

        ec_match = re.search(r"(?:Electrical Conductivity|EC)[^\d\n]{0,30}(\d+\.?\d*)", text, re.IGNORECASE)
        if ec_match:
            data["electrical_conductivity"] = float(ec_match.group(1))

        oc_match = re.search(r"Organic Carbon[^\d\n]{0,30}(\d+\.?\d*)", text, re.IGNORECASE)
        if oc_match:
            data["organic_carbon_pct"] = float(oc_match.group(1))

        n_match = re.search(r"(?:Available\s+)?Nitrogen(?:\s*\(N\))?[^\d\n]{0,30}(\d+\.?\d*)", text, re.IGNORECASE)
        if n_match:
            n_val = float(n_match.group(1))
            data["nitrogen_kg_ha"] = n_val
            data["nitrogen_status"] = "Low" if n_val < 280 else ("Medium" if n_val <= 560 else "High")

        p_match = re.search(r"(?:Available\s+)?Phosphorus(?:\s*\([^)]+\))?[^\d\n]{0,30}(\d+\.?\d*)", text, re.IGNORECASE)
        if p_match:
            data["phosphorus_kg_ha"] = float(p_match.group(1))

        k_match = re.search(r"(?:Available\s+)?Potassium(?:\s*\([^)]+\))?[^\d\n]{0,30}(\d+\.?\d*)", text, re.IGNORECASE)
        if k_match:
            data["potassium_kg_ha"] = float(k_match.group(1))

        return data

    def generate_plain_explanation(
        self,
        extracted_text: str,
        structured_data: Dict[str, Any],
        ocr_status: str = "SUCCESS",
        language: str = "kn",
        allow_external_llm: bool = False,
    ) -> str:
        if ocr_status == "OCR_ENGINE_UNAVAILABLE":
            return (
                "ಚಿತ್ರವನ್ನು (Image) ಪರಿಶೀಲಿಸಲಾಗಿದೆ, ಆದರೆ ಈ ಗಣಕಯಂತ್ರದಲ್ಲಿ Tesseract OCR ಎಂಜಿನ್ ಲಭ್ಯವಿಲ್ಲ. "
                "ದಯವಿಟ್ಟು ಪಠ್ಯ-ಆಧಾರಿತ PDF, TXT, CSV ಅಥವಾ JSON ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
                if language == "kn"
                else extracted_text
            )

        if not structured_data and ocr_status != "SUCCESS":
            return extracted_text

        if not allow_external_llm or not groq_service.is_configured():
            if not structured_data:
                return f"Document parsed successfully.\n\nExcerpt:\n{extracted_text[:500]}"

            lines: List[str] = []
            if language == "kn":
                lines.append("ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ ವಿಶ್ಲೇಷಣೆ:")
                if "soil_ph" in structured_data:
                    lines.append(f"• ಮಣ್ಣಿನ pH: {structured_data['soil_ph']}")
                if "nitrogen_kg_ha" in structured_data:
                    lines.append(f"• ಸಾರಜನಕ (Nitrogen): {structured_data['nitrogen_kg_ha']} kg/ha ({structured_data.get('nitrogen_status', '')})")
                if "phosphorus_kg_ha" in structured_data:
                    lines.append(f"• ರಂಜಕ (Phosphorus): {structured_data['phosphorus_kg_ha']} kg/ha")
                if "potassium_kg_ha" in structured_data:
                    lines.append(f"• ಪೊಟ್ಯಾಷ್ (Potassium): {structured_data['potassium_kg_ha']} kg/ha")
                if "ml_top_3_crops" in structured_data:
                    lines.append(f"• AI/ML ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆಗಳು: {structured_data['ml_top_3_crops']}")
            else:
                lines.append("Soil & Document Analysis Summary:")
                if "soil_ph" in structured_data:
                    lines.append(f"- Soil pH: {structured_data['soil_ph']}")
                if "nitrogen_kg_ha" in structured_data:
                    lines.append(f"- Nitrogen (N): {structured_data['nitrogen_kg_ha']} kg/ha ({structured_data.get('nitrogen_status', '')})")
                if "phosphorus_kg_ha" in structured_data:
                    lines.append(f"- Phosphorus (P): {structured_data['phosphorus_kg_ha']} kg/ha")
                if "potassium_kg_ha" in structured_data:
                    lines.append(f"- Potassium (K): {structured_data['potassium_kg_ha']} kg/ha")
                if "ml_top_3_crops" in structured_data:
                    lines.append(f"- Trained ML Crop Recommendations: {structured_data['ml_top_3_crops']}")
            return "\n".join(lines)

        system_prompt = (
            "You are an agricultural soil scientist explaining an official Soil Health Card or agricultural document "
            f"to a farmer in clear, supportive, everyday {language}. Explain only the extracted values and give practical field steps."
        )
        messages = [
            {
                "role": "user",
                "content": f"Document Text:\n{extracted_text[:3000]}\n\nExtracted Parameters:\n{structured_data}\n\nPlease summarize clearly.",
            }
        ]
        result = groq_service.generate_chat_completion(messages=messages, system_instruction=system_prompt)
        if result["success"]:
            return result["content"]
        return f"Extracted parameters: {structured_data}"


document_service = DocumentOCRService()
