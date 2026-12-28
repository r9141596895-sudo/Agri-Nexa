import React, { useState, useEffect, useRef } from 'react';
import {
  Send,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  RefreshCw,
  ExternalLink,
  BookOpen,
  AlertTriangle,
  Sparkles,
  Bot,
  User as UserIcon,
  MessageSquare,
  Radio,
  Square,
  Headphones,
  Plus
} from 'lucide-react';
import { Language, ChatMessage } from '../types';
import { translations } from '../i18n/translations';
import { sendChatMessage } from '../services/api';
import { queueOfflineQuestion } from '../offline/indexedDB';

interface ChatViewProps {
  language: Language;
  isOnline: boolean;
  groqConfigured: boolean;
}

// Cleans markdown formatting for smooth speech synthesis
function cleanTextForSpeech(raw: string): string {
  return raw
    .replace(/[#*`_~]/g, '')
    .replace(/\[(.*?)\]\(.*?\)/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/\n+/g, ' ')
    .trim();
}

function renderFormattedContent(content: string, isAssistant: boolean) {
  if (!isAssistant) {
    return <div className="text-sm whitespace-pre-wrap leading-relaxed">{content}</div>;
  }

  const urlRegex = /(\[[^\]]+\]\(https?:\/\/[^\s)]+\)|https?:\/\/[^\s<>)"]+)/g;
  const parts = content.split(urlRegex);

  return (
    <div className="text-sm whitespace-pre-wrap leading-relaxed text-stone-200">
      {parts.map((part, i) => {
        if (!part) return null;
        const mdMatch = part.match(/^\[(.*?)\]\((https?:\/\/.*?)\)$/);
        if (mdMatch) {
          const [, label, url] = mdMatch;
          return (
            <a
              key={i}
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[#9ACD32] hover:text-[#A8D44C] font-semibold underline inline-flex items-center gap-0.5 break-all"
            >
              <span>{label}</span>
              <ExternalLink className="w-3 h-3 inline shrink-0" />
            </a>
          );
        }
        if (part.startsWith('http://') || part.startsWith('https://')) {
          return (
            <a
              key={i}
              href={part}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[#9ACD32] hover:text-[#A8D44C] font-semibold underline inline-flex items-center gap-0.5 break-all"
            >
              <span>{part}</span>
              <ExternalLink className="w-3 h-3 inline shrink-0" />
            </a>
          );
        }
        return <span key={i}>{part}</span>;
      })}
    </div>
  );
}

export const ChatView: React.FC<ChatViewProps> = ({
  language,
  isOnline,
  groqConfigured,
}) => {
  const t = translations[language];

  // Assistant Mode: 'text' or 'voice' (ChatGPT-like voice interface)
  const [assistantMode, setAssistantMode] = useState<'text' | 'voice'>('text');

  // Auto-speak responses immediately after user input
  const [autoSpeak, setAutoSpeak] = useState<boolean>(true);
  // Explicit privacy opt-in for external Groq Cloud LLM sharing (defaults to local RAG only)
  const [allowExternalLlm, setAllowExternalLlm] = useState<boolean>(false);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [conversationId, setConversationId] = useState<string | undefined>(undefined);

  // Speech playback state: id of currently speaking message or null
  const [speakingMsgId, setSpeakingMsgId] = useState<string | null>(null);

  // Latest voice interaction for Voice Assistant mode
  const [latestVoiceUserQuery, setLatestVoiceUserQuery] = useState<string>('');
  const [latestVoiceResponse, setLatestVoiceResponse] = useState<ChatMessage | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<any>(null);

  // Initialize welcome message
  useEffect(() => {
    if (messages.length === 0) {
      const welcomeText = {
        kn: "ನಮಸ್ಕಾರ! ನಾನು ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI, ನಿಮ್ಮ ಕೃಷಿ ಸಹಾಯಕ. ನೀವು ಪಠ್ಯ ಅಥವಾ ಧ್ವನಿ ಮೂಲಕ ಯಾವುದೇ ಕೃಷಿ ಪ್ರಶ್ನೆ ಕೇಳಿದಾಗ, ಅಧಿಕೃತ ಕೃಷಿ ದಾಖಲೆಗಳ ಆಧಾರದ ಮೇಲೆ ಉತ್ತರವನ್ನು ನೀಡುತ್ತೇನೆ.",
        en: "Namaskara! I am FarmBridge AI, your Co-Farmer AI Assistant. Ask an agricultural question via text or voice for guidance grounded in verified sources.",
        hi: "नमस्ते! मैं FarmBridge AI, आपका कृषि सहायक हूँ। आप टेक्स्ट या वॉयस में कृषि प्रश्न पूछें; मैं सत्यापित स्रोतों पर आधारित मार्गदर्शन दूँगा।",
      };

      const initMsg: ChatMessage = {
        id: 'welcome',
        sender: 'assistant',
        content: welcomeText[language],
        language,
        created_at: new Date().toISOString(),
        provider: 'groq',
        follow_up_questions: [
          language === 'kn' ? "ನನ್ನ ಜಮೀನಿಗೆ ಯಾವ ಬೆಳೆ ಸೂಕ್ತವಾಗಿದೆ?" : "Which crop is best for my farm?",
          language === 'kn' ? "ರಾಗಿ ಬೆಳೆಗೆ ಎಷ್ಟು ಗೊಬ್ಬರ ಹಾಕಬೇಕು?" : "Fertilizer schedule for Ragi",
          language === 'kn' ? "ತೊಗರಿ ಕಾಯಿಕೊರೆಯುವ ಹುಳು ಹತೋಟಿ ಹೇಗೆ?" : "Red gram pod borer management"
        ]
      };
      setMessages([initMsg]);
      setLatestVoiceResponse(initMsg);
    }
  }, [language]);

  // Scroll to bottom on new message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading, assistantMode]);

  // Initialize Web Speech Recognition
  useEffect(() => {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;

      const langMap = { kn: 'kn-IN', en: 'en-IN', hi: 'hi-IN' };
      recognition.lang = langMap[language];

      recognition.onresult = (event: any) => {
        const transcript = event.results[0][0].transcript;
        setIsListening(false);
        if (assistantMode === 'voice') {
          setLatestVoiceUserQuery(transcript);
          handleSend(transcript);
        } else {
          setInputValue(transcript);
        }
      };

      recognition.onerror = (event: any) => {
        console.warn('Speech recognition error:', event.error);
        setIsListening(false);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
    }
  }, [language, assistantMode]);

  const toggleListening = () => {
    if (!recognitionRef.current) {
      alert("Speech recognition is not supported in this browser. Please use Chrome or Edge.");
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      try {
        stopSpeaking();
        const langMap = { kn: 'kn-IN', en: 'en-IN', hi: 'hi-IN' };
        recognitionRef.current.lang = langMap[language];
        recognitionRef.current.start();
        setIsListening(true);
      } catch (err) {
        console.error("Speech recognition start failed:", err);
        setIsListening(false);
      }
    }
  };

  const speakResponse = (text: string, msgId: string) => {
    if (!('speechSynthesis' in window)) return;

    stopSpeaking();
    const cleanText = cleanTextForSpeech(text);
    if (!cleanText) return;

    const utterance = new SpeechSynthesisUtterance(cleanText);
    const langMap = { kn: 'kn-IN', en: 'en-IN', hi: 'hi-IN' };
    utterance.lang = langMap[language];
    utterance.rate = 0.95;

    const voices = window.speechSynthesis.getVoices();
    const matchedVoice =
      voices.find((v) => v.lang.replace('_', '-').toLowerCase().startsWith(langMap[language].toLowerCase())) ||
      voices.find((v) => v.lang.toLowerCase().includes('in'));
    if (matchedVoice) {
      utterance.voice = matchedVoice;
    }

    utterance.onstart = () => setSpeakingMsgId(msgId);
    utterance.onend = () => setSpeakingMsgId(null);
    utterance.onerror = () => setSpeakingMsgId(null);

    setSpeakingMsgId(msgId);
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
    }
    window.speechSynthesis.speak(utterance);
  };

  const handleSpeakClick = (text: string, msgId: string) => {
    if (!('speechSynthesis' in window)) {
      alert("Text-to-speech is not supported by your browser.");
      return;
    }

    if (speakingMsgId === msgId) {
      stopSpeaking();
      return;
    }
    speakResponse(text, msgId);
  };

  const stopSpeaking = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setSpeakingMsgId(null);
  };

  const handleSend = async (messageText?: string) => {
    const textToSend = (messageText || inputValue).trim();
    if (!textToSend || isLoading) return;

    stopSpeaking();

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      sender: 'user',
      content: textToSend,
      language,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    if (!isOnline) {
      await queueOfflineQuestion(textToSend, language);
      const offlineMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        content: language === 'kn'
          ? "ನೀವು ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿದ್ದೀರಿ. ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಕಾಯ್ದಿರಿಸಲಾಗಿದೆ (Queued)."
          : "You are offline. Your question has been queued.",
        language,
        created_at: new Date().toISOString(),
        provider: 'offline_queue',
      };
      setMessages((prev) => [...prev, offlineMsg]);
      setLatestVoiceResponse(offlineMsg);
      if (autoSpeak) {
        setTimeout(() => speakResponse(offlineMsg.content, offlineMsg.id), 120);
      }
      setIsLoading(false);
      return;
    }

    try {
      const response = await sendChatMessage(
        textToSend,
        conversationId,
        language,
        undefined,
        groqConfigured && allowExternalLlm
      );
      setConversationId(response.conversation_id);

      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        content: response.answer,
        language: response.language,
        citations: response.citations,
        follow_up_questions: response.follow_up_questions,
        warnings: response.warnings,
        provider: response.provider,
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
      setLatestVoiceResponse(assistantMessage);

      if (autoSpeak) {
        setTimeout(() => {
          speakResponse(response.answer, assistantMessage.id);
        }, 120);
      }
    } catch (err: any) {
      const errorMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        content: language === 'kn'
          ? "ಕ್ಷಮಿಸಿ, ಸರ್ವರ್‌ನೊಂದಿಗೆ ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ."
          : "Unable to reach the assistant server.",
        language,
        created_at: new Date().toISOString(),
        provider: 'error',
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  const startNewConversation = () => {
    stopSpeaking();
    setConversationId(undefined);
    setMessages([]);
    setLatestVoiceResponse(null);
    setLatestVoiceUserQuery('');
  };

  return (
    <div className="flex flex-col h-[calc(100vh-13rem)] w-full bg-[#141A17]/85 backdrop-blur-2xl rounded-3xl shadow-2xl border border-[rgba(154,205,50,0.2)] overflow-hidden">
      {/* Top Subtle Header Bar */}
      <div className="bg-[#0A0F0D]/90 px-5 py-3 flex items-center justify-between border-b border-[rgba(154,205,50,0.15)]">
        <div className="flex items-center space-x-3">
          <div className="w-8 h-8 rounded-xl bg-[#9ACD32]/10 border border-[#9ACD32]/30 flex items-center justify-center text-[#9ACD32] shadow-[0_0_12px_rgba(154,205,50,0.2)]">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h2 className="font-extrabold text-sm text-white flex items-center space-x-2">
              <span>{language === 'kn' ? 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI ಸಂವಹನ' : 'FarmBridge AI Communication'}</span>
              <span className="text-[10px] bg-[#9ACD32]/15 px-2 py-0.5 rounded-full text-[#9ACD32] border border-[#9ACD32]/30 font-bold">
                Groq LLM + RAG
              </span>
            </h2>
            <p className="text-[10px] text-stone-400">
              {language === 'kn' ? 'ಐಸಿಎಆರ್ ಕೃಷಿ ದಾಖಲೆಗಳ ಆಧಾರಿತ ನೇರ ಸಂಭಾಷಣೆ' : 'ICAR-Grounded Agricultural Knowledge Assistant'}
            </p>
          </div>
        </div>

        {/* Status Pill */}
        <div className="flex items-center space-x-2 text-xs">
          <span className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-white/5 border border-white/10 text-stone-300 text-[11px]">
            <span className="w-2 h-2 rounded-full bg-[#9ACD32] animate-pulse" />
            <span>Active Knowledge Base</span>
          </span>
        </div>
      </div>

      {/* Backend warning if Groq key missing */}
      {!groqConfigured && (
        <div className="bg-amber-950/40 border-b border-amber-600/30 px-4 py-2 text-xs text-amber-200 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
            <span>
              <strong>Notice:</strong> Running in verified rule-based RAG mode.
            </span>
          </div>
        </div>
      )}

      {/* ================= OPTION 1: TEXT ASSISTANT MODE ================= */}
      {assistantMode === 'text' && (
        <div className="flex-1 flex flex-col overflow-hidden bg-[#0A0F0D]/60">
          {/* Messages Stream */}
          <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
            {messages.map((msg) => {
              const isAssistant = msg.sender === 'assistant';
              const isSpeakingThis = speakingMsgId === msg.id;

              return (
                <div
                  key={msg.id}
                  className={`flex flex-col ${isAssistant ? 'items-start' : 'items-end'}`}
                >
                  <div
                    className={`max-w-[88%] sm:max-w-[80%] rounded-2xl px-4 py-3.5 shadow-lg ${
                      isAssistant
                        ? 'bg-[#141A17] border border-[rgba(154,205,50,0.18)] text-white rounded-bl-none'
                        : 'bg-[#1A261E] border border-[#9ACD32]/35 text-white rounded-br-none shadow-[0_0_15px_rgba(154,205,50,0.1)]'
                    }`}
                  >
                    {/* Message Header */}
                    <div className="flex items-center justify-between space-x-3 mb-2 text-[11px] pb-1.5 border-b border-white/10">
                      <span className="font-bold flex items-center space-x-1 text-stone-300">
                        {isAssistant ? (
                          <>
                            <Sparkles className="w-3.5 h-3.5 mr-1 text-[#9ACD32]" />
                            <span className="text-[#9ACD32]">{language === 'kn' ? 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI ಕೃಷಿ ಸಹಾಯಕ' : 'FarmBridge AI Co-Farmer AI Assistant'}</span>
                          </>
                        ) : (
                          <>
                            <UserIcon className="w-3.5 h-3.5 mr-1 text-[#A8D44C]" />
                            <span>Farmer (ರೈತರು)</span>
                          </>
                        )}
                      </span>

                      {/* Explicit "Speak" Button on Assistant Messages */}
                      {isAssistant && (
                        <button
                          type="button"
                          onClick={() => handleSpeakClick(msg.content, msg.id)}
                          className={`flex items-center space-x-1 px-2.5 py-1 rounded-full text-[11px] font-bold transition ${
                            isSpeakingThis
                              ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40 animate-pulse'
                              : 'bg-[#9ACD32]/10 hover:bg-[#9ACD32]/20 text-[#9ACD32] border border-[#9ACD32]/30'
                          }`}
                          title="Click to speak response"
                        >
                          {isSpeakingThis ? (
                            <>
                              <Square className="w-3 h-3 text-rose-400 fill-rose-400" />
                              <span>{language === 'kn' ? 'ನಿಲ್ಲಿಸಿ' : 'Stop'}</span>
                            </>
                          ) : (
                            <>
                              <Volume2 className="w-3.5 h-3.5 text-[#9ACD32]" />
                              <span>{language === 'kn' ? 'ಧ್ವನಿ ಓದು' : 'Speak'}</span>
                            </>
                          )}
                        </button>
                      )}
                    </div>

                    {/* Content */}
                    {renderFormattedContent(msg.content, isAssistant)}

                    {/* Citations */}
                    {msg.citations && msg.citations.length > 0 && (
                      <div className="mt-3 pt-2.5 border-t border-white/10">
                        <div className="text-[11px] font-bold text-[#9ACD32] flex items-center mb-1.5">
                          <BookOpen className="w-3.5 h-3.5 mr-1 text-[#9ACD32]" />
                          {t.chat.citationsTitle}
                        </div>
                        <div className="space-y-1.5">
                          {msg.citations.map((cite, idx) => (
                            <div key={idx} className="text-xs bg-[#0A0F0D]/70 border border-white/10 p-2.5 rounded-xl">
                              <div className="flex items-center justify-between">
                                <span className="font-semibold text-white">{cite.title}</span>
                                {cite.url && (
                                  <a
                                    href={cite.url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="text-[#9ACD32] hover:text-[#A8D44C] inline-flex items-center text-[10px] ml-1.5 underline"
                                  >
                                    <span>{language === 'kn' ? 'ದಾಖಲೆ ವೀಕ್ಷಿಸಿ' : language === 'hi' ? 'दस्तावेज़ देखें' : 'View Source'}</span>
                                    <ExternalLink className="w-2.5 h-2.5 ml-0.5" />
                                  </a>
                                )}
                              </div>
                              <span className="text-[10px] text-stone-400 block mt-0.5">{cite.publishing_org}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Follow-up Questions Suggestions */}
                  {isAssistant && msg.follow_up_questions && msg.follow_up_questions.length > 0 && (
                    <div className="mt-2.5 ml-2 max-w-[85%]">
                      <div className="flex flex-wrap gap-1.5">
                        {msg.follow_up_questions.map((fq, qIdx) => (
                          <button
                            key={qIdx}
                            onClick={() => handleSend(fq)}
                            className="text-xs bg-[#141A17] hover:bg-[#1A261E] border border-[rgba(154,205,50,0.2)] hover:border-[#9ACD32] text-stone-200 hover:text-white px-3 py-1.5 rounded-full transition shadow-sm text-left"
                          >
                            {fq}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}

            {isLoading && (
              <div className="flex items-start">
                <div className="bg-[#141A17] border border-[rgba(154,205,50,0.2)] rounded-2xl rounded-bl-none px-4 py-3 shadow-md flex items-center space-x-2 text-[#9ACD32] text-sm">
                  <Bot className="w-4 h-4 animate-spin text-[#9ACD32]" />
                  <span>{language === 'kn' ? 'ಉತ್ತರ ಸಿದ್ಧವಾಗುತ್ತಿದೆ...' : 'Reasoning with agricultural RAG...'}</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>
      )}

      {/* ================= OPTION 2: VOICE ASSISTANT MODE ================= */}
      {assistantMode === 'voice' && (
        <div className="flex-1 flex flex-col justify-between p-6 sm:p-8 bg-gradient-to-b from-[#141A17] via-[#0A0F0D] to-[#141A17] text-white relative overflow-y-auto">
          {/* Top Status in Voice Mode */}
          <div className="text-center space-y-1">
            <span className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-[#9ACD32]/10 text-[#9ACD32] border border-[#9ACD32]/30">
              <Radio className="w-3 h-3 text-[#9ACD32] animate-pulse" />
              <span>{language === 'kn' ? 'ಧ್ವನಿ ಸಂಭಾಷಣೆ ಸಕ್ರಿಯವಾಗಿದೆ (Speech Mode Active)' : 'Interactive Speech Mode Active'}</span>
            </span>
            <p className="text-xs text-stone-400">
              {language === 'kn'
                ? 'ದೊಡ್ಡ ಮೈಕ್ ಒತ್ತಿ ಮಾತನಾಡಿ. ಉತ್ತರದ ನಂತರ ತಕ್ಷಣವೇ ಧ್ವನಿ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ.'
                : 'Tap microphone to speak. The response will automatically speak aloud.'}
            </p>
          </div>

          {/* Central Animated Voice Orb */}
          <div className="my-auto flex flex-col items-center justify-center py-6">
            <div className="relative flex items-center justify-center">
              {(isListening || speakingMsgId) && (
                <>
                  <div className={`absolute w-48 h-48 rounded-full animate-ping opacity-25 ${speakingMsgId ? 'bg-[#9ACD32]' : 'bg-rose-500'}`} />
                  <div className={`absolute w-40 h-40 rounded-full animate-pulse opacity-40 ${speakingMsgId ? 'bg-[#A8D44C]' : 'bg-rose-400'}`} />
                </>
              )}

              <button
                type="button"
                onClick={toggleListening}
                disabled={isLoading}
                className={`relative w-28 h-28 sm:w-32 sm:h-32 rounded-full flex flex-col items-center justify-center shadow-2xl transition-all transform hover:scale-105 active:scale-95 ${
                  isListening
                    ? 'bg-rose-600 text-white shadow-rose-500/50 animate-pulse ring-4 ring-rose-400'
                    : speakingMsgId
                    ? 'bg-[#9ACD32] text-[#0A0F0D] shadow-[0_0_30px_rgba(154,205,50,0.5)] ring-4 ring-[#A8D44C]'
                    : 'bg-gradient-to-tr from-[#9ACD32] to-[#A8D44C] text-[#0A0F0D] shadow-[0_0_25px_rgba(154,205,50,0.3)]'
                }`}
              >
                {isLoading ? (
                  <Bot className="w-10 h-10 animate-spin" />
                ) : isListening ? (
                  <MicOff className="w-10 h-10 animate-bounce" />
                ) : speakingMsgId ? (
                  <Volume2 className="w-10 h-10 animate-pulse" />
                ) : (
                  <Mic className="w-10 h-10" />
                )}
                <span className="text-[10px] font-black mt-1 tracking-wide">
                  {isLoading
                    ? 'Reasoning...'
                    : isListening
                    ? 'Listening...'
                    : speakingMsgId
                    ? 'Speaking...'
                    : 'Tap to Speak'}
                </span>
              </button>
            </div>

            {latestVoiceUserQuery && (
              <div className="mt-4 max-w-md text-center text-xs text-stone-300 bg-[#0A0F0D] border border-white/10 px-4 py-2 rounded-xl">
                <span className="text-stone-400 block text-[10px] uppercase font-bold">You said:</span>
                "{latestVoiceUserQuery}"
              </div>
            )}
          </div>

          {/* Bottom Card for latest voice response */}
          {latestVoiceResponse && (
            <div className="bg-[#141A17]/95 border border-[rgba(154,205,50,0.25)] rounded-2xl p-4 sm:p-5 shadow-2xl max-w-xl mx-auto w-full space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#9ACD32] flex items-center">
                  <Sparkles className="w-3.5 h-3.5 mr-1 text-[#9ACD32]" />
                  {language === 'kn' ? 'ಫಾರ್ಮ್‌ಬ್ರಿಡ್ಜ್ AI ಉತ್ತರ' : 'Assistant Response'}
                </span>

                <button
                  type="button"
                  onClick={() => handleSpeakClick(latestVoiceResponse.content, latestVoiceResponse.id)}
                  className={`flex items-center space-x-1.5 px-3.5 py-1.5 rounded-full text-xs font-black transition shadow-lg ${
                    speakingMsgId === latestVoiceResponse.id
                      ? 'bg-rose-500 hover:bg-rose-600 text-white animate-pulse'
                      : 'bg-[#9ACD32] hover:bg-[#A8D44C] text-[#0A0F0D]'
                  }`}
                >
                  {speakingMsgId === latestVoiceResponse.id ? (
                    <>
                      <Square className="w-3.5 h-3.5 fill-white" />
                      <span>{language === 'kn' ? 'ನಿಲ್ಲಿಸಿ' : 'Stop'}</span>
                    </>
                  ) : (
                    <>
                      <Volume2 className="w-4 h-4" />
                      <span>{language === 'kn' ? 'ಪುನಃ ಕೇಳಿ' : 'Speak Again'}</span>
                    </>
                  )}
                </button>
              </div>

              <p className="text-xs sm:text-sm text-stone-200 line-clamp-4 leading-relaxed">
                {latestVoiceResponse.content}
              </p>
            </div>
          )}
        </div>
      )}

      {/* ========================================================================= */}
      {/* EXACT USER SPECIFICATION: BOTTOM OF THE PAGE CONTROLS                     */}
      {/* "below the page auto speak on , text mode , speech mode. New chat"        */}
      {/* ========================================================================= */}
      <div className="p-3 sm:p-4 bg-[#0A0F0D] border-t border-[rgba(154,205,50,0.2)] space-y-3">
        {/* Controls Toolbar Bar: Auto Speak ON, Text Mode, Speech Mode, New Chat */}
        <div className="flex items-center justify-between flex-wrap gap-2 text-xs">
          {/* Left Group: New Chat */}
          <button
            type="button"
            onClick={startNewConversation}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-bold bg-[#141A17] hover:bg-white/10 text-stone-200 border border-white/10 hover:border-[#9ACD32] transition"
            title="Start new conversation"
          >
            <Plus className="w-3.5 h-3.5 text-[#9ACD32]" />
            <span>{language === 'kn' ? 'ಹೊಸ ಸಂಭಾಷಣೆ (New Chat)' : 'New Chat'}</span>
          </button>

          {/* Right Group: External AI Opt-In, Auto Speak Toggle & Mode Switchers */}
          <div className="flex items-center flex-wrap gap-2">
            {groqConfigured && (
              <button
                type="button"
                onClick={() => setAllowExternalLlm(!allowExternalLlm)}
                className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-bold transition border ${
                  allowExternalLlm
                    ? 'bg-sky-500/15 text-sky-300 border-sky-400/40'
                    : 'bg-[#141A17] text-stone-300 border-white/10 hover:text-white'
                }`}
                title="Opt in to send your query and farm summary to Groq Cloud AI; off keeps processing on local ICAR/UAS RAG."
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>{allowExternalLlm ? 'Cloud AI: ON' : 'Local RAG Only'}</span>
              </button>
            )}

            {/* Auto Speak Toggle */}
            <button
              type="button"
              onClick={() => {
                if (speakingMsgId) stopSpeaking();
                setAutoSpeak(!autoSpeak);
              }}
              className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-bold transition border ${
                autoSpeak
                  ? 'bg-[#9ACD32]/15 text-[#9ACD32] border-[#9ACD32]/40 shadow-[0_0_10px_rgba(154,205,50,0.2)]'
                  : 'bg-[#141A17] text-stone-400 border-white/10 hover:text-white'
              }`}
              title="Toggle automatic speech on response"
            >
              <div className={`w-2 h-2 rounded-full ${autoSpeak ? 'bg-[#9ACD32] animate-pulse' : 'bg-stone-500'}`} />
              {autoSpeak ? <Volume2 className="w-3.5 h-3.5 text-[#9ACD32]" /> : <VolumeX className="w-3.5 h-3.5" />}
              <span>{autoSpeak ? 'Auto Speak: ON' : 'Auto Speak: OFF'}</span>
            </button>

            {/* Mode Switcher: Text Mode vs Speech Mode */}
            <div className="flex items-center bg-[#141A17] p-1 rounded-xl border border-white/10">
              <button
                type="button"
                onClick={() => {
                  stopSpeaking();
                  setAssistantMode('text');
                }}
                className={`flex items-center space-x-1 px-2.5 py-1 rounded-lg text-xs font-bold transition ${
                  assistantMode === 'text'
                    ? 'bg-[#9ACD32] text-[#0A0F0D] shadow-sm'
                    : 'text-stone-400 hover:text-white'
                }`}
              >
                <MessageSquare className="w-3 h-3" />
                <span>{language === 'kn' ? 'ಪಠ್ಯ ಮೋಡ್' : 'Text Mode'}</span>
              </button>

              <button
                type="button"
                onClick={() => {
                  stopSpeaking();
                  setAssistantMode('voice');
                }}
                className={`flex items-center space-x-1 px-2.5 py-1 rounded-lg text-xs font-bold transition ${
                  assistantMode === 'voice'
                    ? 'bg-[#9ACD32] text-[#0A0F0D] shadow-sm animate-pulse'
                    : 'text-stone-400 hover:text-white'
                }`}
              >
                <Headphones className="w-3 h-3" />
                <span>{language === 'kn' ? 'ಧ್ವನಿ ಮೋಡ್' : 'Speech Mode'}</span>
              </button>
            </div>
          </div>
        </div>

        {/* Text Input Row (when in text mode) */}
        {assistantMode === 'text' && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center space-x-2"
          >
            <button
              type="button"
              onClick={toggleListening}
              className={`p-2.5 rounded-xl transition ${
                isListening
                  ? 'bg-rose-600 text-white animate-pulse shadow-md'
                  : 'bg-[#141A17] hover:bg-[#1A261E] text-stone-300 hover:text-[#9ACD32] border border-white/10'
              }`}
              title="Voice input"
            >
              {isListening ? <MicOff className="w-5 h-5 text-white" /> : <Mic className="w-5 h-5" />}
            </button>

            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder={t.chat.placeholder}
              className="flex-1 bg-[#141A17] border border-white/10 focus:border-[#9ACD32] rounded-xl px-4 py-2.5 text-sm text-white placeholder-stone-500 outline-none transition"
            />

            <button
              type="submit"
              disabled={!inputValue.trim() || isLoading}
              className="bg-[#9ACD32] hover:bg-[#A8D44C] disabled:opacity-40 text-[#0A0F0D] p-2.5 rounded-xl transition shadow-[0_0_15px_rgba(154,205,50,0.2)] font-bold flex items-center justify-center"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
