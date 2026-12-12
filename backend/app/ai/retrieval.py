"""Local keyword retrieval (TF-IDF style). This is the documented fallback for when pgvector or an
embedding API is not available. It only ever sees chunks of documents passed in by the caller,
and the caller only passes documents owned by the signed-in user."""
import math
import re
from dataclasses import dataclass

STOP = set("a an the and or of to in on for with is are was were be been it this that these those my me i you your "
           "what which who how does do did can could please explain tell show about from at by as report reports "
           "document documents uploaded mention mentioned simple english meaning mean term".split())
CHUNK_CHARS = 700


@dataclass
class Chunk:
    document_id: str
    filename: str
    page: int
    text: str


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP and len(t) > 1]


def build_chunks(docs) -> list[Chunk]:
    """Split each page into line-aligned chunks, keeping document id, filename and page number."""
    chunks: list[Chunk] = []
    for d in docs:
        for page_no, page in enumerate((d.extracted_text or "").split("\f"), start=1):
            buf = ""
            for line in page.splitlines():
                if len(buf) + len(line) > CHUNK_CHARS and buf:
                    chunks.append(Chunk(str(d.id), d.filename, page_no, buf.strip()))
                    buf = ""
                buf += line + "\n"
            if buf.strip():
                chunks.append(Chunk(str(d.id), d.filename, page_no, buf.strip()))
    return chunks


def search(query: str, chunks: list[Chunk], k: int = 4) -> list[Chunk]:
    q = set(tokens(query))
    if not q or not chunks:
        return []
    chunk_tokens = [tokens(c.text) for c in chunks]
    n = len(chunks)
    df = {t: sum(1 for ct in chunk_tokens if t in ct) for t in q}
    scored = []
    for c, ct in zip(chunks, chunk_tokens):
        if not ct:
            continue
        score = sum(ct.count(t) * math.log(1 + n / (1 + df[t])) for t in q if df[t]) / math.sqrt(len(ct))
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:k]]
