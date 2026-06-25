# Smart Flashcard Generator (Option A)

Turns a pasted paragraph of study notes into question/answer flashcards using
real NLP processing, then lets the user review them with a simple
spaced-repetition-style weighting so cards they don't know show up more often.

## Tech stack

- **Frontend:** Next.js 14 (App Router), plain CSS, `fetch` against the API. JWT stored in `localStorage`.
- **Backend:** FastAPI (Python), Motor (async MongoDB driver), PyJWT (`python-jose`) for auth tokens, Passlib/bcrypt for password hashing.
- **AI/ML:** spaCy (`en_core_web_sm`) for sentence segmentation, Named Entity Recognition, and noun-chunk extraction; scikit-learn (TF-IDF) + NetworkX (PageRank) for TextRank-style sentence ranking. All processing happens locally in the backend — no external/paid AI API is used.
- **Database:** MongoDB Atlas (free tier).

## Repository layout

```
flashcard-app/
  backend/      FastAPI app
  frontend/     Next.js app
```

## How the AI/ML part works

This is **not** simple sentence splitting. The pipeline in
`backend/app/nlp_engine.py` is:

1. **Sentence segmentation** — spaCy's statistical sentence boundary detector
   splits the notes into sentences (handles abbreviations, decimals, etc.
   correctly, unlike a naive `.split('.')`).
2. **Sentence ranking (TextRank)** — every sentence is vectorized with
   TF-IDF, a sentence-similarity graph is built from pairwise cosine
   similarity, and NetworkX's PageRank algorithm scores each sentence by how
   "central" it is to the passage. This is the same family of algorithm used
   by extractive summarizers — it surfaces the sentences that best represent
   the notes, not just the first or longest ones.
3. **Entity / noun-phrase extraction** — for each top-ranked sentence,
   spaCy's NER and noun-chunker find the most informative span (a named
   entity if present, otherwise the longest noun phrase).
4. **Cloze question generation** — that span is blanked out
   (`"Mitochondria produce energy" → "_____ produce energy"`), turning the
   sentence into a question, with the blanked text saved as the answer.
5. Duplicate answers are filtered out, and the process continues down the
   ranked sentence list until the requested number of flashcards is reached.

## Spaced-repetition-style review

Each flashcard has a `weight` (starts at 3.0):

- Marked **Known** → weight is halved (floor 1.0).
- Marked **Not Known** → weight roughly doubles + 1 (ceiling 10.0).

When starting a review session, cards are sampled **with replacement**,
weighted by this value (`random.choices(cards, weights=...)`), so a card you
keep getting wrong can literally appear more than once in a session and far
more often across sessions than one you've marked Known repeatedly.

## Running locally

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm

cp .env.example .env
# edit .env: set MONGODB_URI to your local MongoDB or an Atlas connection string

uvicorn app.main:app --reload --port 8000
```

The API is now at `http://localhost:8000` (docs at `/docs`).

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
# edit .env.local: NEXT_PUBLIC_API_URL=http://localhost:8000

npm run dev
```

The app is now at `http://localhost:3000`.

## Deployment

### 1. Database — MongoDB Atlas

1. Create a free M0 cluster at https://www.mongodb.com/cloud/atlas.
2. Create a database user and password.
3. Under Network Access, allow access from anywhere (`0.0.0.0/0`) for simplicity.
4. Copy the connection string (`mongodb+srv://...`).

### 2. Backend — Render

1. Push this repo to GitHub.
2. On https://render.com, create a **New Web Service**, point it at the repo, root directory `backend`.
3. Build command: `bash render-build.sh` (installs deps **and** downloads the spaCy model).
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables: `MONGODB_URI`, `DATABASE_NAME`, `JWT_SECRET`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `FRONTEND_ORIGINS` (set this to your Vercel URL once deployed).
6. Deploy. Note the resulting URL, e.g. `https://your-app.onrender.com`.

### 3. Frontend — Vercel

1. On https://vercel.com, import the same repo, set root directory to `frontend`.
2. Add environment variable `NEXT_PUBLIC_API_URL` = your Render backend URL.
3. Deploy. Note the resulting URL, e.g. `https://your-app.vercel.app`.
4. Go back to Render and set `FRONTEND_ORIGINS` to that Vercel URL, then redeploy the backend so CORS allows it.

## Notes / known limitations

- `en_core_web_sm` has no static word vectors, which is why sentence
  similarity uses TF-IDF instead of spaCy's `.vector` — this is intentional
  and keeps the model small enough for free-tier hosting.
- Cloze-style questions (fill-in-the-blank) were chosen over fully generative
  question phrasing because they stay grounded in the source text and don't
  require a much larger model to sound natural.
