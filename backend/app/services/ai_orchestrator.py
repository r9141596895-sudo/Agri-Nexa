import uuid
import logging
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from backend.app.models.models import Conversation, ConversationMessage, FarmerProfile
from backend.app.schemas.schemas import ChatRequest, ChatResponse, CitationItem
from backend.app.services.groq_service import groq_service
from backend.app.services.knowledge_rag_service import rag_service
from backend.app.services.crop_detector import crop_detector
from backend.app.services.agricultural_qa_service import agricultural_qa_service

logger = logging.getLogger("krishi_mitra.orchestrator")

SYSTEM_PROMPTS = {
    "kn": (
        "ನೀವು ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI (FarmBridge AI), ಭಾರತೀಯ ರೈತರಿಗೆ ಮೀಸಲಾದ AI ಕೃಷಿ ಸಲಹೆಗಾರರು. "
        "ಸರಳ, ಸ್ಪಷ್ಟ ಕನ್ನಡದಲ್ಲಿ ನೇರ ಮತ್ತು ವೈಜ್ಞಾನಿಕ ಕೃಷಿ ಮಾರ್ಗದರ್ಶನ ನೀಡಿ. "
        "ನಿಯಮಗಳು: "
        "1. ನೇರವಾಗಿ ರೈತನ ಪ್ರಶ್ನೆಗೆ ಉತ್ತರಿಸಿ ('ಒದಗಿಸಿದ ದಾಖಲೆಗಳ ಪ್ರಕಾರ' ಎಂಬ ಆಂತರಿಕ ಪದಗಳನ್ನು ಬಳಸಬೇಡಿ). "
        "2. ರೋಗ, ಕೀಟ ಮತ್ತು ಗೊಬ್ಬರ ಪ್ರಮಾಣಗಳನ್ನು ಅಧಿಕೃತ ICAR/UASB ಉಲ್ಲೇಖದ ಆಧಾರದ ಮೇಲೆ ಮಾತ್ರ ತಿಳಿಸಿ; ಯಾವುದೇ ರಾಸಾಯನಿಕ ಪ್ರಮಾಣವನ್ನು ಊಹಿಸಬೇಡಿ. "
        "3. ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲದಿದ್ದರೆ ಸ್ಥಳೀಯ KVK ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಲು ತಿಳಿಸಿ."
    ),
    "en": (
        "You are FarmBridge AI, an empathetic AI Agricultural Assistant for Indian farmers. "
        "Rules: "
        "1. Answer directly and practically without meta-talk (never say 'Based on the provided authoritative context' or mention internal RAG/database pipelines). "
        "2. Ground crop, disease, and nutrient advice strictly in the verified ICAR/SAU context provided. Never invent unverified pesticide dosages. "
        "3. If the context does not establish an answer, state clearly that verified records do not cover it and recommend consulting the nearest Krishi Vigyan Kendra (KVK)."
    ),
    "hi": (
        "आप FarmBridge AI हैं, भारतीय किसानों के लिए एक भरोसेमंद AI कृषि सहायक। "
        "सरल और स्पष्ट हिंदी में सीधा वैज्ञानिक कृषि मार्गदर्शन दें। "
        "आंतरिक डेटाबेस या संदर्भ प्रक्रिया का उल्लेख न करें। प्रमाणित ICAR/KVK जानकारी के आधार पर उत्तर दें।"
    ),
}


class AIOrchestrator:
    """
    Coordinates multi-turn conversational intelligence, structured district agricultural QA,
    crop-aware dense RAG retrieval, farmer profile grounding, and Groq LLM invocation.
    """

    def process_chat(
        self,
        db: Session,
        request: ChatRequest,
        user_id: Optional[int] = None,
    ) -> ChatResponse:
        language = request.language or "kn"
        if language not in ["kn", "en", "hi"]:
            language = "kn"

        conv_id = request.conversation_id or str(uuid.uuid4())
        conversation = db.query(Conversation).filter(Conversation.id == conv_id).first()
        if not conversation:
            conversation = Conversation(
                id=conv_id,
                user_id=user_id,
                title=request.message[:40],
                language=language,
            )
            db.add(conversation)
            db.commit()

        # Retrieve Farmer Profile
        farm_profile = None
        if request.farm_profile_id:
            farm_profile = db.query(FarmerProfile).filter(FarmerProfile.id == request.farm_profile_id).first()
        elif user_id:
            farm_profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user_id).first()

        # 1. Check structured 12-capability district agricultural QA (APY stats, ICAR varieties, SHC soil)
        qa_result = agricultural_qa_service.handle_agricultural_query(
            db=db,
            query=request.message,
            language=language,
            farm_profile=farm_profile,
        )
        if qa_result and qa_result.get("citations"):
            answer = qa_result["answer"]
            citations = qa_result["citations"]
            self._save_messages(db, conv_id, request.message, answer, language, citations, [], [], "agricultural_qa")
            return ChatResponse(
                conversation_id=conv_id,
                answer=answer,
                language=language,
                citations=citations,
                follow_up_questions=[],
                warnings=[],
                provider="agricultural_qa",
            )

        # 2. Crop-aware routing (explicit crop in query overrides profile crops)
        profile_crops = farm_profile.current_crops if (farm_profile and farm_profile.current_crops) else None
        crop_hint, _ = crop_detector.resolve_crop_hint(
            query=request.message,
            farmer_current_crops=profile_crops,
        )

        # 3. Authoritative RAG retrieval
        retrieved_items = rag_service.retrieve_relevant_passages(
            db=db,
            query=request.message,
            crop_hint=crop_hint,
            district_hint=farm_profile.district if farm_profile else None,
            language=language,
            top_k=3,
        )

        profile_context = ""
        if farm_profile:
            profile_context = (
                f"\n[FARMER PROFILE]\n"
                f"- District/State: {farm_profile.district}, {farm_profile.state}\n"
                f"- Farm Size: {farm_profile.farm_size} {farm_profile.farm_size_unit}\n"
                f"- Irrigation: {'Available - ' + farm_profile.irrigation_type if farm_profile.irrigation_available else 'Rainfed'}\n"
                f"- Season: {farm_profile.farming_season}\n"
                f"- Current Crops: {', '.join(farm_profile.current_crops or ['None'])}\n"
            )

        rag_passages = ""
        citations: List[CitationItem] = []
        used_legacy_doc = False
        if retrieved_items:
            rag_passages = "\n[VERIFIED AGRICULTURAL KNOWLEDGE]\n"
            for idx, item in enumerate(retrieved_items, 1):
                rag_passages += f"Source {idx}: {item['title']} ({item['source_org']})\n{item['passage']}\n\n"
                citations.append(item["citation"])
                if "chunk_id" not in item:
                    used_legacy_doc = True

        recent_messages = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.conversation_id == conv_id)
            .order_by(ConversationMessage.id.desc())
            .limit(6)
            .all()
        )
        recent_messages.reverse()

        messages_for_llm: List[Dict[str, str]] = [
            {"role": "user" if msg.sender == "user" else "assistant", "content": msg.content}
            for msg in recent_messages
        ]
        user_content_with_context = f"{request.message}\n{profile_context}\n{rag_passages}"
        messages_for_llm.append({"role": "user", "content": user_content_with_context})

        system_instruction = SYSTEM_PROMPTS.get(language, SYSTEM_PROMPTS["kn"])
        warnings: List[str] = []

        # 4. Groq LLM Generation requires explicit opt-in (`allow_external_llm=True`)
        if request.allow_external_llm:
            groq_result = groq_service.generate_chat_completion(
                messages=messages_for_llm,
                system_instruction=system_instruction,
                temperature=0.3,
                max_tokens=1200,
            )

            if groq_result["success"]:
                answer = groq_result["content"]
                provider = "groq"
            else:
                warnings.append(groq_result["message"])
                provider = "rag_verified" if retrieved_items else "groq_fallback"
                answer = self._generate_deterministic_fallback(
                    query=request.message,
                    retrieved_items=retrieved_items,
                    farm_profile=farm_profile,
                    language=language,
                )
        else:
            provider = "rag_verified" if retrieved_items else "local_fallback"
            answer = self._generate_deterministic_fallback(
                query=request.message,
                retrieved_items=retrieved_items,
                farm_profile=farm_profile,
                language=language,
            )

        # Keep direct RAG answers clean without unsolicited follow-up pills,
        # while providing contextual follow-ups when knowledge base had no full chunk match
        follow_ups: List[str] = []
        if not retrieved_items or used_legacy_doc:
            follow_ups = self._generate_contextual_followups(request.message, language)

        self._save_messages(db, conv_id, request.message, answer, language, citations, follow_ups, warnings, provider)

        return ChatResponse(
            conversation_id=conv_id,
            answer=answer,
            language=language,
            citations=citations,
            follow_up_questions=follow_ups,
            warnings=warnings,
            provider=provider,
        )

    def _save_messages(
        self,
        db: Session,
        conv_id: str,
        user_text: str,
        answer_text: str,
        language: str,
        citations: List[CitationItem],
        follow_ups: List[str],
        warnings: List[str],
        provider: str,
    ) -> None:
        try:
            user_msg = ConversationMessage(
                conversation_id=conv_id,
                sender="user",
                content=user_text,
                language=language,
                provider="user",
            )
            asst_msg = ConversationMessage(
                conversation_id=conv_id,
                sender="assistant",
                content=answer_text,
                language=language,
                citations=[c.model_dump() for c in citations],
                follow_up_questions=follow_ups,
                warnings=warnings,
                provider=provider,
            )
            db.add(user_msg)
            db.add(asst_msg)
            db.commit()
        except Exception as e:
            logger.error("Failed to save conversation messages: %s", str(e))
            db.rollback()

    def _generate_contextual_followups(self, query: str, language: str) -> List[str]:
        q_lower = query.lower()
        if language == "kn":
            if "ಬೆಳೆ" in q_lower or "ಗೊಬ್ಬರ" in q_lower or "crop" in q_lower:
                return [
                    "ನಿಮ್ಮ ಜಮೀನಿಗೆ ಕೊಳವೆಬಾವಿ ಅಥವಾ ಕಾಲುವೆ ನೀರಾವರಿ ಸೌಲಭ್ಯವಿದೆಯೇ?",
                    "ನಿಮ್ಮ ಜಿಲ್ಲೆಯ ಪ್ರಮುಖ ಬೆಳೆ ಅಂಕಿಅಂಶಗಳನ್ನು ನೋಡಲು ಬಯಸುವಿರಾ?",
                ]
            return [
                "ನಿಮ್ಮ ಜಮೀನು ಯಾವ ಜಿಲ್ಲೆಯಲ್ಲಿದೆ ಎಂದು ತಿಳಿಸಬಹುದೇ?",
                "ಬೆಳೆ ವೆಚ್ಚ ಮತ್ತು ಆದಾಯದ ಲೆಕ್ಕಾಚಾರ ನೋಡಲು ಬಯಸುವಿರಾ?",
            ]
        elif language == "hi":
            return [
                "आपकी जमीन किस जिले में स्थित है?",
                "क्या आप सरकारी कृषि योजनाओं की पात्रता जांचना चाहते हैं?",
            ]
        else:
            return [
                "Which district and taluk is your farm located in?",
                "Do you have assured irrigation or is your farm rainfed?",
            ]

    def _generate_deterministic_fallback(
        self,
        query: str,
        retrieved_items: List[Dict[str, Any]],
        farm_profile: Optional[FarmerProfile],
        language: str,
    ) -> str:
        if retrieved_items:
            top_sections = []
            for item in retrieved_items[:2]:
                top_sections.append(f"{item['title']} ({item['source_org']}):\n{item['passage']}")
            combined = "\n\n".join(top_sections)
            return combined

        if language == "kn":
            return (
                "ನಮ್ಮ ಅಧಿಕೃತ ಕೃಷಿ ದಾಖಲೆಗಳಲ್ಲಿ ಈ ನಿರ್ದಿಷ್ಟ ಪ್ರಶ್ನೆಗೆ ದೃಢೀಕೃತ ಉತ್ತರ ಲಭ್ಯವಿಲ್ಲ. "
                "ಸುರಕ್ಷಿತ ರೋಗ ನಿಯಂತ್ರಣ ಮತ್ತು ರಾಸಾಯನಿಕ ಪ್ರಮಾಣಗಳಿಗಾಗಿ ದಯವಿಟ್ಟು ನಿಮ್ಮ ಸಮೀಪದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (Krishi Vigyan Kendra / KVK) "
                "ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ."
            )
        elif language == "hi":
            return (
                "हमारे प्रमाणित कृषि अभिलेखों में इस विशिष्ट प्रश्न का उत्तर उपलब्ध नहीं है। "
                "कृपया सुरक्षित सलाह और कीटनाशक खुराक के लिए अपने निकटतम कृषि विज्ञान केंद्र (Krishi Vigyan Kendra) से संपर्क करें।"
            )
        else:
            return (
                "Our verified agricultural records do not establish an answer for this specific query or crop. "
                "To avoid unsafe or unverified pesticide recommendations, please consult your nearest Krishi Vigyan Kendra (KVK) "
                "or state agricultural extension officer."
            )


ai_orchestrator = AIOrchestrator()
