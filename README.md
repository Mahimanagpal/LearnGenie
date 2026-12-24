# Cloud-Based AI E-Learning Recommendation System

Full source code for the MCA project: FastAPI backend + content-based
(TF-IDF/cosine similarity) recommendation engine + PostgreSQL + React frontend.

## Structure
```
backend/     FastAPI app (routes, models, schemas, auth)
ml/          TF-IDF, cosine similarity, recommender, evaluation
algorithms/  Graph, Heap, HashMap, Interaction Matrix (DSA requirements)
data/        Sample course dataset (courses.csv), curated video/Udemy links
frontend/    React (Vite) client
tests/       pytest suite (unit + API)
library_storage/   Uploaded PDFs land here (gitignored; created automatically)
```

## 1. Backend setup

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r ../requirements.txt

cp ../.env.example .env
# edit .env: set DATABASE_URL, JWT_SECRET, YOUTUBE_API_KEY

# create tables + load sample data
python seed.py

# run the API
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs (FastAPI auto-generated Swagger UI).

To make the first admin user, register normally via `/api/auth/register`,
then update that user's `role` to `admin` directly in the database.

## 2. Frontend setup

```bash
cd frontend
npm install
echo "VITE_API_URL=http://localhost:8000" > .env
npm run dev
```

Opens at http://localhost:5173. Implemented screens: login/register,
onboarding (goal + skills), dashboard, recommendations, skill gap,
roadmap, video browser, and an admin panel (stats, most-active users,
activity log, curated videos). A dedicated course-detail page isn't
built separately — course info, links, and videos already expand inline
on each course card.

## 3. Key design notes

- **Recommendation engine** (`ml/`): builds a TF-IDF matrix over course
  text (title + description + skills + category), builds a matching
  vector for the user profile, ranks by cosine similarity, and selects
  the top-N via a heap (`algorithms/heap.py`) rather than a full sort.
- **Roadmap** (`algorithms/graph.py`): course/skill prerequisites are
  modeled as a directed graph; a topological sort produces the ordered
  phases shown to the user.
- **Fast lookups** (`algorithms/hashmap.py`): typed wrapper over Python
  dicts for O(1) user/course/skill lookup, used by in-memory indexing.
- **Interaction matrix** (`algorithms/interaction_matrix.py`): sparse
  user-course matrix for behavior analytics, kept ready for a future
  collaborative-filtering extension (out of scope for v1).
- **Cold start**: `Recommender.recommend()` falls back to
  rating-based popularity ranking when a user has no skills, interests,
  or history yet.
- **Evaluation** (`ml/evaluation.py`): Precision@K, Recall@K, F1, MRR
  against a manually labelled test set — build this set from your own
  course catalog before writing results in your project report.

## 4. Videos and course links

**Nothing is downloaded.** Videos are existing YouTube videos, played through
YouTube's own embedded player (`youtube-nocookie.com/embed/<id>`). Course links
point to the real learning platforms.

### YouTube setup (optional)
Without an API key the Video Browser still works: it falls back to a keyless search of YouTube's public results page. Add a key for more reliable, official API results.

1. Google Cloud Console -> create a project -> enable **YouTube Data API v3**.
2. Credentials -> *Create credentials* -> *API key*.
3. Put it in `backend/.env` as `YOUTUBE_API_KEY=...` and restart uvicorn.

Quota: the free quota is 10,000 units/day and one search costs 100 units, so
results are cached for 24h per query (`YOUTUBE_CACHE_TTL_SECONDS`, default
86400). Only embeddable videos are requested, so every result can play in-app.

### Endpoints
| Endpoint | Purpose |
|---|---|
| `GET /api/videos/search?q=python&max_results=8` | Curated videos first, then live YouTube results. Returns 200 with `error` + `fallback_url` if YouTube is unavailable (no key / quota) instead of failing. |
| `GET /api/videos/curated?skill=Python` | List admin-picked videos |
| `POST /api/videos/curated` (admin) | `{ "url": "<any YouTube link>", "skill": "Python", "title": "optional" }` |
| `DELETE /api/videos/curated/{id}` (admin) | Remove one |

Curated videos need no API key and use no quota, so they are the reliable
choice for a demo. Admins can manage them in the **Admin** page.

### Course links
Every course in `/api/courses`, `/api/recommendations` and `/api/roadmap` now
includes `links`: the course's own platform first, then Coursera / Udemy / edX
and a free-video YouTube search.

* If a course has a **real** `course_url`, that is the primary link ("Open on ...").
* If it is empty or an `example.com` placeholder (as in the sample CSV), the
  primary link opens that platform's **search page for the course title**
  ("Find on ..."), so it always lands somewhere useful.
* To link to an exact course, replace `course_url` in `data/courses.csv`
  (then re-seed) or update the course through `PUT /api/courses/{id}`.
* Platform search URLs live in `backend/app/services/links.py` (`PLATFORMS`).

Playing a video logs a `watched` activity and clicking a course link logs a
`clicked` activity (see Admin -> Recent Activity).

### Seeding real Udemy + YouTube links
`python seed.py` also runs `backend/seed_links.py`, which reads `data/curated_links.json`:
* **Udemy**: every skill maps to one specific Udemy course; Udemy courses still on a placeholder/search
  URL get the link for their most specific skill. Entries marked `verified: false` come from memory -
  run `python check_udemy_links.py` and open any that fail; `python seed.py --verified-only` skips them.
* **YouTube**: ids are checked with YouTube's oEmbed endpoint (no API key); title/channel are filled in
  automatically and bad ids are skipped. They appear first in video results as "Recommended".
Add more by editing the JSON and re-running `python seed.py` (or `python seed_links.py`).

## 5. Shared resource library

Learners upload PDFs (notes, cheat sheets, slides) that everyone else can
browse and download. Two deliberate design choices:

- **Files live on local disk**, not in a database — `LIBRARY_STORAGE_PATH`
  (default `proj/library_storage/`), as plain `<uuid>.pdf` files. A 500MB
  file as a DB blob is a bad idea regardless of database; disk + metadata
  row is the standard pattern. Uploads are streamed to disk in 1MB chunks
  (never held fully in memory) and rejected mid-stream, with the partial
  file deleted, if they exceed `LIBRARY_MAX_UPLOAD_MB` (default 500).
- **Metadata lives in a SECOND, separate Postgres database**
  (`elearning_library`, see `backend/app/database/library_db.py`) — not
  just separate tables in the main `elearning` database. This is a real
  architectural tradeoff: because it's a different database, Postgres
  cannot enforce a foreign key from a resource back to the uploading
  `user` (cross-database FKs don't exist in Postgres). Uploader identity
  is instead denormalized — `uploaded_by_user_id/name/email` are copied
  in at upload time and checked in application code (`app/routes/library.py`),
  not the database.

### One-time setup
```bash
psql -U postgres -c "CREATE DATABASE elearning_library;"
```
Then set `LIBRARY_DATABASE_URL` in `backend/.env` (defaults to
`postgresql://postgres:postgres@localhost:5432/elearning_library` —
update the password to match your own). Tables are created automatically
on backend startup (`init_library_db()` in `app/main.py`), same as the
main database.

### Endpoints
| Endpoint | Access | Purpose |
|---|---|---|
| `GET /api/library?q=&skill=` | public | List/search resources |
| `POST /api/library/upload` | logged in | Upload a PDF (`file`, `title`, `description`, `skill` form fields) |
| `GET /api/library/{id}/download` | public | Download; increments `download_count` |
| `DELETE /api/library/{id}` | uploader or admin | Remove the row and the file on disk |

Frontend: the **Library** tab (`frontend/src/pages/Library.jsx`) — upload
form with a progress bar and a client-side size check before sending,
plus search/filter and delete (shown only to the uploader or an admin).

## 6. Deployment sketch

```
React (Vercel/Netlify) → FastAPI (Render/Railway/EC2) → PostgreSQL (managed)
                                        ↓                      ↓
                               YouTube Data API v3    elearning_library DB
                                                     (+ persistent disk/volume
                                                      for library_storage/)
```

Set `DATABASE_URL`, `LIBRARY_DATABASE_URL`, `JWT_SECRET`, and
`YOUTUBE_API_KEY` as environment variables on your host — never commit
`.env`. Restrict CORS `allow_origins` in `backend/app/main.py` to your
deployed frontend domain before going live. `library_storage/` needs a
**persistent** disk/volume in production — most PaaS filesystems are
ephemeral and wipe uploaded files on every redeploy; object storage
(S3-compatible) is the fix if/when this goes beyond local use.

## 7. What's intentionally not included

Payments, social features, collaborative filtering, deep-learning
recommenders, resume parsing, and a native mobile app are out of scope
for v1 per the project's own future-scope list — the structure above
leaves room to add them later without a rewrite.
