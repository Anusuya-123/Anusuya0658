"""
NLP engine for the Smart Flashcard Generator.

Pipeline (real NLP processing, not naive sentence splitting):

1. Sentence segmentation with spaCy's statistical sentence boundary detector.
2. Sentence importance ranking with TextRank:
     - Each sentence is vectorised with TF-IDF.
     - A sentence similarity graph is built using cosine similarity between
       TF-IDF vectors as edge weights.
     - networkx's PageRank implementation scores each sentence node, giving
       us the most "central" / representative sentences in the passage,
       the same idea used by extractive summarizers (e.g. Gensim's old
       TextRank summarizer, or the `sumy` library).
3. For each top-ranked sentence, spaCy's Named Entity Recognizer and noun
   chunker are used to find the most informative span in that sentence
   (a named entity if one exists, otherwise the longest noun phrase).
   That span is blanked out to build a cloze-deletion question, and the
   span text becomes the answer.
4. Duplicate / overlapping answers are filtered out, and we keep
   generating from the next best-ranked sentence until we have enough
   cards.

This relies on spaCy (segmentation, NER, noun chunks) and scikit-learn +
networkx (TF-IDF, cosine similarity, PageRank) -- genuine statistical NLP,
not hardcoded string splitting.
"""
import re
import spacy
import networkx as nx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_NLP = None


def get_nlp():
    """Lazy-load the spaCy model once per process."""
    global _NLP
    if _NLP is None:
        _NLP = spacy.load("en_core_web_sm")
    return _NLP


def _clean_sentence(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _rank_sentences(sentences: list[str]) -> list[int]:
    """
    Returns sentence indices ordered from most to least important,
    using TF-IDF + cosine-similarity graph + PageRank (TextRank).
    """
    if len(sentences) <= 1:
        return list(range(len(sentences)))

    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(sentences)
    similarity_matrix = cosine_similarity(tfidf_matrix)

    # Zero out self-similarity so the graph has no self-loops.
    for i in range(len(sentences)):
        similarity_matrix[i, i] = 0.0

    graph = nx.from_numpy_array(similarity_matrix)
    try:
        scores = nx.pagerank(graph, weight="weight")
    except nx.PowerIterationFailedConvergence:
        # Fall back to degree centrality if PageRank fails to converge
        # on a pathological (e.g. near-empty) similarity graph.
        scores = nx.degree_centrality(graph)

    ranked = sorted(scores.keys(), key=lambda i: scores[i], reverse=True)
    return ranked


def _best_span_for_cloze(sent_doc):
    """
    Picks the best span within a sentence to turn into a blank:
    prefer a named entity, otherwise fall back to the longest noun chunk.
    Returns (span_text, start_char, end_char) relative to sent_doc, or None.
    """
    candidates = []

    for ent in sent_doc.ents:
        # Skip overly long entities (dates/numbers spanning most of the sentence)
        if len(ent.text.split()) <= 6:
            candidates.append((ent.text, ent.start_char, ent.end_char, 2))  # priority 2

    for chunk in sent_doc.noun_chunks:
        word_count = len(chunk.text.split())
        if 1 <= word_count <= 5:
            candidates.append((chunk.text, chunk.start_char, chunk.end_char, 1))  # priority 1

    if not candidates:
        return None

    # Prefer entities (priority 2) over noun chunks (priority 1); among ties,
    # prefer the longer span (more informative answer).
    candidates.sort(key=lambda c: (c[3], len(c[0])), reverse=True)
    best = candidates[0]
    return best[0], best[1], best[2]


def generate_flashcards(notes_text: str, num_cards: int = 8) -> list[dict]:
    """
    Main entry point. Returns a list of {"question": ..., "answer": ...} dicts.
    """
    nlp = get_nlp()
    doc = nlp(notes_text)

    raw_sentences = [_clean_sentence(sent.text) for sent in doc.sents]
    raw_sentences = [s for s in raw_sentences if len(s.split()) >= 5]

    if not raw_sentences:
        raise ValueError("Could not find enough sentence content to generate flashcards.")

    ranked_indices = _rank_sentences(raw_sentences)

    cards = []
    used_answers = set()

    for idx in ranked_indices:
        if len(cards) >= num_cards:
            break

        sentence_text = raw_sentences[idx]
        sent_doc = nlp(sentence_text)
        span = _best_span_for_cloze(sent_doc)
        if span is None:
            continue

        span_text, start_char, end_char = span
        answer_key = span_text.lower().strip()
        if answer_key in used_answers:
            continue

        question = sentence_text[:start_char] + "_____" + sentence_text[end_char:]
        question = _clean_sentence(question)

        if question.lower() == sentence_text.lower():
            # Blank didn't actually change anything useful; skip.
            continue

        cards.append({"question": question, "answer": span_text.strip()})
        used_answers.add(answer_key)

    if not cards:
        raise ValueError(
            "Could not extract any named entities or noun phrases from this text. "
            "Try pasting notes with more concrete facts, names, or terms."
        )

    return cards
