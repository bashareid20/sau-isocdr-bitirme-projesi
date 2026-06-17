"""
IsoCDR IsoAI — AI Cybersecurity Assistant Backend
Provides intelligent, context-aware responses about CDR, zero-trust, and cybersecurity.
Streams responses for a premium real-time experience.
"""

import asyncio
import json
import logging
import random
import re
from typing import AsyncGenerator

import httpx
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.config import settings

router = APIRouter(prefix="/api/ai", tags=["IsoAI Assistant"])
logger = logging.getLogger("isocdr.ai")


class ChatMessage(BaseModel):
    message: str
    context: dict = {}


ISOAI_SYSTEM_PROMPT = (
    "You are IsoAI, the embedded cybersecurity copilot for IsoCDR — a Zero-Trust "
    "Content Disarm and Reconstruction (CDR) product. "
    "Explain CDR, sandbox isolation, threat neutralization (macros, PDF JavaScript, OLE, "
    "dangerous spreadsheet formulas, metadata), and safe reconstruction. "
    "Be accurate and practical; if unsure, say so. Use **bold** sparingly for key terms only. "
    "Keep answers focused; prefer short sections and bullet lists when helpful. "
    "Never claim real-time access to the user's files unless context explicitly includes job details."
)


def _isoai_system_content(context: dict) -> str:
    """Merge static IsoAI instructions with optional UI context."""
    lines = [ISOAI_SYSTEM_PROMPT]
    if context.get("file_type"):
        lines.append(f"Optional UI context — last file type discussed: {context['file_type']}.")
    if context.get("threats_found") is not None:
        lines.append(f"Optional UI context — threats_found count: {context['threats_found']}.")
    return "\n".join(lines)


def _sse_event(content: str, done: bool) -> str:
    return f"data: {json.dumps({'content': content, 'done': done})}\n\n"


def _effective_gemini_api_key() -> str:
    """Google AI Studio keys start with AIza; allow GEMINI_API_KEY or AI_API_KEY."""
    if settings.GEMINI_API_KEY:
        return settings.GEMINI_API_KEY
    if settings.AI_API_KEY.startswith("AIza"):
        return settings.AI_API_KEY
    return ""


def _gemini_extract_text(chunk: dict) -> str:
    parts_out: list[str] = []
    for cand in chunk.get("candidates") or []:
        content = cand.get("content") or {}
        for part in content.get("parts") or []:
            t = part.get("text")
            if t:
                parts_out.append(t)
    return "".join(parts_out)


def _gemini_parse_sse_data(raw: str) -> list[dict]:
    """One SSE payload may be a JSON object or a JSON array of objects."""
    raw = raw.strip()
    if not raw:
        return []
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if isinstance(obj, list):
        return [x for x in obj if isinstance(x, dict)]
    if isinstance(obj, dict):
        return [obj]
    return []


async def stream_gemini_llm(user_message: str, context: dict, api_key: str) -> AsyncGenerator[str, None]:
    """Stream from Google Generative Language API (Gemini), SSE via alt=sse."""
    system = _isoai_system_content(context)
    model = settings.GEMINI_MODEL.strip()
    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{model}:streamGenerateContent?alt=sse"
    )
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user_message}]}],
        "generationConfig": {
            "temperature": 0.35,
            "maxOutputTokens": 2048,
        },
    }
    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }
    timeout = httpx.Timeout(120.0, connect=15.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=headers, json=body) as resp:
                if resp.status_code >= 400:
                    detail = (await resp.aread()).decode("utf-8", errors="replace")[:800]
                    yield _sse_event(
                        f"IsoAI could not reach Gemini (HTTP {resp.status_code}). "
                        f"Check GEMINI_API_KEY and GEMINI_MODEL. Server said: {detail}",
                        False,
                    )
                    yield _sse_event("", True)
                    return
                async for line in resp.aiter_lines():
                    line = (line or "").strip()
                    if not line.startswith("data:"):
                        continue
                    data_raw = line[5:].strip()
                    for obj in _gemini_parse_sse_data(data_raw):
                        err = obj.get("error")
                        if isinstance(err, dict):
                            msg = err.get("message", json.dumps(err)[:300])
                            yield _sse_event(f"Gemini API error: {msg}", False)
                            yield _sse_event("", True)
                            return
                        piece = _gemini_extract_text(obj)
                        if piece:
                            yield _sse_event(piece, False)
                yield _sse_event("", True)
    except httpx.HTTPError as exc:
        logger.warning("IsoAI Gemini HTTP error: %s", exc)
        yield _sse_event(f"The Gemini request failed: {exc!s}", False)
        yield _sse_event("", True)


async def stream_openai_compatible_llm(user_message: str, context: dict) -> AsyncGenerator[str, None]:
    """Stream tokens from any OpenAI-compatible /v1/chat/completions API (e.g. Groq)."""
    messages = [
        {"role": "system", "content": _isoai_system_content(context)},
        {"role": "user", "content": user_message},
    ]
    url = f"{settings.AI_CHAT_BASE_URL}/chat/completions"
    payload = {
        "model": settings.AI_CHAT_MODEL,
        "messages": messages,
        "stream": True,
        "temperature": 0.35,
        "max_tokens": 2048,
    }
    headers = {
        "Authorization": f"Bearer {settings.AI_API_KEY}",
        "Content-Type": "application/json",
    }
    timeout = httpx.Timeout(120.0, connect=15.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code >= 400:
                    detail = (await resp.aread()).decode("utf-8", errors="replace")[:800]
                    yield _sse_event(
                        f"IsoAI could not reach the language model (HTTP {resp.status_code}). "
                        f"Check AI_API_KEY and AI_CHAT_MODEL. Server said: {detail}",
                        False,
                    )
                    yield _sse_event("", True)
                    return
                async for line in resp.aiter_lines():
                    line = (line or "").strip()
                    if not line.startswith("data:"):
                        continue
                    data_raw = line[5:].strip()
                    if data_raw == "[DONE]":
                        yield _sse_event("", True)
                        return
                    try:
                        obj = json.loads(data_raw)
                    except json.JSONDecodeError:
                        continue
                    for choice in obj.get("choices") or []:
                        delta = choice.get("delta") or {}
                        piece = delta.get("content")
                        if piece:
                            yield _sse_event(piece, False)
                yield _sse_event("", True)
    except httpx.HTTPError as exc:
        logger.warning("IsoAI LLM HTTP error: %s", exc)
        yield _sse_event(f"The model request failed: {exc!s}", False)
        yield _sse_event("", True)


async def stream_chat_reply(message: ChatMessage) -> AsyncGenerator[str, None]:
    """Route to a real LLM when configured; otherwise the built-in knowledge base."""
    ctx = message.context or {}
    gemini_key = _effective_gemini_api_key()
    if gemini_key:
        async for chunk in stream_gemini_llm(message.message, ctx, gemini_key):
            yield chunk
        return
    if settings.AI_API_KEY and not settings.AI_API_KEY.startswith("AIza"):
        async for chunk in stream_openai_compatible_llm(message.message, ctx):
            yield chunk
        return
    text = find_best_response(message.message, ctx)
    async for chunk in stream_response(text):
        yield chunk


# --- Knowledge Base ---

CDR_KNOWLEDGE = {
    "cdr": (
        "Content Disarm and Reconstruction (CDR) is a proactive cybersecurity technology that assumes all files "
        "are potentially malicious. Instead of scanning for known threats, CDR deconstructs every file into its "
        "fundamental components, validates each element against strict whitelists, removes all active content, "
        "and reconstructs a clean, visually identical version.\n\n"
        "This approach eliminates both known and zero-day threats because it doesn't rely on signature databases "
        "or behavioral analysis. The reconstructed file retains full visual fidelity while being completely free "
        "of executable code, embedded scripts, and hidden payloads.\n\n"
        "IsoCDR implements this process inside isolated Docker containers with disabled network access, "
        "ensuring that even if malicious code executes during analysis, it cannot compromise the host system."
    ),
    "zero-trust": (
        "Zero-Trust Architecture operates on a fundamental principle: never trust, always verify. "
        "In the context of IsoCDR, this means:\n\n"
        "• **No implicit trust** — Every uploaded file is treated as hostile regardless of its source, "
        "file extension, or apparent content type.\n"
        "• **Isolation-first processing** — All file operations occur inside ephemeral containers with "
        "no network access, limited CPU/memory, and read-only base filesystems.\n"
        "• **Least privilege execution** — Sandbox containers run as non-root users with minimal permissions.\n"
        "• **Immutable infrastructure** — Each processing container is destroyed after use, leaving no "
        "persistent attack surface.\n"
        "• **Continuous validation** — Every extracted component undergoes structural validation before "
        "being included in the reconstructed output.\n\n"
        "This model ensures that even sophisticated supply-chain attacks or zero-day exploits embedded "
        "in documents cannot reach your trusted environment."
    ),
    "macro": (
        "VBA Macros represent one of the most prevalent attack vectors in enterprise environments. "
        "Malicious macros embedded in Office documents can:\n\n"
        "• Execute PowerShell commands to download secondary payloads\n"
        "• Establish reverse shells for remote access\n"
        "• Exfiltrate sensitive data to external servers\n"
        "• Deploy ransomware across network shares\n"
        "• Modify system registry entries for persistence\n\n"
        "IsoCDR's DOCX/XLSX/PPTX sanitizers completely remove all VBA project binaries, "
        "macro-enabled content types, and Auto_Open/Document_Open triggers. The reconstructed "
        "document preserves all text, formatting, tables, and images while being entirely macro-free.\n\n"
        "Detection indicators include: `vbaProject.bin`, `AutoOpen`, `Document_Open`, "
        "`Workbook_Open`, and `CreateObject` references."
    ),
    "javascript": (
        "Embedded JavaScript in PDF documents is a critical threat vector used in targeted attacks. "
        "Malicious JavaScript can exploit vulnerabilities in PDF readers to:\n\n"
        "• Execute arbitrary code on the host system\n"
        "• Trigger heap spray attacks for memory corruption\n"
        "• Launch drive-by downloads\n"
        "• Exploit reader-specific vulnerabilities (CVE-based attacks)\n\n"
        "IsoCDR's PDF sanitizer identifies and removes all JavaScript references including "
        "`/JavaScript`, `/JS`, `/OpenAction`, and `/AA` (Additional Actions) entries. "
        "The engine also strips embedded files, auto-submit forms, and URI-based redirections.\n\n"
        "Post-sanitization, the PDF retains its visual content, text, and images while being "
        "completely inert — no executable logic remains."
    ),
    "phishing": (
        "Phishing attacks frequently leverage weaponized document attachments as their primary "
        "delivery mechanism. Common phishing document characteristics include:\n\n"
        "• Office documents with embedded macros that execute on open\n"
        "• PDFs containing JavaScript-based redirect chains\n"
        "• Files with external OLE object references to malicious servers\n"
        "• Documents exploiting template injection techniques\n"
        "• Images with steganographically hidden payloads\n\n"
        "IsoCDR neutralizes all these attack vectors through its CDR pipeline. When a phishing "
        "attachment is processed, every active component is stripped — macros, scripts, external "
        "references, OLE objects, and metadata. The recipient gets a clean, safe document that "
        "looks identical to the original but contains zero executable content.\n\n"
        "This approach is particularly effective because it works against zero-day phishing kits "
        "that haven't been catalogued by traditional antivirus solutions."
    ),
    "ransomware": (
        "Ransomware delivery through document-based attacks remains a top enterprise threat. "
        "The typical kill chain involves:\n\n"
        "1. **Initial Access** — Weaponized document delivered via email\n"
        "2. **Execution** — Macro/script executes on document open\n"
        "3. **Download** — Stager payload fetched from C2 server\n"
        "4. **Lateral Movement** — Ransomware propagates across network\n"
        "5. **Encryption** — Files encrypted, ransom demanded\n\n"
        "IsoCDR breaks this kill chain at Step 1 by ensuring the weaponized document never reaches "
        "the user in its original form. The CDR process removes all executable components, making "
        "it impossible for the document to execute the initial stager.\n\n"
        "Combined with network-isolated sandbox processing, even if the malicious payload attempts "
        "to execute during analysis, it cannot reach external C2 servers or propagate laterally."
    ),
    "sandbox": (
        "IsoCDR's sandbox architecture provides defense-in-depth through multiple isolation layers:\n\n"
        "**Container Isolation:**\n"
        "• Each file is processed in a dedicated Docker container\n"
        "• Containers run with `--network=none` (no network access)\n"
        "• Memory limited to 256MB, CPU limited to 0.5 cores\n"
        "• Processing timeout enforced (120 seconds max)\n"
        "• Non-root execution with read-only base filesystem\n\n"
        "**Lifecycle Management:**\n"
        "• Containers are created on-demand per file\n"
        "• Automatically destroyed after processing completes\n"
        "• No persistent state between processing sessions\n"
        "• Quarantine files cleaned up after sanitization\n\n"
        "**Security Boundaries:**\n"
        "• Host filesystem access restricted to mounted volumes only\n"
        "• No privileged container capabilities\n"
        "• Process isolation via Linux namespaces\n"
        "• Audit logging for all container operations\n\n"
        "This ensures that even sophisticated fileless malware or container escape exploits "
        "have minimal attack surface to exploit."
    ),
    "metadata": (
        "File metadata can inadvertently expose sensitive information or serve as an attack vector:\n\n"
        "**Privacy Risks:**\n"
        "• Author names, organization details, internal paths\n"
        "• GPS coordinates in image EXIF data\n"
        "• Document revision history revealing confidential edits\n"
        "• Software version information enabling targeted exploits\n\n"
        "**Security Risks:**\n"
        "• Hidden XML streams containing obfuscated payloads\n"
        "• EXIF injection attacks in image metadata\n"
        "• Custom metadata fields with encoded commands\n\n"
        "IsoCDR's sanitization process strips all metadata fields and replaces them with neutral "
        "values. For images, the engine completely re-encodes the pixel data, eliminating any "
        "steganographically hidden content while preserving visual quality."
    ),
    "malware": (
        "Malware delivered through documents typically relies on execution primitives—macros, scripts, "
        "embedded binaries, or chained exploits. Traditional antivirus depends on prior knowledge of "
        "those binaries. IsoCDR removes the execution surface entirely: even novel malware families cannot "
        "execute from a file that no longer contains executable content.\n\n"
        "After reconstruction, the document is data-only: text, tables, images, and layout. There is no "
        "path for a dropper to run, no shellcode host, and no script interpreter entry point bound to the "
        "original attack document."
    ),
}

THREAT_EXPLANATIONS = {
    "macro": "VBA Macro — Executable code embedded in Office documents. Often used to download malware or execute system commands.",
    "javascript": "JavaScript — Embedded script code in PDF documents. Can exploit reader vulnerabilities for code execution.",
    "embedded_file": "Embedded File — Hidden file attachment within a document. May contain executables or secondary payloads.",
    "external_link": "External Link — Reference to an external resource. Could redirect to malicious content or C2 servers.",
    "ole_object": "OLE Object — Linked or embedded object using Microsoft's Object Linking and Embedding. Common malware vector.",
    "metadata": "Metadata — Document properties and hidden information. May contain sensitive data or injected payloads.",
    "hidden_content": "Hidden Content — Concealed data within the file structure. Potential indicator of steganography or data exfiltration.",
    "executable": "Executable Content — Binary or script code that can run on the host system. Critical security threat.",
    "auto_action": "Auto Action — Code configured to execute automatically when the document is opened. Primary macro-based attack vector.",
    "suspicious_formula": "Suspicious Formula — Spreadsheet formula with system-level function calls (CMD, EXEC, DDE). Can execute arbitrary commands.",
}

GREETING_RESPONSES = [
    "Welcome to IsoAI — your cybersecurity intelligence assistant. I'm here to help you understand threat analysis, CDR operations, and Zero-Trust security architecture. How can I assist you today?",
    "IsoAI online. I'm your dedicated cybersecurity copilot for the IsoCDR platform. I can help explain detected threats, guide you through sanitization processes, or answer questions about Zero-Trust security. What would you like to know?",
    "Greetings. I'm IsoAI, the security intelligence module of the IsoCDR platform. I specialize in threat analysis, CDR operations, and cybersecurity education. What can I help you with?",
]

FALLBACK_RESPONSES = [
    "That's an interesting question. From a cybersecurity perspective, I'd recommend approaching this through the lens of Zero-Trust principles — verify everything, trust nothing. Could you provide more specific context about what you'd like to explore? I can assist with CDR processes, threat analysis, file sanitization strategies, or general cybersecurity concepts.",
    "I appreciate the question. While my primary expertise is in Content Disarm and Reconstruction technology, I can provide guidance on a range of cybersecurity topics. Could you rephrase or specify which aspect of security you'd like me to address? For example: threat analysis, file sanitization, macro security, or Zero-Trust architecture.",
    "Acknowledged. Let me contextualize that within the IsoCDR framework. Our CDR engine operates on the principle that every file is a potential threat vector until it has been fully deconstructed and rebuilt from verified safe components. If you have questions about a specific file type, threat category, or security concept, I'm ready to provide detailed analysis.",
]


def find_best_response(message: str, context: dict = {}) -> str:
    """Generate an intelligent response based on message content."""
    msg_lower = message.lower().strip()

    # Greetings
    if any(g in msg_lower for g in ["hello", "hi", "hey", "merhaba", "help", "start"]):
        return random.choice(GREETING_RESPONSES)

    # Topic matching
    topic_keywords = {
        "cdr": ["cdr", "content disarm", "disarm and reconstruction", "sanitization", "sanitize", "reconstruct"],
        "zero-trust": ["zero-trust", "zero trust", "never trust", "isolation", "trust nothing"],
        "macro": ["macro", "vba", "vba project", "auto_open", "document_open"],
        "javascript": ["javascript", "js", "script", "pdf script", "embedded script"],
        "phishing": ["phishing", "phish", "email attack", "social engineering", "spear phishing"],
        "ransomware": ["ransomware", "ransom", "encrypt", "wannacry", "lockbit", "cryptolocker"],
        "sandbox": ["sandbox", "container", "docker", "isolation", "ephemeral", "isolated"],
        "metadata": ["metadata", "exif", "properties", "hidden data", "steganography"],
        "malware": ["malware", "trojan", "virus", "dropper", "payload", "worm", "botnet"],
    }

    for topic, keywords in topic_keywords.items():
        if any(kw in msg_lower for kw in keywords):
            return CDR_KNOWLEDGE[topic]

    # Threat type explanations
    for threat_key, explanation in THREAT_EXPLANATIONS.items():
        if threat_key.replace("_", " ") in msg_lower or threat_key in msg_lower:
            return (
                f"**Threat Classification: {explanation}**\n\n"
                f"IsoCDR automatically detects and neutralizes this threat type during the "
                f"CDR pipeline. The affected component is either removed entirely or replaced "
                f"with a safe equivalent, ensuring the reconstructed file is completely inert.\n\n"
                f"If you've encountered this threat in a processed file, the sanitization report "
                f"will show the specific action taken — typically 'removed' or 'neutralized'."
            )

    # File type questions
    file_types = {
        "pdf": "PDF files can contain JavaScript, auto-actions, embedded files, and form submission triggers. IsoCDR's PDF sanitizer removes all executable content while preserving text, images, and document structure.",
        "docx": "Word documents (.docx) are ZIP-based XML archives that can harbor VBA macros, OLE objects, ActiveX controls, and external template references. IsoCDR strips all active content from the XML structure.",
        "xlsx": "Excel files (.xlsx) can contain dangerous formulas (CMD, EXEC, DDE), VBA macros, and external data connections. IsoCDR neutralizes formula-based attacks and removes all macro binaries.",
        "pptx": "PowerPoint files (.pptx) may include macro-triggered actions, embedded scripts, and OLE objects. IsoCDR removes all action triggers and executable content from slide XML.",
        "image": "Images can carry threats through EXIF metadata injection, steganographic payloads, and polyglot file structures. IsoCDR strips all metadata and re-encodes the raw pixel data.",
    }

    for ft, explanation in file_types.items():
        if ft in msg_lower:
            return explanation

    # How does it work
    if any(p in msg_lower for p in ["how does", "how do", "nasıl", "explain", "what is", "nedir"]):
        return (
            "IsoCDR operates through a three-stage Zero-Trust pipeline:\n\n"
            "**Stage 1 — Quarantine & Analysis:**\n"
            "The uploaded file is immediately quarantined and assigned a unique process ID. "
            "A pre-sanitization threat analysis scans for known malicious signatures, suspicious "
            "byte patterns, and anomalous file structures.\n\n"
            "**Stage 2 — Deconstruction:**\n"
            "The file is broken down into its fundamental components — text, images, formatting, "
            "and structural elements. All active content (macros, scripts, embedded objects) is "
            "identified and isolated.\n\n"
            "**Stage 3 — Sanitization & Reconstruction:**\n"
            "Each component is validated against strict whitelists. Only verified safe elements "
            "are used to rebuild the document. The output file is visually identical but contains "
            "zero executable content.\n\n"
            "The entire process occurs inside network-isolated Docker containers that are "
            "automatically destroyed after processing."
        )

    # What threats / what do you detect
    if any(p in msg_lower for p in ["threat", "detect", "find", "scan", "what can"]):
        return (
            "IsoCDR detects and neutralizes the following threat categories:\n\n"
            "**CRITICAL:**\n"
            "• Embedded JavaScript and VBScript\n"
            "• PowerShell/cmd.exe command references\n"
            "• Windows Script Host (WScript.Shell) invocations\n\n"
            "**HIGH:**\n"
            "• VBA Macros (Auto_Open, Document_Open, Workbook_Open)\n"
            "• OLE/ActiveX objects\n"
            "• Dangerous spreadsheet formulas (CMD, EXEC, DDE)\n"
            "• Executable file signatures in document streams\n\n"
            "**MEDIUM:**\n"
            "• External links and template references\n"
            "• Suspicious metadata content\n"
            "• Base64-encoded obfuscated content\n"
            "• File size anomalies (steganography indicators)\n\n"
            "**LOW:**\n"
            "• EXIF metadata in images\n"
            "• Standard document properties\n\n"
            "All detected threats are logged in the sanitization report with severity, "
            "description, location, and action taken."
        )

    # Context-aware: if there's file processing context
    if context.get("file_type"):
        ft = context["file_type"]
        threats = context.get("threats_found", 0)
        return (
            f"Based on the analysis of your {ft.upper()} file, IsoCDR's CDR engine processed "
            f"the document through its full sanitization pipeline. "
            f"{'The engine detected and neutralized ' + str(threats) + ' potential threat(s). ' if threats > 0 else 'No active threats were detected. '}"
            f"The reconstructed file maintains visual integrity while ensuring all "
            f"potentially dangerous components have been removed.\n\n"
            f"You can download the sanitized version from the processing queue. "
            f"The threat report provides detailed information about each finding."
        )

    return random.choice(FALLBACK_RESPONSES)


async def stream_response(text: str) -> AsyncGenerator[str, None]:
    """Stream response word by word for real-time effect."""
    words = text.split(' ')
    for i, word in enumerate(words):
        chunk = word + (' ' if i < len(words) - 1 else '')
        yield f"data: {json.dumps({'content': chunk, 'done': False})}\n\n"
        # Variable delay for natural feel
        delay = random.uniform(0.02, 0.06)
        if word.endswith(('.', '!', '?', ':')):
            delay = random.uniform(0.08, 0.15)
        elif word.endswith(','):
            delay = random.uniform(0.04, 0.08)
        await asyncio.sleep(delay)
    yield f"data: {json.dumps({'content': '', 'done': True})}\n\n"


@router.post("/chat")
async def chat(message: ChatMessage):
    """Process a chat message and return streaming response."""
    return StreamingResponse(
        stream_chat_reply(message),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/suggestions")
async def get_suggestions():
    """Return suggested questions for the AI assistant."""
    return {
        "suggestions": [
            "How does CDR sanitization work?",
            "What is Zero-Trust architecture?",
            "What threats can IsoCDR detect?",
            "Explain VBA macro attacks",
            "How does sandbox isolation protect me?",
            "What is ransomware delivery via documents?",
            "How are PDF JavaScript attacks neutralized?",
            "What metadata risks exist in files?",
            "How does IsoCDR stop document-based malware?",
        ],
    }
