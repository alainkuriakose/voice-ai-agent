"""RAG over the FAQ and price list: load -> split -> embed -> retrieve -> answer or refuse."""
import hashlib
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langsmith import traceable

from app import llm
from app.rules import normalize
from app.schemas import GroundedAnswer

KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "knowledge"
MIN_SCORE = 0.25  # below this, the closest chunk is not related to the question
TOP_K = 3

STOPWORDS = set(normalize("a an the is are do does you your i my me we our it to of for in on at and or with will can be this that "
                "what which when how if there any please tell about hai hain kya ka ki ke aap mera meri ko se "
                "है हैं क्या का की के आप मेरा मेरी को से").split())
# One word per idea, so "charge", "price" and "kitna" can match each other.
SAME_MEANING = {
    "cost": "charge charges price prices fee fees rate much kitna kitne kitni kharcha paisa कितना कितने कितनी खर्च खर्चा पैसा पैसे चार्ज",
    "visit": "visits inspection checking विजिट",
    "repair": "repairs repairing fix fixing ठीक मरम्मत रिपेयर",
    "warranty": "guarantee वारंटी गारंटी",
    "pay": "payment upi card cash paid भुगतान",
    "ac": "conditioner conditioners एसी",
    "brand": "brands company companies",
    "home": "ghar घर",
    "hour": "hours time timing timings",
    "cancel": "cancellation cancelling",
}
CANONICAL = {normalize(word): main for main, words in SAME_MEANING.items() for word in words.split()}


def words_in(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+|[\u0900-\u097F]+", normalize(text))
    return [CANONICAL.get(token, token) for token in tokens if token not in STOPWORDS]


class LocalEmbeddings(Embeddings):
    """Small keyword embedding: each word adds 1 at a hashed position. Free, offline, no download."""

    size = 2048

    def embed_query(self, text: str) -> list[float]:
        vector = np.zeros(self.size)
        for word in set(words_in(text)):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % self.size] += 1
        return (vector / (np.linalg.norm(vector) or 1)).tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]


def load_chunks() -> list[Document]:
    """One chunk per '## question' block, so a price never gets cut from its label."""
    chunks = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        for block in path.read_text(encoding="utf-8").split("## ")[1:]:
            title, english, hindi = block.strip().split("\n")
            chunks.append(Document(page_content=f"{title}\n{english}",
                                   metadata={"source": path.name, "en": english, "hi": hindi}))
    return chunks


@lru_cache
def vector_store() -> InMemoryVectorStore:
    store = InMemoryVectorStore(LocalEmbeddings())
    store.add_documents(load_chunks())
    return store


@traceable(run_type="retriever", name="search_faq")
def retrieve(question: str) -> list[tuple[Document, float]]:
    found = vector_store().similarity_search_with_score(question, k=TOP_K)
    return [(doc, score) for doc, score in found if score >= MIN_SCORE]


@traceable(name="answer_from_faq")
def answer(question: str, language: str = "en") -> GroundedAnswer:
    """Answer from the knowledge files, or say it is not there."""
    found = retrieve(question)
    if not found:
        return GroundedAnswer(answerable=False)
    from_llm = llm.write_answer(question, "\n\n".join(doc.page_content for doc, _ in found), language)
    if from_llm is not None:
        return from_llm
    # No LLM: answer only if one chunk contains every key word of the question.
    # "How much will the repair cost?" needs both "repair" and "cost", and no chunk has both.
    needed = set(words_in(question))
    for doc, _ in found:
        if needed <= set(words_in(doc.page_content)):
            return GroundedAnswer(answerable=True, answer=doc.metadata[language])
    return GroundedAnswer(answerable=False)
